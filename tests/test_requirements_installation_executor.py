"""Test the InstallationExecutor class."""

from unittest.mock import patch, MagicMock
import pytest

from homeassistant.core import HomeAssistant
from homeassistant.requirements.installation_executor import InstallationExecutor


@pytest.fixture
def installation_executor(hass: HomeAssistant) -> InstallationExecutor:
    """Return an InstallationExecutor instance."""
    return InstallationExecutor(hass)


async def test_pip_kwargs_virtual_env(installation_executor: InstallationExecutor) -> None:
    """Test pip_kwargs in virtual environment."""
    with patch("homeassistant.util.package.is_virtual_env", return_value=True):
        with patch("homeassistant.util.package.is_docker_env", return_value=False):
            kwargs = installation_executor._pip_kwargs("/config")
            
            assert "timeout" in kwargs
            assert "constraints" in kwargs
            assert "target" not in kwargs  # Should not add target in virtual env


async def test_pip_kwargs_docker_env(installation_executor: InstallationExecutor) -> None:
    """Test pip_kwargs in Docker environment."""
    with patch("homeassistant.util.package.is_virtual_env", return_value=False):
        with patch("homeassistant.util.package.is_docker_env", return_value=True):
            kwargs = installation_executor._pip_kwargs("/config")
            
            assert "timeout" in kwargs
            assert "constraints" in kwargs
            assert "target" not in kwargs  # Should not add target in Docker


async def test_pip_kwargs_regular_env(installation_executor: InstallationExecutor) -> None:
    """Test pip_kwargs in regular environment."""
    with patch("homeassistant.util.package.is_virtual_env", return_value=False):
        with patch("homeassistant.util.package.is_docker_env", return_value=False):
            kwargs = installation_executor._pip_kwargs("/config")
            
            assert "timeout" in kwargs
            assert "constraints" in kwargs
            assert "target" in kwargs  # Should add target in regular env
            assert kwargs["target"] == "/config/deps"


async def test_install_with_retry_success_first_try(installation_executor: InstallationExecutor) -> None:
    """Test install with retry succeeding on first try."""
    with patch("homeassistant.util.package.install_package", return_value=True) as mock_install:
        result = installation_executor._install_with_retry("package==1.0.0", {})
        
        assert result is True
        assert mock_install.call_count == 1


async def test_install_with_retry_success_after_failures(installation_executor: InstallationExecutor) -> None:
    """Test install with retry succeeding after some failures."""
    with patch("homeassistant.util.package.install_package", side_effect=[False, False, True]) as mock_install:
        result = installation_executor._install_with_retry("package==1.0.0", {})
        
        assert result is True
        assert mock_install.call_count == 3


async def test_install_with_retry_all_failures(installation_executor: InstallationExecutor) -> None:
    """Test install with retry all failures."""
    with patch("homeassistant.util.package.install_package", return_value=False) as mock_install:
        result = installation_executor._install_with_retry("package==1.0.0", {})
        
        assert result is False
        assert mock_install.call_count == 3  # MAX_INSTALL_FAILURES


async def test_install_requirements_if_missing_all_installed(installation_executor: InstallationExecutor) -> None:
    """Test install requirements when all are already installed."""
    requirements = ["package1==1.0.0", "package2==2.0.0"]
    
    with patch("homeassistant.util.package.is_installed", return_value=True):
        with patch("homeassistant.util.package.install_package") as mock_install:
            installed, failures = installation_executor._install_requirements_if_missing(requirements, {})
            
            assert installed == set(requirements)
            assert failures == set()
            assert mock_install.call_count == 0  # No installation needed


async def test_install_requirements_if_missing_some_missing(installation_executor: InstallationExecutor) -> None:
    """Test install requirements when some are missing."""
    requirements = ["package1==1.0.0", "package2==2.0.0"]
    
    def mock_is_installed(req):
        return req == "package1==1.0.0"  # First package is installed
    
    with patch("homeassistant.util.package.is_installed", side_effect=mock_is_installed):
        with patch("homeassistant.util.package.install_package", return_value=True) as mock_install:
            installed, failures = installation_executor._install_requirements_if_missing(requirements, {})
            
            assert installed == set(requirements)
            assert failures == set()
            assert mock_install.call_count == 1  # Only second package needs installation


async def test_install_requirements_if_missing_installation_fails(installation_executor: InstallationExecutor) -> None:
    """Test install requirements when installation fails."""
    requirements = ["package1==1.0.0"]
    
    with patch("homeassistant.util.package.is_installed", return_value=False):
        with patch("homeassistant.util.package.install_package", return_value=False):
            installed, failures = installation_executor._install_requirements_if_missing(requirements, {})
            
            assert installed == set()
            assert failures == set(requirements)


async def test_install_requirements_async(installation_executor: InstallationExecutor) -> None:
    """Test async install requirements."""
    requirements = ["package1==1.0.0"]
    
    with patch.object(installation_executor, "_pip_kwargs", return_value={"test": "kwargs"}):
        with patch.object(installation_executor, "_install_requirements_if_missing", return_value=({"package1==1.0.0"}, set())) as mock_install:
            installed, failures = await installation_executor.install_requirements("test_component", requirements)
            
            assert installed == {"package1==1.0.0"}
            assert failures == set()
            mock_install.assert_called_once_with(requirements, {"test": "kwargs"})


async def test_pip_lock_property(installation_executor: InstallationExecutor) -> None:
    """Test that pip_lock property returns the lock."""
    lock = installation_executor.pip_lock
    assert lock is not None
    # Should be the same lock instance
    assert installation_executor.pip_lock is lock
