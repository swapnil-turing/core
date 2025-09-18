"""Test the refactored RequirementsManager class."""

from unittest.mock import patch, MagicMock
import pytest

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.loader import IntegrationNotFound
from homeassistant.requirements import RequirementsManager, RequirementsNotFound


@pytest.fixture
def requirements_manager(hass: HomeAssistant) -> RequirementsManager:
    """Return a RequirementsManager instance."""
    return RequirementsManager(hass)


async def test_async_process_requirements_skip_pip_packages(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test processing requirements with skip_pip_packages config."""
    # Mock config to skip packages
    hass.config.skip_pip_packages = {"package1"}
    
    with patch.object(requirements_manager.dependency_resolver, "find_missing_requirements", return_value=[]):
        # Should not raise any exceptions
        await requirements_manager.async_process_requirements("test_component", ["package1==1.0.0"])


async def test_async_process_requirements_failed_requirements_in_history(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test processing requirements that have previously failed."""
    requirements = ["package1==1.0.0"]
    
    # Mock that the requirement has failed before
    with patch.object(requirements_manager.dependency_resolver, "check_requirements_failed", return_value=requirements):
        with pytest.raises(RequirementsNotFound) as exc_info:
            await requirements_manager.async_process_requirements("test_component", requirements)
        
        assert exc_info.value.domain == "test_component"
        assert exc_info.value.requirements == requirements


async def test_async_process_requirements_no_missing_requirements(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test processing requirements when none are missing."""
    requirements = ["package1==1.0.0"]
    
    # Mock that no requirements are missing
    with patch.object(requirements_manager.dependency_resolver, "find_missing_requirements", return_value=[]):
        # Should not raise any exceptions
        await requirements_manager.async_process_requirements("test_component", requirements)


async def test_async_process_requirements_installation_success(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test successful requirement installation."""
    requirements = ["package1==1.0.0"]
    missing_requirements = ["package1==1.0.0"]
    
    with patch.object(requirements_manager.dependency_resolver, "find_missing_requirements", return_value=missing_requirements):
        with patch.object(requirements_manager.installation_executor, "install_requirements", return_value=({"package1==1.0.0"}, set())):
            with patch.object(requirements_manager.dependency_resolver, "mark_requirements_installed") as mock_mark_installed:
                with patch.object(requirements_manager.dependency_resolver, "mark_requirements_failed") as mock_mark_failed:
                    # Should not raise any exceptions
                    await requirements_manager.async_process_requirements("test_component", requirements)
                    
                    mock_mark_installed.assert_called_once_with({"package1==1.0.0"})
                    mock_mark_failed.assert_called_once_with(set())


async def test_async_process_requirements_installation_failure(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test failed requirement installation."""
    requirements = ["package1==1.0.0"]
    missing_requirements = ["package1==1.0.0"]
    
    with patch.object(requirements_manager.dependency_resolver, "find_missing_requirements", return_value=missing_requirements):
        with patch.object(requirements_manager.installation_executor, "install_requirements", return_value=(set(), {"package1==1.0.0"})):
            with patch.object(requirements_manager.dependency_resolver, "mark_requirements_installed") as mock_mark_installed:
                with patch.object(requirements_manager.dependency_resolver, "mark_requirements_failed") as mock_mark_failed:
                    with pytest.raises(RequirementsNotFound) as exc_info:
                        await requirements_manager.async_process_requirements("test_component", requirements)
                    
                    assert exc_info.value.domain == "test_component"
                    assert exc_info.value.requirements == ["package1==1.0.0"]
                    
                    mock_mark_installed.assert_called_once_with(set())
                    mock_mark_failed.assert_called_once_with({"package1==1.0.0"})


async def test_async_load_installed_versions(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test loading installed versions."""
    requirements = {"package1==1.0.0", "package2==2.0.0"}
    
    with patch.object(requirements_manager.dependency_resolver, "load_installed_versions") as mock_load:
        await requirements_manager.async_load_installed_versions(requirements)
        mock_load.assert_called_once_with(requirements)


def test_clear_install_history(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test clearing install history."""
    with patch.object(requirements_manager.dependency_resolver, "clear_failure_history") as mock_clear:
        requirements_manager.clear_install_history()
        mock_clear.assert_called_once()


async def test_async_get_integration_with_requirements_cached(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test getting integration with requirements from cache."""
    # Mock cached integration
    mock_integration = MagicMock()
    requirements_manager.integrations_with_reqs["test_domain"] = mock_integration
    
    result = await requirements_manager.async_get_integration_with_requirements("test_domain")
    assert result is mock_integration


async def test_async_get_integration_with_requirements_future(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test getting integration with requirements from future."""
    # Mock future integration
    mock_integration = MagicMock()
    future = hass.loop.create_future()
    future.set_result(mock_integration)
    requirements_manager.integrations_with_reqs["test_domain"] = future
    
    result = await requirements_manager.async_get_integration_with_requirements("test_domain")
    assert result is mock_integration


async def test_async_get_integration_with_requirements_new_integration(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test getting new integration with requirements."""
    mock_integration = MagicMock()
    mock_integration.domain = "test_domain"
    mock_integration.requirements = []
    mock_integration.dependencies = []
    mock_integration.after_dependencies = []
    mock_integration.is_built_in = True
    
    with patch("homeassistant.requirements.requirements_manager.async_get_integration", return_value=mock_integration):
        with patch.object(requirements_manager, "_async_process_integration") as mock_process:
            result = await requirements_manager.async_get_integration_with_requirements("test_domain")
            
            assert result is mock_integration
            mock_process.assert_called_once()


async def test_async_get_integration_with_requirements_integration_not_found(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test getting integration that doesn't exist."""
    with patch("homeassistant.requirements.requirements_manager.async_get_integration", side_effect=IntegrationNotFound("test_domain")):
        with pytest.raises(IntegrationNotFound):
            await requirements_manager.async_get_integration_with_requirements("test_domain")


async def test_async_get_integration_with_requirements_cleanup_on_error(
    hass: HomeAssistant, requirements_manager: RequirementsManager
) -> None:
    """Test that cache is cleaned up on error."""
    with patch("homeassistant.requirements.requirements_manager.async_get_integration", side_effect=Exception("Test error")):
        with pytest.raises(Exception):
            await requirements_manager.async_get_integration_with_requirements("test_domain")
        
        # Cache should be cleaned up
        assert "test_domain" not in requirements_manager.integrations_with_reqs
