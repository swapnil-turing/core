"""Simple tests for plugin hooks functionality without full HA imports."""

import asyncio
from typing import Any, Callable, Coroutine


# Minimal types for testing
PluginHook = Callable[[Any], Coroutine[Any, Any, None] | None]
PluginHooks = dict[str, list[PluginHook]]


class PluginHookEvent:
    """Constants for plugin hook events during startup."""

    PRE_BOOTSTRAP = "pre_bootstrap"
    POST_BOOTSTRAP = "post_bootstrap"
    PRE_CORE_SETUP = "pre_core_setup"
    POST_CORE_SETUP = "post_core_setup"
    PRE_INTEGRATION_SETUP = "pre_integration_setup"
    POST_INTEGRATION_SETUP = "post_integration_setup"
    PRE_START = "pre_start"
    POST_START = "post_start"


class PluginHookManager:
    """Manager for plugin hooks during Home Assistant startup."""

    def __init__(self, hooks: PluginHooks) -> None:
        """Initialize the plugin hook manager."""
        self.hooks = hooks

    async def execute_hooks(self, event: str, context: Any) -> None:
        """Execute all hooks for a given event."""
        if event not in self.hooks:
            return

        print(f"Executing {len(self.hooks[event])} plugin hooks for event: {event}")
        
        # Execute hooks concurrently
        tasks = []
        for hook in self.hooks[event]:
            try:
                result = hook(context)
                if result is not None:
                    tasks.append(result)
            except Exception:
                print(f"Error executing plugin hook for event: {event}")
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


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
    assert hook1_called, "hook1 should have been called"
    assert hook2_called, "hook2 should have been called"
    print("✓ PluginHookManager test passed")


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
    
    print("✓ Empty hooks test passed")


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
    assert hook1_called, "hook1 should have been attempted"
    assert hook2_called, "hook2 should have been called"
    print("✓ Hook exception handling test passed")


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
    print("✓ Plugin hook events test passed")


async def run_all_tests():
    """Run all tests."""
    print("Running plugin hooks tests...")
    
    await test_plugin_hook_manager()
    await test_plugin_hook_manager_empty_hooks()
    await test_plugin_hook_manager_hook_exception()
    await test_plugin_hook_events()
    
    print("\nAll tests passed! ✅")


if __name__ == "__main__":
    asyncio.run(run_all_tests())
