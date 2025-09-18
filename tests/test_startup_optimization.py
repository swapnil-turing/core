"""Test startup optimization improvements."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.lazy_import import lazy_import, LazyModule
from homeassistant.requirements import (
    RequirementsManager,
    async_process_requirements,
    async_preload_integration_requirements,
)
from homeassistant.loader import Integration


@pytest.fixture
def mock_hass():
    """Create a mock HomeAssistant instance."""
    hass = MagicMock(spec=HomeAssistant)
    hass.config = MagicMock()
    hass.config.skip_pip = False
    hass.config.skip_pip_packages = set()
    hass.config.config_dir = "/config"
    hass.async_add_executor_job = AsyncMock()
    hass.async_create_background_task = AsyncMock()
    return hass


@pytest.fixture
def requirements_manager(mock_hass):
    """Create a RequirementsManager instance."""
    return RequirementsManager(mock_hass)


@pytest.mark.asyncio
async def test_concurrent_requirement_installation(requirements_manager, mock_hass):
    """Test that requirements can be installed concurrently."""
    # Mock successful pip installations
    mock_hass.async_add_executor_job.side_effect = lambda func, *args: (
        ({"numpy", "pandas", "scikit-learn"}, set()) if "concurrently" in str(func) 
        else ({"numpy", "pandas", "scikit-learn"}, set())
    )
    
    requirements = ["numpy==1.21.0", "pandas==1.3.0", "scikit-learn==1.0.0"]
    
    # Should not raise an exception
    await requirements_manager.async_process_requirements("test_integration", requirements)
    
    # Verify concurrent installation was called
    assert mock_hass.async_add_executor_job.called
    call_args = mock_hass.async_add_executor_job.call_args
    assert "concurrently" in str(call_args[0][0]) or "concurrently" in str(call_args[0])


@pytest.mark.asyncio
async def test_lazy_import_functionality():
    """Test that lazy imports work correctly."""
    # Test successful lazy import
    lazy_math = lazy_import("math")
    
    # Should not be imported yet
    assert not lazy_math._imported
    
    # Access an attribute to trigger import
    result = lazy_math.sqrt(16)
    assert result == 4.0
    assert lazy_math._imported
    
    # Test lazy import of non-existent module
    lazy_fake = lazy_import("non_existent_module_12345")
    
    with pytest.raises(ImportError):
        _ = lazy_fake.some_attribute


@pytest.mark.asyncio
async def test_requirement_preloading(mock_hass):
    """Test that requirements can be preloaded for multiple integrations."""
    # Create mock integrations with requirements
    mock_integrations = []
    for i in range(3):
        integration = MagicMock(spec=Integration)
        integration.domain = f"test_integration_{i}"
        integration.requirements = [f"test-package-{i}==1.0.0"]
        mock_integrations.append(integration)
    
    # Mock the requirements manager
    with patch("homeassistant.requirements._async_get_manager") as mock_get_manager:
        mock_manager = MagicMock()
        mock_manager.async_preload_requirements = AsyncMock()
        mock_get_manager.return_value = mock_manager
        
        await async_preload_integration_requirements(mock_hass, mock_integrations)
        
        # Verify preloading was called
        mock_manager.async_preload_requirements.assert_called_once_with(mock_integrations)


@pytest.mark.asyncio
async def test_requirement_metadata_caching(requirements_manager):
    """Test that requirement metadata is cached."""
    requirement = "numpy>=1.21.0,<2.0.0"
    
    # First call should parse and cache
    metadata1 = requirements_manager._get_requirement_metadata(requirement)
    assert metadata1["name"] == "numpy"
    assert metadata1["specifier"] == ">=1.21.0,<2.0.0"
    
    # Second call should use cache
    metadata2 = requirements_manager._get_requirement_metadata(requirement)
    assert metadata1 == metadata2
    
    # Verify cache is being used
    assert requirement in requirements_manager._requirement_metadata_cache


@pytest.mark.asyncio
async def test_requirement_skip_optimization(mock_hass, requirements_manager):
    """Test that skipped requirements are handled efficiently."""
    mock_hass.config.skip_pip_packages = {"numpy", "pandas"}
    
    requirements = ["numpy==1.21.0", "pandas==1.3.0", "other-package==1.0.0"]
    
    # Mock the executor job to return success for non-skipped packages
    mock_hass.async_add_executor_job.return_value = ({"other-package"}, set())
    
    await requirements_manager.async_process_requirements("test_integration", requirements)
    
    # Verify that only non-skipped requirements were processed
    call_args = mock_hass.async_add_executor_job.call_args
    processed_requirements = call_args[0][1] if len(call_args[0]) > 1 else []
    assert "other-package==1.0.0" in processed_requirements
    assert "numpy==1.21.0" not in processed_requirements
    assert "pandas==1.3.0" not in processed_requirements


@pytest.mark.asyncio
async def test_concurrent_installation_performance():
    """Test that concurrent installation is faster than sequential."""
    import time
    from homeassistant.requirements import _install_multiple_requirements_concurrently
    
    # Mock requirements that take time to "install"
    def mock_install_with_retry(req, kwargs):
        time.sleep(0.1)  # Simulate installation time
        return True
    
    requirements = ["pkg1", "pkg2", "pkg3", "pkg4"]
    kwargs = {}
    
    # Test concurrent installation
    start_time = time.time()
    with patch("homeassistant.requirements._install_with_retry", side_effect=mock_install_with_retry):
        installed, failures = _install_multiple_requirements_concurrently(requirements, kwargs, max_workers=4)
    concurrent_time = time.time() - start_time
    
    # Test sequential installation (simulate the old behavior)
    start_time = time.time()
    installed_seq = set()
    failures_seq = set()
    for req in requirements:
        if mock_install_with_retry(req, kwargs):
            installed_seq.add(req)
        else:
            failures_seq.add(req)
    sequential_time = time.time() - start_time
    
    # Concurrent should be significantly faster (at least 2x for 4 packages)
    assert concurrent_time < sequential_time / 2, f"Concurrent: {concurrent_time:.2f}s, Sequential: {sequential_time:.2f}s"
    
    # All packages should be installed
    assert len(installed) == 4
    assert len(failures) == 0


@pytest.mark.asyncio
async def test_integration_lazy_loading_example():
    """Test the lazy loading pattern used in integrations."""
    # This demonstrates how integrations can use lazy imports
    from homeassistant.helpers.lazy_import import lazy_import
    
    # Simulate an integration that needs heavy dependencies
    np = lazy_import("numpy")
    pd = lazy_import("pandas")
    
    # These should not be imported yet
    assert not np._imported
    assert not pd._imported
    
    # Simulate integration setup (no imports should happen)
    async def setup_integration():
        """Simulate integration setup without importing heavy deps."""
        # Integration setup code here - no heavy imports
        return True
    
    setup_result = await setup_integration()
    assert setup_result
    
    # Heavy dependencies still not imported
    assert not np._imported
    assert not pd._imported
    
    # Simulate actual usage of heavy dependencies
    def use_heavy_dependencies():
        """Simulate using heavy dependencies when actually needed."""
        if np:
            data = np.array([1, 2, 3, 4, 5])
            return np.mean(data)
        return None
    
    result = use_heavy_dependencies()
    
    # Now numpy should be imported
    assert np._imported
    assert result == 3.0  # mean of [1, 2, 3, 4, 5]
