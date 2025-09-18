"""Tests for requirements import verification."""

from __future__ import annotations

from unittest.mock import patch
import pytest

from homeassistant.requirements import (
    RequirementsManager,
    RequirementsNotFound,
    _verify_requirements_importable,
)
from homeassistant.core import HomeAssistant


async def test_verify_requirements_importable_success(hass: HomeAssistant) -> None:
    """Test successful verification of importable requirements."""
    requirements = ["requests>=2.0.0", "urllib3==1.26.0"]
    
    with patch("importlib.import_module") as mock_import:
        importable, failures = _verify_requirements_importable(requirements)
        
        assert len(importable) == 2
        assert len(failures) == 0
        assert mock_import.call_count == 2


async def test_verify_requirements_importable_failure(hass: HomeAssistant) -> None:
    """Test verification catches import failures."""
    requirements = ["failing-package>=1.0.0", "working-package==2.0.0"]
    
    def mock_import_side_effect(name):
        if name == "failing_package":
            raise ImportError("No module named 'failing_package'")
        return True
    
    with patch("importlib.import_module", side_effect=mock_import_side_effect):
        importable, failures = _verify_requirements_importable(requirements)
        
        assert len(importable) == 1
        assert len(failures) == 1
        assert "failing-package>=1.0.0" in failures
        assert "working-package==2.0.0" in importable


async def test_verify_requirements_importable_invalid_requirement(hass: HomeAssistant) -> None:
    """Test verification handles invalid requirement strings."""
    requirements = ["invalid-requirement-string", "requests>=2.0.0"]
    
    importable, failures = _verify_requirements_importable(requirements)
    
    assert len(importable) == 0
    assert len(failures) == 2  # Both should fail - invalid req and import check


async def test_requirements_manager_with_import_verification(hass: HomeAssistant) -> None:
    """Test RequirementsManager includes import verification."""
    manager = RequirementsManager(hass)
    
    requirements = ["test-package>=1.0.0"]
    
    with patch(
        "homeassistant.requirements._install_requirements_if_missing"
    ) as mock_install, patch(
        "homeassistant.requirements._verify_requirements_importable"
    ) as mock_verify, patch.object(
        hass, "async_add_executor_job"
    ) as mock_executor:
        
        # Mock successful installation
        mock_install.return_value = ({"test-package>=1.0.0"}, set())
        mock_executor.side_effect = lambda func, *args: func(*args)
        
        # Mock successful import verification
        mock_verify.return_value = ({"test-package>=1.0.0"}, set())
        
        # Should not raise an exception
        await manager._async_process_requirements("test_integration", requirements)
        
        # Verify both install and verification were called
        mock_install.assert_called_once()
        mock_verify.assert_called_once_with(["test-package>=1.0.0"])


async def test_requirements_manager_with_import_failure(hass: HomeAssistant) -> None:
    """Test RequirementsManager raises RequirementsNotFound when import fails."""
    manager = RequirementsManager(hass)
    
    requirements = ["failing-package>=1.0.0"]
    
    with patch(
        "homeassistant.requirements._install_requirements_if_missing"
    ) as mock_install, patch(
        "homeassistant.requirements._verify_requirements_importable"
    ) as mock_verify, patch.object(
        hass, "async_add_executor_job"
    ) as mock_executor:
        
        # Mock successful installation
        mock_install.return_value = ({"failing-package>=1.0.0"}, set())
        mock_executor.side_effect = lambda func, *args: func(*args)
        
        # Mock import verification failure
        mock_verify.return_value = (set(), {"failing-package>=1.0.0"})
        
        # Should raise RequirementsNotFound due to import failure
        with pytest.raises(RequirementsNotFound) as exc_info:
            await manager._async_process_requirements("test_integration", requirements)
        
        assert "failing-package>=1.0.0" in str(exc_info.value)
        mock_verify.assert_called_once_with(["failing-package>=1.0.0"])
