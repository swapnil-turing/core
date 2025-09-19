# Home Assistant Plugin Hooks

This document describes the new plugin hooks feature that allows custom code to be executed during different phases of Home Assistant startup.

## Overview

The plugin hooks feature enables developers and advanced users to inject custom logic at key points during Home Assistant's startup process. This is useful for:

- Custom initialization logic
- System validation
- Performance monitoring
- Custom logging and debugging
- Integration with external systems
- Startup optimization

## Plugin Hook Events

The following plugin hook events are available:

| Event | Description | Context |
|-------|-------------|---------|
| `pre_bootstrap` | Executed before the bootstrap process begins | `RuntimeConfig` |
| `post_bootstrap` | Executed after the bootstrap process completes | `HomeAssistant` |
| `pre_core_setup` | Executed before core setup | `HomeAssistant` |
| `post_core_setup` | Executed after core setup | `HomeAssistant` |
| `pre_integration_setup` | Executed before integration setup | `HomeAssistant` |
| `post_integration_setup` | Executed after integration setup | `HomeAssistant` |
| `pre_start` | Executed before Home Assistant starts | `HomeAssistant` |
| `post_start` | Executed after Home Assistant starts | `HomeAssistant` |

## Usage

### Basic Example

```python
import asyncio
from homeassistant.runner import RuntimeConfig, PluginHookEvent

async def my_pre_bootstrap_hook(runtime_config):
    """Custom logic before bootstrap."""
    print(f"Starting Home Assistant with config: {runtime_config.config_dir}")

async def my_post_start_hook(hass):
    """Custom logic after startup."""
    print(f"Home Assistant started! Current state: {hass.state}")

# Create RuntimeConfig with plugin hooks
runtime_config = RuntimeConfig(
    config_dir="/path/to/config",
    startup_hooks={
        PluginHookEvent.PRE_BOOTSTRAP: [my_pre_bootstrap_hook],
        PluginHookEvent.POST_START: [my_post_start_hook],
    }
)

# Use with homeassistant.runner.run()
from homeassistant.runner import run
exit_code = run(runtime_config)
```

### Advanced Example

```python
import asyncio
import logging
from datetime import datetime
from homeassistant.runner import RuntimeConfig, PluginHookEvent
from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

class StartupMonitor:
    """Monitor Home Assistant startup performance."""
    
    def __init__(self):
        self.start_time = None
        self.phase_times = {}
    
    async def pre_bootstrap_hook(self, runtime_config):
        """Record startup start time."""
        self.start_time = datetime.now()
        _LOGGER.info("Home Assistant startup started at %s", self.start_time)
    
    async def post_bootstrap_hook(self, hass: HomeAssistant):
        """Record bootstrap completion time."""
        bootstrap_time = datetime.now()
        self.phase_times['bootstrap'] = bootstrap_time - self.start_time
        _LOGGER.info("Bootstrap completed in %s", self.phase_times['bootstrap'])
    
    async def post_start_hook(self, hass: HomeAssistant):
        """Record total startup time."""
        total_time = datetime.now() - self.start_time
        _LOGGER.info("Total startup time: %s", total_time)
        
        # Log performance metrics
        _LOGGER.info("Startup performance metrics:")
        for phase, duration in self.phase_times.items():
            _LOGGER.info("  %s: %s", phase, duration)

# Create monitor instance
monitor = StartupMonitor()

# Create RuntimeConfig with monitoring hooks
runtime_config = RuntimeConfig(
    config_dir="/path/to/config",
    verbose=True,
    startup_hooks={
        PluginHookEvent.PRE_BOOTSTRAP: [monitor.pre_bootstrap_hook],
        PluginHookEvent.POST_BOOTSTRAP: [monitor.post_bootstrap_hook],
        PluginHookEvent.POST_START: [monitor.post_start_hook],
    }
)
```

### Error Handling

Plugin hooks should handle exceptions gracefully to avoid disrupting the startup process:

```python
async def safe_hook(hass: HomeAssistant):
    """A hook with proper error handling."""
    try:
        # Your custom logic here
        await perform_custom_operation(hass)
    except Exception as e:
        _LOGGER.error("Custom hook failed: %s", e, exc_info=True)
        # Don't re-raise - let Home Assistant continue startup
```

## Implementation Details

### Hook Execution

- Hooks are executed concurrently using `asyncio.gather()`
- If a hook raises an exception, it's logged but doesn't stop other hooks or startup
- Hooks can be synchronous or asynchronous
- Each hook receives a context parameter (either `RuntimeConfig` or `HomeAssistant`)

### Performance Considerations

- Hooks should be lightweight and non-blocking
- Long-running operations should be executed in the executor
- Avoid heavy computations or I/O operations in hooks
- Use logging sparingly to avoid impacting startup performance

