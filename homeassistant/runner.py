"""Run Home Assistant."""

from __future__ import annotations

import asyncio
from collections.abc import Generator
from contextlib import contextmanager
import dataclasses
from datetime import datetime
import fcntl
from io import TextIOWrapper
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from time import monotonic
import traceback
from typing import Any

import packaging.tags

from . import bootstrap
from .const import __version__
from .core import callback
from .helpers.frame import warn_use
from .util.executor import InterruptibleThreadPoolExecutor
from .util.resource import set_open_file_descriptor_limit
from .util.thread import deadlock_safe_shutdown

#
# Some Python versions may have different number of workers by default
# than others.  In order to be consistent between
# supported versions, we need to set max_workers.
#
# In most cases the workers are not I/O bound, as they
# are sleeping/blocking waiting for data from integrations
# updating so this number should be higher than the default
# use case.
#
MAX_EXECUTOR_WORKERS = 64
TASK_CANCELATION_TIMEOUT = 5

# Lock file configuration
LOCK_FILE_NAME = ".ha_run.lock"
LOCK_FILE_VERSION = 1  # Increment if format changes

_LOGGER = logging.getLogger(__name__)


@dataclasses.dataclass
class SingleExecutionLock:
    """Context object for single execution lock."""

    exit_code: int | None = None


def _write_lock_info(lock_file: TextIOWrapper) -> None:
    """Write current instance information to the lock file.

    Args:
        lock_file: The open lock file handle.
    """
    lock_file.seek(0)
    lock_file.truncate()

    instance_info = {
        "pid": os.getpid(),
        "version": LOCK_FILE_VERSION,
        "ha_version": __version__,
        "start_ts": time.time(),
    }
    json.dump(instance_info, lock_file)
    lock_file.flush()


def _report_existing_instance(lock_file_path: Path, config_dir: str) -> None:
    """Report that another instance is already running.

    Attempts to read the lock file to provide details about the running instance.
    """
    error_msg: list[str] = []
    error_msg.append("Error: Another Home Assistant instance is already running!")

    # Try to read information about the existing instance
    try:
        with open(lock_file_path, encoding="utf-8") as f:
            if content := f.read().strip():
                existing_info = json.loads(content)
                start_dt = datetime.fromtimestamp(existing_info["start_ts"])
                # Format with timezone abbreviation if available, otherwise add local time indicator
                if tz_abbr := start_dt.strftime("%Z"):
                    start_time = start_dt.strftime(f"%Y-%m-%d %H:%M:%S {tz_abbr}")
                else:
                    start_time = (
                        start_dt.strftime("%Y-%m-%d %H:%M:%S") + " (local time)"
                    )

                error_msg.append(f"  PID: {existing_info['pid']}")
                error_msg.append(f"  Version: {existing_info['ha_version']}")
                error_msg.append(f"  Started: {start_time}")
            else:
                error_msg.append("  Unable to read lock file details.")
    except (json.JSONDecodeError, OSError) as ex:
        error_msg.append(f"  Unable to read lock file details: {ex}")

    error_msg.append(f"  Config directory: {config_dir}")
    error_msg.append("")
    error_msg.append("Please stop the existing instance before starting a new one.")

    for line in error_msg:
        print(line, file=sys.stderr)  # noqa: T201


@contextmanager
def ensure_single_execution(config_dir: str) -> Generator[SingleExecutionLock]:
    """Ensure only one Home Assistant instance runs per config directory.

    Uses file locking to prevent multiple instances from running with the
    same configuration directory, which can cause data corruption.

    Returns a context object with exit_code attribute that will be set
    if another instance is already running.
    """
    lock_file_path = Path(config_dir) / LOCK_FILE_NAME
    lock_context = SingleExecutionLock()

    # Open with 'a+' mode to avoid truncating existing content
    # This allows us to read existing content if lock fails
    with open(lock_file_path, "a+", encoding="utf-8") as lock_file:
        # Try to acquire an exclusive, non-blocking lock
        # This will raise BlockingIOError if lock is already held
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            # Another instance is already running
            _report_existing_instance(lock_file_path, config_dir)
            lock_context.exit_code = 1
            yield lock_context
            return  # Exit early since we couldn't get the lock

        # If we got the lock (no exception), write our instance info
        _write_lock_info(lock_file)

        # Yield the context - lock will be released when the with statement closes the file
        # IMPORTANT: We don't unlink the file to avoid races where multiple processes
        # could create different lock files
        yield lock_context


