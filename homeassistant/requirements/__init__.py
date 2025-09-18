"""Requirements management for Home Assistant."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.loader import Integration

from .dependency_resolver import DependencyResolver
from .installation_executor import InstallationExecutor
from .requirements_manager import (
    RequirementsManager,
    RequirementsNotFound,
    async_get_manager,
    _async_get_manager,
    pip_kwargs,
    _install_with_retry,
    _install_requirements_if_missing,
    PIP_TIMEOUT,
    MAX_INSTALL_FAILURES,
    DATA_REQUIREMENTS_MANAGER,
    CONSTRAINT_FILE,
    DISCOVERY_INTEGRATIONS,
)

__all__ = [
    "DependencyResolver",
    "InstallationExecutor",
    "RequirementsManager",
    "RequirementsNotFound",
    "async_get_integration_with_requirements",
    "async_process_requirements",
    "async_load_installed_versions",
    "async_clear_install_history",
    "pip_kwargs",
    "_install_with_retry",
    "_install_requirements_if_missing",
    "_async_get_manager",
    "PIP_TIMEOUT",
    "MAX_INSTALL_FAILURES",
    "DATA_REQUIREMENTS_MANAGER",
    "CONSTRAINT_FILE",
    "DISCOVERY_INTEGRATIONS",
]


def async_get_integration_with_requirements(
    hass: HomeAssistant, domain: str
) -> Integration:
    """Get an integration with all requirements installed, including the dependencies.

    This can raise IntegrationNotFound if manifest or integration
    is invalid, RequirementNotFound if there was some type of
    failure to install requirements.
    """
    manager = async_get_manager(hass)
    return manager.async_get_integration_with_requirements(domain)


async def async_process_requirements(
    hass: HomeAssistant, name: str, requirements: list[str]
) -> None:
    """Install the requirements for a component or platform.

    This method is a coroutine. It will raise RequirementsNotFound
    if an requirement can't be satisfied.
    """
    manager = async_get_manager(hass)
    await manager.async_process_requirements(name, requirements)


async def async_load_installed_versions(
    hass: HomeAssistant, requirements: set[str]
) -> None:
    """Load the installed version of requirements."""
    manager = async_get_manager(hass)
    await manager.async_load_installed_versions(requirements)


def async_clear_install_history(hass: HomeAssistant) -> None:
    """Forget the install history."""
    manager = async_get_manager(hass)
    manager.clear_install_history()