### Thread Safety

- All hooks are executed in the event loop thread
- Hooks should not block the event loop
- Use `hass.async_add_executor_job()` for blocking operations

## API Reference

### PluginHookEvent

Constants for plugin hook events:

```python
class PluginHookEvent:
    PRE_BOOTSTRAP = "pre_bootstrap"
    POST_BOOTSTRAP = "post_bootstrap"
    PRE_CORE_SETUP = "pre_core_setup"
    POST_CORE_SETUP = "post_core_setup"
    PRE_INTEGRATION_SETUP = "pre_integration_setup"
    POST_INTEGRATION_SETUP = "post_integration_setup"
    PRE_START = "pre_start"
    POST_START = "post_start"
```

### PluginHookManager

Manages the execution of plugin hooks:

```python
class PluginHookManager:
    def __init__(self, hooks: PluginHooks) -> None
    async def execute_hooks(self, event: str, context: Any) -> None
```

### RuntimeConfig

Extended to support plugin hooks:

```python
@dataclasses.dataclass(slots=True)
class RuntimeConfig:
    config_dir: str
    skip_pip: bool = False
    skip_pip_packages: list[str] = dataclasses.field(default_factory=list)
    recovery_mode: bool = False
    verbose: bool = False
    log_rotate_days: int | None = None
    log_file: str | None = None
    log_no_color: bool = False
    debug: bool = False
    open_ui: bool = False
    safe_mode: bool = False
    
    # NEW: Plugin hooks for startup customization
    startup_hooks: PluginHooks = dataclasses.field(default_factory=dict)
```

## Examples

### System Validation Hook

```python
async def validate_system_hook(runtime_config):
    """Validate system requirements before startup."""
    import shutil
    import psutil
    
    # Check disk space
    disk_usage = shutil.disk_usage(runtime_config.config_dir)
    if disk_usage.free < 1_000_000_000:  # 1GB
        _LOGGER.warning("Low disk space: %s bytes free", disk_usage.free)
    
    # Check memory
    memory = psutil.virtual_memory()
    if memory.percent > 90:
        _LOGGER.warning("High memory usage: %s%%", memory.percent)
```

### Custom Component Preloader

```python
async def preload_components_hook(hass: HomeAssistant):
    """Preload critical components for faster startup."""
    critical_components = ["http", "frontend", "api"]
    
    for component in critical_components:
        try:
            await hass.async_add_executor_job(
                hass.config.components.add, component
            )
            _LOGGER.info("Preloaded component: %s", component)
        except Exception as e:
            _LOGGER.error("Failed to preload %s: %s", component, e)
```

### Startup Notification

```python
async def startup_notification_hook(hass: HomeAssistant):
    """Send notification when Home Assistant starts."""
    try:
        # Wait a bit for services to be available
        await asyncio.sleep(5)
        
        # Send notification
        await hass.services.async_call(
            "notify", "mobile_app_your_device",
            {
                "title": "Home Assistant",
                "message": f"Home Assistant started successfully!\nVersion: {hass.version}"
            }
        )
    except Exception as e:
        _LOGGER.error("Failed to send startup notification: %s", e)
```

## Migration Guide

If you're currently using custom startup scripts or modifications, you can migrate to plugin hooks:

### Before (Custom Script)
```bash
#!/bin/bash
# Custom startup script
echo "Starting Home Assistant..."
# Custom validation
python3 -c "import shutil; print('Disk space:', shutil.disk_usage('/').free)"
# Start Home Assistant
hass -c /config
```

### After (Plugin Hooks)
```python
# In your custom startup script
async def custom_validation_hook(runtime_config):
    import shutil
    disk_usage = shutil.disk_usage(runtime_config.config_dir)
    print(f'Disk space: {disk_usage.free}')

runtime_config = RuntimeConfig(
    config_dir="/config",
    startup_hooks={
        PluginHookEvent.PRE_BOOTSTRAP: [custom_validation_hook]
    }
)

from homeassistant.runner import run
exit_code = run(runtime_config)
```

## Troubleshooting

### Hooks Not Executing

1. Verify the hook function signature is correct
2. Check that the event name matches `PluginHookEvent` constants
3. Ensure hooks are added to the `startup_hooks` dictionary
4. Check logs for error messages

### Performance Issues

1. Profile your hooks to identify bottlenecks
2. Move blocking operations to the executor
3. Reduce logging verbosity
4. Consider moving heavy operations to a separate integration

### Debugging

Enable debug logging to see hook execution details:

```python
import logging
logging.getLogger('homeassistant.runner').setLevel(logging.DEBUG)
```

This will show when hooks are executed and any errors that occur.
