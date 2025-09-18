#!/usr/bin/env python3
"""Basic test to verify dry-run simulation function works."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from unittest.mock import Mock, patch
import logging

# Set up logging to see our debug messages
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def test_simulate_package_install():
    """Test the simulate_package_install function directly."""
    print("Testing simulate_package_install function...")
    
    # Import the function we want to test
    from homeassistant.util.package import simulate_package_install
    
    # Mock the is_installed function
    def mock_is_installed(requirement):
        return requirement == "existing-package==1.0.0"
    
    with patch('homeassistant.util.package.is_installed', side_effect=mock_is_installed):
        with patch('homeassistant.util.package.Requirement') as mock_requirement:
            # Mock Requirement to not raise exceptions for valid requirements
            def create_requirement(req_str):
                if "invalid" in req_str:
                    from packaging.requirements import InvalidRequirement
                    raise InvalidRequirement(f"Invalid requirement: {req_str}")
                return Mock()
            
            mock_requirement.side_effect = create_requirement
            
            # Test the function
            requirements = ["test-package==1.0.0", "existing-package==1.0.0", "invalid-package=="]
            would_install, already_installed, would_fail = simulate_package_install(requirements)
            
            print(f"Requirements: {requirements}")
            print(f"Would install: {would_install}")
            print(f"Already installed: {already_installed}")
            print(f"Would fail: {would_fail}")
            
            # Verify results
            assert "test-package==1.0.0" in would_install
            assert "existing-package==1.0.0" in already_installed
            assert "invalid-package==" in would_fail
            
            print("✓ simulate_package_install test passed!")


def test_requirements_manager_dry_run_stats():
    """Test RequirementsManager dry-run statistics tracking."""
    print("\nTesting RequirementsManager dry-run statistics...")
    
    # Create a simple mock setup
    hass = Mock()
    hass.config = Mock()
    hass.config.dry_run_requirements = True
    hass.async_add_executor_job = Mock()
    
    # Import and test the manager
    from homeassistant.requirements import RequirementsManager
    
    manager = RequirementsManager(hass)
    
    # Simulate some dry-run stats
    manager.dry_run_stats["would_install"] = {"package1==1.0.0", "package2==2.0.0"}
    manager.dry_run_stats["already_installed"] = {"package3==3.0.0"}
    manager.dry_run_stats["would_fail"] = {"bad-package=="}
    manager.dry_run_stats["skipped"] = {"skipped-package==1.0.0"}
    
    # Test summary generation
    summary = manager.get_dry_run_summary()
    print("Dry-run summary:")
    print(summary)
    
    # Verify summary contains expected elements
    assert "DRY-RUN REQUIREMENTS SUMMARY" in summary
    assert "Total packages processed: 4" in summary
    assert "Would be installed: 2 packages" in summary
    assert "Already installed: 1 packages" in summary
    assert "Would fail to install: 1 packages" in summary
    assert "package1==1.0.0" in summary
    assert "SUCCESS RATE: 75.0%" in summary
    
    print("✓ RequirementsManager dry-run statistics test passed!")


def test_dry_run_disabled():
    """Test dry-run summary when disabled."""
    print("\nTesting dry-run disabled...")
    
    hass = Mock()
    hass.config = Mock()
    hass.config.dry_run_requirements = False
    
    from homeassistant.requirements import RequirementsManager
    
    manager = RequirementsManager(hass)
    summary = manager.get_dry_run_summary()
    
    assert summary == "Dry-run mode is not enabled"
    print("✓ Dry-run disabled test passed!")


if __name__ == "__main__":
    try:
        test_simulate_package_install()
        test_requirements_manager_dry_run_stats()
        test_dry_run_disabled()
        print("\n🎉 All basic dry-run tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
