"""Tests for plugin hooks functionality."""

import asyncio
from unittest.mock import Mock, patch

from homeassistant.core import HomeAssistant
from homeassistant.runner import (
    RuntimeConfig,
    PluginHookManager,
    PluginHookEvent,
)


async def test_plugin_hook_manager() -> None:
    """Test PluginHookManager executes hooks correctly."""
    
    # Create mock hooks
    hook1_called = False
    hook2_called = False
    
    async def hook1(context):
        nonlocal hook1_called
        hook1_called = True
        assert context == "test_context"
    
    async def hook2(context):
        nonlocal hook2_called
        hook2_called = True
        assert context == "test_context"
    
    # Create plugin hooks configuration
    hooks = {
        "test_event": [hook1, hook2],
        "other_event": [hook1],
    }
    
    # Create hook manager
    manager = PluginHookManager(hooks)
    
    # Execute hooks for test_event
    await manager.execute_hooks("test_event", "test_context")
    
    # Verify hooks were called
    assert hook1_called
    assert hook2_called


async def test_plugin_hook_manager_empty_hooks() -> None:
    """Test PluginHookManager handles empty hooks gracefully."""
    
    # Create plugin hooks configuration with no hooks for test_event
    hooks = {
        "other_event": [],
    }
    
    # Create hook manager
    manager = PluginHookManager(hooks)
    
    # Execute hooks for test_event (should not raise error)
    await manager.execute_hooks("test_event", "test_context")
    
    # Should complete without error


async def test_plugin_hook_manager_hook_exception() -> None:
    """Test PluginHookManager handles hook exceptions gracefully."""
    
    # Create mock hooks where one fails
    hook1_called = False
    hook2_called = False
    
    async def hook1(context):
        nonlocal hook1_called
        hook1_called = True
        raise ValueError("Hook failed")
    
    async def hook2(context):
        nonlocal hook2_called
        hook2_called = True
        assert context == "test_context"
    
    # Create plugin hooks configuration
    hooks = {
        "test_event": [hook1, hook2],
    }
    
    # Create hook manager
    manager = PluginHookManager(hooks)
    
    # Execute hooks for test_event (should not raise error despite hook1 failing)
    await manager.execute_hooks("test_event", "test_context")
    
    # Verify both hooks were attempted
    assert hook1_called
    assert hook2_called


async def test_runtime_config_with_hooks() -> None:
    """Test RuntimeConfig accepts plugin hooks."""
    
    async def test_hook(context):
        pass
    
    # Create RuntimeConfig with hooks
    hooks = {
        PluginHookEvent.PRE_BOOTSTRAP: [test_hook],
        PluginHookEvent.POST_BOOTSTRAP: [test_hook],
    }
    
    config = RuntimeConfig(
        config_dir="/test/config",
        startup_hooks=hooks,
    )
    
    # Verify hooks are set
    assert config.startup_hooks == hooks
    assert len(config.startup_hooks[PluginHookEvent.PRE_BOOTSTRAP]) == 1
    assert len(config.startup_hooks[PluginHookEvent.POST_BOOTSTRAP]) == 1


async def test_runtime_config_default_hooks() -> None:
    """Test RuntimeConfig has empty hooks by default."""
    
    # Create RuntimeConfig without hooks
    config = RuntimeConfig(config_dir="/test/config")
    
    # Verify default hooks are empty
    assert config.startup_hooks == {}


async def test_plugin_hook_events() -> None:
    """Test all plugin hook events are defined."""
    
    # Verify all expected events are defined
    assert PluginHookEvent.PRE_BOOTSTRAP == "pre_bootstrap"
    assert PluginHookEvent.POST_BOOTSTRAP == "post_bootstrap"
    assert PluginHookEvent.PRE_CORE_SETUP == "pre_core_setup"
    assert PluginHookEvent.POST_CORE_SETUP == "post_core_setup"
    assert PluginHookEvent.PRE_INTEGRATION_SETUP == "pre_integration_setup"
    assert PluginHookEvent.POST_INTEGRATION_SETUP == "post_integration_setup"
    assert PluginHookEvent.PRE_START == "pre_start"
    assert PluginHookEvent.POST_START == "post_start"


async def test_homeassistant_runtime_config() -> None:
    """Test HomeAssistant can store and use runtime config."""
    
    hass = Mock(spec=HomeAssistant)
    
    # Mock the runtime config
    runtime_config = Mock()
    runtime_config.startup_hooks = {
        PluginHookEvent.PRE_START: [Mock()],
    }
    
    # Set runtime config
    hass.set_runtime_config(runtime_config)
    
    # Verify it was set
    assert hass._runtime_config == runtime_config
