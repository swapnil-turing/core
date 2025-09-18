#!/usr/bin/env python3
"""Simple test script to verify dry-run functionality."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from unittest.mock import Mock, patch
from homeassistant.core import HomeAssistant
from homeassistant.requirements import (
    RequirementsManager,
    async_process_requirements,
    get_dry_run_summary,
)


def test_dry_run_simulation():
    """Test dry-run simulation functionality."""
    print("Testing dry-run simulation...")
    
    # Mock HomeAssistant
    hass = Mock(spec=HomeAssistant)
    hass.config = Mock()
    hass.config.dry_run_requirements = True
    hass.config.skip_pip = False
    hass.config.skip_pip_packages = []
    hass.config.config_dir = "/tmp"
    hass.async_add_executor_job = Mock()
    
    # Mock the simulate_package_install function
    def mock_simulate(requirements):
        would_install = {"test-package==1.0.0"}
        already_installed = {"existing-package==2.0.0"}
        would_fail = set()
        return would_install, already_installed, would_fail
    
    hass.async_add_executor_job.side_effect = lambda func, *args: mock_simulate(*args)
    
    # Create manager and test
    manager = RequirementsManager(hass)
    
    # Test async_process_requirements in dry-run mode
    import asyncio
    
    async def run_test():
        await manager.async_process_requirements("test_component", ["test-package==1.0.0", "existing-package==2.0.0"])
        
        # Check statistics
        assert "test-package==1.0.0" in manager.dry_run_stats["would_install"]
        assert "existing-package==2.0.0" in manager.dry_run_stats["already_installed"]
        assert len(manager.dry_run_stats["would_fail"]) == 0
        
        # Check summary
        summary = manager.get_dry_run_summary()
        assert "DRY-RUN REQUIREMENTS SUMMARY" in summary
        assert "Would be installed: 1 packages" in summary
        assert "Already installed: 1 packages" in summary
        assert "test-package==1.0.0" in summary
        assert "existing-package==2.0.0" in summary
        
        print("✓ Dry-run simulation test passed!")
        print("Summary:")
        print(summary)
    
    asyncio.run(run_test())


def test_dry_run_with_failures():
    """Test dry-run mode with package failures."""
    print("\nTesting dry-run with failures...")
    
    # Mock HomeAssistant
    hass = Mock(spec=HomeAssistant)
    hass.config = Mock()
    hass.config.dry_run_requirements = True
    hass.config.skip_pip = False
    hass.config.skip_pip_packages = []
    hass.config.config_dir = "/tmp"
    hass.async_add_executor_job = Mock()
    
    # Mock the simulate_package_install function with failures
    def mock_simulate(requirements):
        would_install = {"test-package==1.0.0"}
        already_installed = set()
        would_fail = {"invalid-package=="}
        return would_install, already_installed, would_fail
    
    hass.async_add_executor_job.side_effect = lambda func, *args: mock_simulate(*args)
    
    # Create manager and test
    manager = RequirementsManager(hass)
    
    # Test async_process_requirements with failures
    import asyncio
    
    async def run_test():
        try:
            await manager.async_process_requirements("test_component", ["test-package==1.0.0", "invalid-package=="])
            assert False, "Should have raised RequirementsNotFound"
        except Exception as e:
            assert "RequirementsNotFound" in str(type(e))
            print("✓ Dry-run failure handling test passed!")
    
    asyncio.run(run_test())


def test_dry_run_disabled():
    """Test dry-run summary when disabled."""
    print("\nTesting dry-run disabled...")
    
    # Mock HomeAssistant with dry-run disabled
    hass = Mock(spec=HomeAssistant)
    hass.config = Mock()
    hass.config.dry_run_requirements = False
    
    manager = RequirementsManager(hass)
    summary = manager.get_dry_run_summary()
    
    assert summary == "Dry-run mode is not enabled"
    print("✓ Dry-run disabled test passed!")


if __name__ == "__main__":
    test_dry_run_simulation()
    test_dry_run_with_failures()
    test_dry_run_disabled()
    print("\n🎉 All dry-run tests passed!")
