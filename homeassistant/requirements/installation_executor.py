"""Installation execution for Home Assistant requirements."""

from __future__ import annotations

import asyncio
import logging
import os
from typing import TYPE_CHECKING, Any

from homeassistant.util import package as pkg_util

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

# The default is too low when the internet connection is satellite or high latency
PIP_TIMEOUT = 60
MAX_INSTALL_FAILURES = 3
CONSTRAINT_FILE = "package_constraints.txt"


class InstallationExecutor:
    """Handle installation execution for requirements."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the installation executor."""
        self.hass = hass
        self._pip_lock = asyncio.Lock()

    def _pip_kwargs(self, config_dir: str | None) -> dict[str, Any]:
        """Return keyword arguments for PIP install.

        Args:
            config_dir: Configuration directory path

        Returns:
            Dictionary of keyword arguments for pip installation
        """
        is_docker = pkg_util.is_docker_env()
        kwargs = {
            "constraints": os.path.join(os.path.dirname(__file__), "..", CONSTRAINT_FILE),
            "timeout": PIP_TIMEOUT,
        }
        if not (config_dir is None or pkg_util.is_virtual_env()) and not is_docker:
            kwargs["target"] = os.path.join(config_dir, "deps")
        return kwargs

    def _install_with_retry(self, requirement: str, kwargs: dict[str, Any]) -> bool:
        """Try to install a package up to MAX_INSTALL_FAILURES times.

        Args:
            requirement: Package requirement string
            kwargs: Keyword arguments for pip installation

        Returns:
            True if installation succeeded, False otherwise
        """
        for _ in range(MAX_INSTALL_FAILURES):
            if pkg_util.install_package(requirement, **kwargs):
                return True
        return False

    def _install_requirements_if_missing(
        self, requirements: list[str], kwargs: dict[str, Any]
    ) -> tuple[set[str], set[str]]:
        """Install requirements if missing.

        Args:
            requirements: List of requirement strings to install
            kwargs: Keyword arguments for pip installation

        Returns:
            Tuple of (installed_requirements, failed_requirements)
        """
        installed: set[str] = set()
        failures: set[str] = set()
        for req in requirements:
            if pkg_util.is_installed(req) or self._install_with_retry(req, kwargs):
                installed.add(req)
                continue
            failures.add(req)
        return installed, failures

    async def install_requirements(
        self, name: str, requirements: list[str]
    ) -> tuple[set[str], set[str]]:
        """Install requirements with pip lock for thread safety.

        Args:
            name: Component name for logging
            requirements: List of requirement strings to install

        Returns:
            Tuple of (installed_requirements, failed_requirements)
        """
        kwargs = self._pip_kwargs(self.hass.config.config_dir)
        
        async with self._pip_lock:
            return await self.hass.async_add_executor_job(
                self._install_requirements_if_missing, requirements, kwargs
            )

    @property
    def pip_lock(self) -> asyncio.Lock:
        """Return the pip lock for external coordination."""
        return self._pip_lock
