"""Test the DependencyResolver class."""

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.requirements.dependency_resolver import DependencyResolver


@pytest.fixture
def dependency_resolver(hass: HomeAssistant) -> DependencyResolver:
    """Return a DependencyResolver instance."""
    return DependencyResolver(hass)


async def test_find_missing_requirements_empty_cache(dependency_resolver: DependencyResolver) -> None:
    """Test finding missing requirements with empty cache."""
    requirements = ["package1==1.0.0", "package2==2.0.0"]
    missing = dependency_resolver.find_missing_requirements(requirements)
    assert missing == requirements


async def test_find_missing_requirements_with_cache(dependency_resolver: DependencyResolver) -> None:
    """Test finding missing requirements with some cached."""
    # Mark some requirements as installed
    dependency_resolver.mark_requirements_installed({"package1==1.0.0"})
    
    requirements = ["package1==1.0.0", "package2==2.0.0"]
    missing = dependency_resolver.find_missing_requirements(requirements)
    assert missing == ["package2==2.0.0"]


async def test_mark_requirements_installed(dependency_resolver: DependencyResolver) -> None:
    """Test marking requirements as installed."""
    requirements = {"package1==1.0.0", "package2==2.0.0"}
    dependency_resolver.mark_requirements_installed(requirements)
    
    assert dependency_resolver.installed_cache == requirements


async def test_mark_requirements_failed(dependency_resolver: DependencyResolver) -> None:
    """Test marking requirements as failed."""
    requirements = {"package1==1.0.0", "package2==2.0.0"}
    dependency_resolver.mark_requirements_failed(requirements)
    
    assert dependency_resolver.failure_history == requirements


async def test_check_requirements_failed(dependency_resolver: DependencyResolver) -> None:
    """Test checking for previously failed requirements."""
    # Mark some requirements as failed
    dependency_resolver.mark_requirements_failed({"package1==1.0.0"})
    
    requirements = ["package1==1.0.0", "package2==2.0.0"]
    failed = dependency_resolver.check_requirements_failed(requirements)
    assert failed == ["package1==1.0.0"]


async def test_clear_cache(dependency_resolver: DependencyResolver) -> None:
    """Test clearing the cache."""
    # Add some data to caches
    dependency_resolver.mark_requirements_installed({"package1==1.0.0"})
    dependency_resolver.mark_requirements_failed({"package2==2.0.0"})
    
    # Clear cache
    dependency_resolver.clear_cache()
    
    assert dependency_resolver.installed_cache == set()
    assert dependency_resolver.failure_history == set()


async def test_clear_failure_history(dependency_resolver: DependencyResolver) -> None:
    """Test clearing only the failure history."""
    # Add some data to caches
    dependency_resolver.mark_requirements_installed({"package1==1.0.0"})
    dependency_resolver.mark_requirements_failed({"package2==2.0.0"})
    
    # Clear failure history only
    dependency_resolver.clear_failure_history()
    
    assert dependency_resolver.installed_cache == {"package1==1.0.0"}
    assert dependency_resolver.failure_history == set()


async def test_properties(dependency_resolver: DependencyResolver) -> None:
    """Test that properties return copies."""
    # Add some data
    dependency_resolver.mark_requirements_installed({"package1==1.0.0"})
    dependency_resolver.mark_requirements_failed({"package2==2.0.0"})
    
    # Get properties
    installed_cache = dependency_resolver.installed_cache
    failure_history = dependency_resolver.failure_history
    
    # Modify returned sets
    installed_cache.add("package3==3.0.0")
    failure_history.add("package4==4.0.0")
    
    # Original caches should be unchanged
    assert dependency_resolver.installed_cache == {"package1==1.0.0"}
    assert dependency_resolver.failure_history == {"package2==2.0.0"}