@dataclasses.dataclass(slots=True)
class RuntimeConfig:
    """Class to hold the information for running Home Assistant."""

    config_dir: str
    skip_pip: bool = False
    skip_pip_packages: list[str] = dataclasses.field(default_factory=list)
    recovery_mode: bool = False

    verbose: bool = False

    log_rotate_days: int | None = None
    log_file: str | None = None
    log_no_color: bool = False

    debug: bool = False
    open_ui: bool = False

    safe_mode: bool = False


class RuntimeConfigurationParser:
    """Handle runtime configuration parsing and system setup."""

    def __init__(self, runtime_config: RuntimeConfig) -> None:
        """Initialize the configuration parser."""
        self.runtime_config = runtime_config
        self._validated_config: RuntimeConfig | None = None

    def parse_and_validate(self) -> RuntimeConfig:
        """Parse and validate the runtime configuration.

        Returns:
            Validated RuntimeConfig instance.

        Raises:
            ValueError: If configuration is invalid.
        """
        if self._validated_config is not None:
            return self._validated_config

        # Validate config directory exists and is accessible
        config_path = Path(self.runtime_config.config_dir)
        if not config_path.exists():
            raise ValueError(f"Configuration directory does not exist: {config_path}")
        if not config_path.is_dir():
            raise ValueError(f"Configuration path is not a directory: {config_path}")

        # Validate logging configuration
        if self.runtime_config.log_rotate_days is not None:
            if self.runtime_config.log_rotate_days <= 0:
                raise ValueError("log_rotate_days must be positive")

        if self.runtime_config.log_file:
            log_file_path = Path(self.runtime_config.log_file)
            # Check if log file directory is writable
            log_dir = log_file_path.parent
            if log_dir.exists() and not os.access(log_dir, os.W_OK):
                raise ValueError(f"Log file directory is not writable: {log_dir}")

        self._validated_config = self.runtime_config
        return self._validated_config

    def setup_system_configuration(self) -> None:
        """Set up system-level configuration based on runtime config."""
        # Enable posix_spawn optimization
        _enable_posix_spawn()

        # Set file descriptor limits
        set_open_file_descriptor_limit()

    def get_event_loop_policy(self) -> HassEventLoopPolicy:
        """Get the configured event loop policy."""
        return HassEventLoopPolicy(self.runtime_config.debug)


class HassEventLoopPolicy(asyncio.DefaultEventLoopPolicy):
    """Event loop policy for Home Assistant."""

    def __init__(self, debug: bool) -> None:
        """Init the event loop policy."""
        super().__init__()
        self.debug = debug

    @property
    def loop_name(self) -> str:
        """Return name of the loop."""
        return self._loop_factory.__name__  # type: ignore[no-any-return,attr-defined]

    def new_event_loop(self) -> asyncio.AbstractEventLoop:
        """Get the event loop."""
        loop: asyncio.AbstractEventLoop = super().new_event_loop()
        loop.set_exception_handler(_async_loop_exception_handler)
        if self.debug:
            loop.set_debug(True)

        executor = InterruptibleThreadPoolExecutor(
            thread_name_prefix="SyncWorker", max_workers=MAX_EXECUTOR_WORKERS
        )
        loop.set_default_executor(executor)
        loop.set_default_executor = warn_use(  # type: ignore[method-assign]
            loop.set_default_executor, "sets default executor on the event loop"
        )
        # bind the built-in time.monotonic directly as loop.time to avoid the
        # overhead of the additional method call since its the most called loop
        # method and its roughly 10%+ of all the call time in base_events.py
        loop.time = monotonic  # type: ignore[method-assign]
        return loop


@callback
def _async_loop_exception_handler(_: Any, context: dict[str, Any]) -> None:
    """Handle all exception inside the core loop."""
    kwargs = {}
    if exception := context.get("exception"):
        kwargs["exc_info"] = (type(exception), exception, exception.__traceback__)

    logger = logging.getLogger(__package__)
    if source_traceback := context.get("source_traceback"):
        stack_summary = "".join(traceback.format_list(source_traceback))
        logger.error(
            "Error doing job: %s (%s): %s",
            context["message"],
            context.get("task"),
            stack_summary,
            **kwargs,  # type: ignore[arg-type]
        )
        return

    logger.error(
        "Error doing job: %s (%s)",
        context["message"],
        context.get("task"),
        **kwargs,  # type: ignore[arg-type]
    )


