"""Module to handle installing requirements."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
import contextlib
import logging
import os
from typing import Any

from packaging.requirements import Requirement

from .core import HomeAssistant, callback
from .exceptions import HomeAssistantError
from .helpers import singleton
from .loader import Integration, IntegrationNotFound, async_get_integration
from .util import package as pkg_util
from .util.async_ import gather_with_limited_concurrency

# The default is too low when the internet connection is satellite or high latency
PIP_TIMEOUT = 60
MAX_INSTALL_FAILURES = 3
DATA_REQUIREMENTS_MANAGER = "requirements_manager"
CONSTRAINT_FILE = "package_constraints.txt"
DISCOVERY_INTEGRATIONS: dict[str, Iterable[str]] = {
    "dhcp": ("dhcp",),
    "mqtt": ("mqtt",),
    "ssdp": ("ssdp",),
    "zeroconf": ("zeroconf", "homekit"),
}
_LOGGER = logging.getLogger(__name__)


class RequirementsNotFound(HomeAssistantError):
    """Raised when a component is not found."""

    def __init__(self, domain: str, requirements: list[str]) -> None:
        """Initialize a component not found error."""
        super().__init__(f"Requirements for {domain} not found: {requirements}.")
        self.domain = domain
        self.requirements = requirements


async def async_get_integration_with_requirements(
    hass: HomeAssistant, domain: str
) -> Integration:
    """Get an integration with all requirements installed, including the dependencies.

    This can raise IntegrationNotFound if manifest or integration
    is invalid, RequirementNotFound if there was some type of
    failure to install requirements.
    """
    manager = _async_get_manager(hass)
    return await manager.async_get_integration_with_requirements(domain)


async def async_process_requirements(
    hass: HomeAssistant, name: str, requirements: list[str]
) -> None:
    """Install the requirements for a component or platform.

    This method is a coroutine. It will raise RequirementsNotFound
    if an requirement can't be satisfied.
    """
    await _async_get_manager(hass).async_process_requirements(name, requirements)


async def async_load_installed_versions(
    hass: HomeAssistant, requirements: set[str]
) -> None:
    """Load the installed version of requirements."""
    await _async_get_manager(hass).async_load_installed_versions(requirements)


@callback
@singleton.singleton(DATA_REQUIREMENTS_MANAGER)
def _async_get_manager(hass: HomeAssistant) -> RequirementsManager:
    """Get the requirements manager."""
    return RequirementsManager(hass)


@callback
def async_clear_install_history(hass: HomeAssistant) -> None:
    """Forget the install history."""
    _async_get_manager(hass).install_failure_history.clear()


def pip_kwargs(config_dir: str | None) -> dict[str, Any]:
    """Return keyword arguments for PIP install."""
    is_docker = pkg_util.is_docker_env()
    kwargs = {
        "constraints": os.path.join(os.path.dirname(__file__), CONSTRAINT_FILE),
        "timeout": PIP_TIMEOUT,
    }
    if not (config_dir is None or pkg_util.is_virtual_env()) and not is_docker:
        kwargs["target"] = os.path.join(config_dir, "deps")
    return kwargs


def _install_with_retry(requirement: str, kwargs: dict[str, Any]) -> bool:
    """Try to install a package up to MAX_INSTALL_FAILURES times."""
    for _ in range(MAX_INSTALL_FAILURES):
        if pkg_util.install_package(requirement, **kwargs):
            return True
    return False


def _install_requirements_if_missing(
    requirements: list[str], kwargs: dict[str, Any]
) -> tuple[set[str], set[str]]:
    """Install requirements if missing."""
    installed: set[str] = set()
    failures: set[str] = set()
    for req in requirements:
        if pkg_util.is_installed(req) or _install_with_retry(req, kwargs):
            installed.add(req)
            continue
        failures.add(req)
    return installed, failures


class RequirementsManager:
    """Manage requirements."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Init the requirements manager."""
        self.hass = hass
        # Use separate locks for different operations to reduce contention
        self._pip_install_lock = asyncio.Lock()
        self._cache_lock = asyncio.Lock()
        self._integration_lock = asyncio.Lock()
        self.integrations_with_reqs: dict[
            str, Integration | asyncio.Future[Integration]
        ] = {}
        self.install_failure_history: set[str] = set()
        self.is_installed_cache: set[str] = set()
        # Track currently installing requirements to avoid duplicate installs
        self._installing_requirements: dict[str, asyncio.Future[bool]] = {}

    async def async_get_integration_with_requirements(
        self, domain: str, done: set[str] | None = None
    ) -> Integration:
        """Get an integration with all requirements installed, including dependencies.

        This can raise IntegrationNotFound if manifest or integration
        is invalid, RequirementNotFound if there was some type of
        failure to install requirements.
        """
        if done is None:
            done = {domain}
        else:
            done.add(domain)

        # Use separate lock for integration cache access
        async with self._integration_lock:
            cache = self.integrations_with_reqs
            if int_or_fut := cache.get(domain):
                if isinstance(int_or_fut, Integration):
                    return int_or_fut
                # Return the existing future to avoid duplicate work
                return await int_or_fut

            # Create a future to track this integration's loading
            future = self.hass.loop.create_future()
            cache[domain] = future

        try:
            integration = await async_get_integration(self.hass, domain)
            if not self.hass.config.skip_pip:
                await self._async_process_integration(integration, done)
        except BaseException as ex:
            # We do not cache failures as we want to retry, or
            # else people can't fix it and then restart, because
            # their config will never be valid.
            async with self._integration_lock:
                cache.pop(domain, None)
            future.set_exception(ex)
            with contextlib.suppress(BaseException):
                # Clear the flag as its normal that nothing
                # will wait for this future to be resolved
                # if there are no concurrent requirements fetches.
                await future
            raise

        # Update cache with successful integration
        async with self._integration_lock:
            cache[domain] = integration
        future.set_result(integration)
        return integration

    async def _async_process_integration(
        self, integration: Integration, done: set[str]
    ) -> None:
        """Process an integration and requirements."""
        if integration.requirements:
            await self.async_process_requirements(
                integration.domain, integration.requirements
            )

        # Use separate lock for integration cache access
        async with self._integration_lock:
            cache = self.integrations_with_reqs

            deps_to_check = {
                dep
                for dep in integration.dependencies + integration.after_dependencies
                if dep not in done
                # If the dep is in the cache and it's an Integration
                # it's already been checked for the requirements and we should
                # not check it again.
                and (
                    not (cached_integration := cache.get(dep))
                    or type(cached_integration) is not Integration
                )
            }

            for check_domain, to_check in DISCOVERY_INTEGRATIONS.items():
                if (
                    check_domain not in done
                    and check_domain not in deps_to_check
                    # If the integration is in the cache and it's an Integration
                    # it's already been checked for the requirements and we should
                    # not check it again.
                    and (
                        not (cached_integration := cache.get(check_domain))
                        or type(cached_integration) is not Integration
                    )
                    and any(check in integration.manifest for check in to_check)
                ):
                    deps_to_check.add(check_domain)

            if not deps_to_check:
                return

        # Process dependencies concurrently with limited concurrency
        # to avoid overwhelming the system
        from homeassistant.util.async_ import gather_with_limited_concurrency

        exceptions: list[Exception] = []

        # Create tasks for concurrent dependency processing
        async def _process_dep(dep: str) -> None:
            try:
                await self.async_get_integration_with_requirements(dep, done)
            except IntegrationNotFound as ex:
                if (
                    integration.is_built_in
                    or ex.domain not in integration.after_dependencies
                ):
                    exceptions.append(ex)
            except Exception as ex:  # noqa: BLE001
                exceptions.insert(0, ex)

        # Process dependencies concurrently with a reasonable limit
        # to balance performance and resource usage
        await gather_with_limited_concurrency(5, *[_process_dep(dep) for dep in deps_to_check])

        if exceptions:
            raise exceptions[0]

    async def async_process_requirements(
        self, name: str, requirements: list[str]
    ) -> None:
        """Install the requirements for a component or platform.

        This method is a coroutine. It will raise RequirementsNotFound
        if an requirement can't be satisfied.
        """
        if self.hass.config.skip_pip_packages:
            skipped_requirements = {
                req
                for req in requirements
                if Requirement(req).name in self.hass.config.skip_pip_packages
            }

            for req in skipped_requirements:
                _LOGGER.warning("Skipping requirement %s. This may cause issues", req)

            requirements = [r for r in requirements if r not in skipped_requirements]

        # Check cache first without holding any locks
        if not (missing := self._find_missing_requirements(requirements)):
            return

        self._raise_for_failed_requirements(name, missing)

        # Use fine-grained locking: only lock during actual installation
        # and use requirement-specific locking to allow concurrent installs
        await self._async_install_requirements_concurrently(name, missing)

    async def _async_install_requirements_concurrently(
        self, name: str, requirements: list[str]
    ) -> None:
        """Install requirements concurrently with fine-grained locking."""
        # Create tasks for each requirement, reusing existing install futures
        install_tasks = []
        for req in requirements:
            # Check if this requirement is already being installed
            async with self._cache_lock:
                if req in self._installing_requirements:
                    # Wait for the existing install to complete
                    install_tasks.append(self._installing_requirements[req])
                else:
                    # Create a new install task
                    future = self.hass.loop.create_future()
                    self._installing_requirements[req] = future
                    install_tasks.append(
                        self._async_install_single_requirement(req, future)
                    )

        # Wait for all installs to complete
        results = await asyncio.gather(*install_tasks, return_exceptions=True)

        # Process results and update caches
        failures = []
        for req, result in zip(requirements, results):
            if isinstance(result, Exception):
                failures.append(req)
                _LOGGER.error("Failed to install %s: %s", req, result)
            elif not result:
                failures.append(req)

        if failures:
            raise RequirementsNotFound(name, failures)

    async def _async_install_single_requirement(
        self, requirement: str, future: asyncio.Future[bool]
    ) -> bool:
        """Install a single requirement with proper locking."""
        try:
            # Use pip lock only for the actual installation
            async with self._pip_install_lock:
                # Double-check cache after acquiring lock
                async with self._cache_lock:
                    if requirement in self.is_installed_cache:
                        future.set_result(True)
                        return True

                # Install the requirement
                kwargs = pip_kwargs(self.hass.config.config_dir)
                result = await self.hass.async_add_executor_job(
                    _install_with_retry, requirement, kwargs
                )

                # Update caches
                async with self._cache_lock:
                    if result:
                        self.is_installed_cache.add(requirement)
                    else:
                        self.install_failure_history.add(requirement)

                    # Clean up installing tracking
                    self._installing_requirements.pop(requirement, None)

                future.set_result(result)
                return result

        except Exception as ex:
            async with self._cache_lock:
                self._installing_requirements.pop(requirement, None)
            future.set_exception(ex)
            raise

    def _find_missing_requirements(self, requirements: list[str]) -> list[str]:
        """Find requirements that are missing in the cache."""
        return [req for req in requirements if req not in self.is_installed_cache]

    def _raise_for_failed_requirements(
        self, integration: str, missing: list[str]
    ) -> None:
        """Raise for failed installing integration requirements.

        Raise RequirementsNotFound so we do not keep trying requirements
        that have already failed.
        """
        for req in missing:
            if req in self.install_failure_history:
                _LOGGER.info(
                    (
                        "Multiple attempts to install %s failed, install will be"
                        " retried after next configuration check or restart"
                    ),
                    req,
                )
                raise RequirementsNotFound(integration, [req])

    async def _async_process_requirements(
        self,
        name: str,
        requirements: list[str],
    ) -> None:
        """Install a requirement and save failures."""
        kwargs = pip_kwargs(self.hass.config.config_dir)
        installed, failures = await self.hass.async_add_executor_job(
            _install_requirements_if_missing, requirements, kwargs
        )
        self.is_installed_cache |= installed
        self.install_failure_history |= failures
        if failures:
            raise RequirementsNotFound(name, list(failures))

    async def async_load_installed_versions(
        self,
        requirements: set[str],
    ) -> None:
        """Load the installed version of requirements."""
        # Use cache lock for thread-safe cache access
        async with self._cache_lock:
            if not (requirements_to_check := requirements - self.is_installed_cache):
                return

        # Load versions outside of lock to avoid blocking
        loaded_versions = await self.hass.async_add_executor_job(
            pkg_util.get_installed_versions, requirements_to_check
        )

        # Update cache with lock
        async with self._cache_lock:
            self.is_installed_cache |= loaded_versions
