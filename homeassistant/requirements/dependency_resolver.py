"""Dependency resolution for Home Assistant requirements."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.util import package as pkg_util

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class DependencyResolver:
    """Handle dependency resolution for requirements."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the dependency resolver."""
        self.hass = hass
        self._installed_cache: set[str] = set()
        self._failure_history: set[str] = set()

    def find_missing_requirements(self, requirements: list[str]) -> list[str]:
        """Find requirements that are missing in the cache.

        Args:
            requirements: List of requirement strings to check

        Returns:
            List of missing requirement strings
        """
        return [req for req in requirements if req not in self._installed_cache]

    def mark_requirements_installed(self, requirements: set[str]) -> None:
        """Mark requirements as installed in the cache.

        Args:
            requirements: Set of requirement strings that were successfully installed
        """
        self._installed_cache |= requirements

    def mark_requirements_failed(self, requirements: set[str]) -> None:
        """Mark requirements as failed in the failure history.

        Args:
            requirements: Set of requirement strings that failed to install
        """
        self._failure_history |= requirements

    def check_requirements_failed(self, requirements: list[str]) -> list[str]:
        """Check if requirements have previously failed installation.

        Args:
            requirements: List of requirement strings to check

        Returns:
            List of requirement strings that have previously failed
        """
        return [req for req in requirements if req in self._failure_history]

    async def load_installed_versions(self, requirements: set[str]) -> None:
        """Load the installed version of requirements into cache.

        Args:
            requirements: Set of requirement strings to check and cache
        """
        if not (requirements_to_check := requirements - self._installed_cache):
            return

        self._installed_cache |= await self.hass.async_add_executor_job(
            pkg_util.get_installed_versions, requirements_to_check
        )

    def clear_cache(self) -> None:
        """Clear the installed cache and failure history."""
        self._installed_cache.clear()
        self._failure_history.clear()

    def clear_failure_history(self) -> None:
        """Clear the failure history."""
        self._failure_history.clear()

    @property
    def installed_cache(self) -> set[str]:
        """Return the installed cache."""
        return self._installed_cache.copy()

    @property
    def failure_history(self) -> set[str]:
        """Return the failure history."""
        return self._failure_history.copy()