class ExecutionOrchestrator:
    """Handle execution orchestration for Home Assistant."""

    def __init__(self, runtime_config: RuntimeConfig) -> None:
        """Initialize the execution orchestrator."""
        self.runtime_config = runtime_config
        self._loop: asyncio.AbstractEventLoop | None = None

    async def setup_and_run_hass(self) -> int:
        """Set up Home Assistant and run.

        Returns:
            Exit code (0 for success, non-zero for failure).
        """
        hass = await bootstrap.async_setup_hass(self.runtime_config)

        if hass is None:
            return 1

        # threading._shutdown can deadlock forever
        threading._shutdown = deadlock_safe_shutdown  # type: ignore[attr-defined]  # noqa: SLF001

        return await hass.async_run()

    def create_event_loop(self) -> asyncio.AbstractEventLoop:
        """Create and configure the event loop."""
        self._loop = asyncio.new_event_loop()
        return self._loop

    async def cleanup_event_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Clean up the event loop with proper task cancellation."""
        try:
            _cancel_all_tasks_with_timeout(loop, TASK_CANCELATION_TIMEOUT)
            await loop.shutdown_asyncgens()
            await loop.shutdown_default_executor()
        finally:
            asyncio.set_event_loop(None)
            loop.close()

    def run_event_loop(self, loop: asyncio.AbstractEventLoop) -> int:
        """Run the event loop with the Home Assistant setup.

        Returns:
            Exit code from Home Assistant execution.
        """
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.setup_and_run_hass())
        finally:
            # Cleanup will be handled by the main run function
            pass


async def setup_and_run_hass(runtime_config: RuntimeConfig) -> int:
    """Set up Home Assistant and run."""
    orchestrator = ExecutionOrchestrator(runtime_config)
    return await orchestrator.setup_and_run_hass()


def _enable_posix_spawn() -> None:
    """Enable posix_spawn on Alpine Linux."""
    if subprocess._USE_POSIX_SPAWN:  # noqa: SLF001
        return

    # The subprocess module does not know about Alpine Linux/musl
    # and will use fork() instead of posix_spawn() which significantly
    # less efficient. This is a workaround to force posix_spawn()
    # when using musl since cpython is not aware its supported.
    tag = next(packaging.tags.sys_tags())
    subprocess._USE_POSIX_SPAWN = "musllinux" in tag.platform  # type: ignore[misc]  # noqa: SLF001


def run(runtime_config: RuntimeConfig) -> int:
    """Run Home Assistant.

    This function separates concerns by:
    1. Parsing and validating runtime configuration
    2. Setting up system configuration
    3. Orchestrating the execution lifecycle

    Args:
        runtime_config: Configuration for running Home Assistant.

    Returns:
        Exit code (0 for success, non-zero for failure).
    """
    # Step 1: Parse and validate configuration
    config_parser = RuntimeConfigurationParser(runtime_config)
    try:
        validated_config = config_parser.parse_and_validate()
    except ValueError as err:
        _LOGGER.error("Invalid runtime configuration: %s", err)
        return 1

    # Step 2: Set up system configuration
    config_parser.setup_system_configuration()

    # Step 3: Create execution orchestrator
    orchestrator = ExecutionOrchestrator(validated_config)

    # Step 4: Set up event loop policy and create event loop
    event_loop_policy = config_parser.get_event_loop_policy()
    asyncio.set_event_loop_policy(event_loop_policy)

    # Step 5: Run the execution orchestrator with proper cleanup
    loop = orchestrator.create_event_loop()
    try:
        # Set the event loop for this thread
        asyncio.set_event_loop(loop)

        # Run Home Assistant setup and execution
        exit_code = loop.run_until_complete(orchestrator.setup_and_run_hass())

        return exit_code
    finally:
        # Ensure proper cleanup of the event loop
        try:
            _cancel_all_tasks_with_timeout(loop, TASK_CANCELATION_TIMEOUT)
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            asyncio.set_event_loop(None)
            loop.close()


def _cancel_all_tasks_with_timeout(
    loop: asyncio.AbstractEventLoop, timeout: int
) -> None:
    """Adapted _cancel_all_tasks from python 3.9 with a timeout."""
    to_cancel = asyncio.all_tasks(loop)
    if not to_cancel:
        return

    for task in to_cancel:
        task.cancel("Final process shutdown")

    loop.run_until_complete(asyncio.wait(to_cancel, timeout=timeout))

    for task in to_cancel:
        if task.cancelled():
            continue
        if not task.done():
            _LOGGER.warning(
                "Task could not be canceled and was still running after shutdown: %s",
                task,
            )
            continue
        if task.exception() is not None:
            loop.call_exception_handler(
                {
                    "message": "unhandled exception during shutdown",
                    "exception": task.exception(),
                    "task": task,
                }
            )
