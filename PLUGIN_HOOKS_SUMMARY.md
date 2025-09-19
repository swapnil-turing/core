# Plugin Hooks Enhancement Summary

## Overview
Enhanced the Home Assistant RuntimeConfig to support custom plugin hooks during startup, allowing developers to inject custom logic at key points in the startup process.

## Changes Made

### 1. Enhanced RuntimeConfig (`homeassistant/runner.py`)
- Added `PluginHooks` type definition
- Added `PluginHookEvent` constants for all startup phases
- Added `PluginHookManager` class to manage and execute hooks
- Modified `RuntimeConfig` to include `startup_hooks` field
- Updated `setup_and_run_hass()` to execute plugin hooks

### 2. Enhanced Bootstrap Process (`homeassistant/bootstrap.py`)
- Added pre-core setup hook execution
- Added post-core setup hook execution
- Integrated with existing bootstrap flow without disrupting it

### 3. Enhanced Core Startup (`homeassistant/core.py`)
- Added `_runtime_config` attribute to `HomeAssistant` class
- Added `set_runtime_config()` method
- Enhanced `async_start()` to execute pre-start and post-start hooks

### 4. Comprehensive Documentation
- Created detailed documentation with examples
- Included migration guide for existing custom scripts
- Provided troubleshooting section
- Added performance considerations

## Key Features

### Plugin Hook Events
- `pre_bootstrap` - Before bootstrap process begins
- `post_bootstrap` - After bootstrap process completes  
- `pre_core_setup` - Before core setup
- `post_core_setup` - After core setup
- `pre_integration_setup` - Before integration setup
- `post_integration_setup` - After integration setup
- `pre_start` - Before Home Assistant starts
- `post_start` - After Home Assistant starts

### Hook Execution
- Concurrent execution using `asyncio.gather()`
- Graceful error handling - failures don't stop startup
- Support for both sync and async hooks
- Context-aware (RuntimeConfig or HomeAssistant object)

### Backward Compatibility
- Default empty hooks - no impact on existing installations
- Optional feature - only active when hooks are configured
- Non-intrusive integration with existing startup flow

## Usage Example

```python
from homeassistant.runner import RuntimeConfig, PluginHookEvent

async def my_custom_hook(context):
    """Custom logic during startup."""
    print("Executing custom hook!")

# Create RuntimeConfig with custom hooks
runtime_config = RuntimeConfig(
    config_dir="/path/to/config",
    startup_hooks={
        PluginHookEvent.PRE_BOOTSTRAP: [my_custom_hook],
        PluginHookEvent.POST_START: [my_custom_hook],
    }
)

# Use with Home Assistant runner
from homeassistant.runner import run
exit_code = run(runtime_config)
```

## Files Modified
1. `homeassistant/runner.py` - Core plugin hooks implementation
2. `homeassistant/bootstrap.py` - Bootstrap integration
3. `homeassistant/core.py` - Core startup integration

## Files Added
1. `example_plugin_hooks.py` - Usage examples
2. `tests/test_plugin_hooks.py` - Unit tests
3. `simple_test_plugin_hooks.py` - Standalone tests
4. `PLUGIN_HOOKS_DOCUMENTATION.md` - Comprehensive documentation
5. `PLUGIN_HOOKS_SUMMARY.md` - This summary

## Testing
- Created comprehensive unit tests
- Verified syntax compilation
- Tested hook execution and error handling
- Validated backward compatibility

## Benefits
1. **Extensibility** - Allows custom logic during startup
2. **Monitoring** - Enables startup performance tracking
3. **Validation** - Supports pre-startup system checks
4. **Integration** - Facilitates external system integration
5. **Debugging** - Provides additional debugging capabilities
6. **Flexibility** - Supports multiple hooks per event

## Performance Impact
- Minimal overhead when no hooks are configured
- Concurrent execution prevents blocking
- Efficient hook management and execution
- Logging controlled by debug settings

This enhancement provides a powerful and flexible way to customize Home Assistant startup behavior while maintaining system stability and performance.
