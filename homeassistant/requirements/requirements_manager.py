"""Requirements manager for Home Assistant."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import singleton
from homeassistant.loader import Integration, IntegrationNotFound, async_get_integration

from .dependency_resolver import DependencyResolver
from .installation_executor import InstallationExecutor

if TYPE_CHECKING:
    from collections.abc import Iterable

_LOGGER = logging.getLogger(__name__)

DATA_REQUIREMENTS_MANAGER = "requirements_manager"
DISCOVERY_INTEGRATIONS: dict[str, Iterable[str]] = {
    "dhcp": ("dhcp",),
    "mqtt": ("mqtt",),
    "ssdp": ("ssdp",),
    "zeroconf": ("zeroconf", "homekit"),
}


class RequirementsNotFound(HomeAssistantError):
    """Raised when a component is not found."""

    def __init__(self, domain: str, requirements: list[str]) -> None:
        """Initialize a component not found error."""
        super().__init__(f"Requirements for {domain} not found: {requirements}.")
        self.domain = domain
        self.requirements = requirements


@callback
@singleton.singleton(DATA_REQUIREMENTS_MANAGER)
def async_get_manager(hass: HomeAssistant) -> RequirementsManager:
    """Get the requirements manager."""
    return RequirementsManager(hass)


class RequirementsManager:
    """Manage requirements with separated concerns."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Init the requirements manager."""
        self.hass = hass
        self.dependency_resolver = DependencyResolver(hass)
        self.installation_executor = InstallationExecutor(hass)
        self.integrations_with_reqs: dict[
            str, Integration | asyncio.Future[Integration]
        ] = {}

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

        cache = self.integrations_with_reqs
        if int_or_fut := cache.get(domain):
            if isinstance(int_or_fut, Integration):
                return int_or_fut
            return await int_or_fut

        future = cache[domain] = self.hass.loop.create_future()
        try:
            integration = await async_get_integration(self.hass, domain)
            if not self.hass.config.skip_pip:
                await self._async_process_integration(integration, done)
        except BaseException as ex:
            # We do not cache failures as we want to retry, or
            # else people can't fix it and then restart, because
            # their config will never be valid.
            del cache[domain]
            future.set_exception(ex)
            with contextlib.suppress(BaseException):
                # Clear the flag as its normal that nothing
                # will wait for this future to be resolved
                # if there are no concurrent requirements fetches.
                await future
            raise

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

        exceptions: list[Exception] = []
        # We don't create tasks here since everything waits for the pip lock
        # anyways and we want to make sure we don't start a bunch of tasks
        # that will just wait for the lock.
        for dep in deps_to_check:
            # We want all the async_get_integration_with_requirements calls to
            # happen even if one fails. So we catch the exception and store it
            # to raise the first one after all are done to behave like asyncio
            # gather.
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

        if exceptions:
            raise exceptions[0]

    async def async_process_requirements(
        self, name: str, requirements: list[str]
    ) -> None:
        """Install the requirements for a component or platform.

        This method is a coroutine. It will raise RequirementsNotFound
        if an requirement can't be satisfied.
        """
        from packaging.requirements import Requirement

        if self.hass.config.skip_pip_packages:
            skipped_requirements = {
                req
                for req in requirements
                if Requirement(req).name in self.hass.config.skip_pip_packages
            }

            for req in skipped_requirements:
                _LOGGER.warning("Skipping requirement %s. This may cause issues", req)

            requirements = [r for r in requirements if r not in skipped_requirements]

        # Check for previously failed requirements
        failed_requirements = self.dependency_resolver.check_requirements_failed(requirements)
        if failed_requirements:
            for req in failed_requirements:
                _LOGGER.info(
                    (
                        "Multiple attempts to install %s failed, install will be"
                        " retried after next configuration check or restart"
                    ),
                    req,
                )
            raise RequirementsNotFound(name, failed_requirements)

        # Find missing requirements
        if not (missing := self.dependency_resolver.find_missing_requirements(requirements)):
            return

        # Install missing requirements
        installed, failures = await self.installation_executor.install_requirements(name, missing)
        
        # Update caches
        self.dependency_resolver.mark_requirements_installed(installed)
        self.dependency_resolver.mark_requirements_failed(failures)
        
        if failures:
            raise RequirementsNotFound(name, list(failures))

    async def async_load_installed_versions(
        self, requirements: set[str]
    ) -> None:
        """Load the installed version of requirements."""
        await self.dependency_resolver.load_installed_versions(requirements)

    def clear_install_history(self) -> None:
        """Forget the install history."""
        self.dependency_resolver.clear_failure_history()
