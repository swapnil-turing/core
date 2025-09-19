#!/usr/bin/env python3
"""
Example demonstrating how to use the new plugin hooks feature in Home Assistant.

This example shows how to create custom plugin hooks that execute during
different phases of Home Assistant startup.
"""

import asyncio
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.runner import RuntimeConfig, PluginHookEvent

# Set up logging
logging.basicConfig(level=logging.INFO)
_LOGGER = logging.getLogger(__name__)


async def pre_bootstrap_hook(runtime_config: RuntimeConfig) -> None:
    """Hook executed before bootstrap process begins."""
    _LOGGER.info("=== PRE-BOOTSTRAP HOOK ===")
    _LOGGER.info("Config directory: %s", runtime_config.config_dir)
    _LOGGER.info("Safe mode: %s", runtime_config.safe_mode)
    _LOGGER.info("Debug mode: %s", runtime_config.debug)


async def post_bootstrap_hook(hass: HomeAssistant) -> None:
    """Hook executed after bootstrap process completes."""
    _LOGGER.info("=== POST-BOOTSTRAP HOOK ===")
    _LOGGER.info("Home Assistant version: %s", hass.version)
    _LOGGER.info("Config directory: %s", hass.config.config_dir)
    _LOGGER.info("Components loaded: %d", len(hass.config.components))


async def pre_core_setup_hook(hass: HomeAssistant) -> None:
    """Hook executed before core setup."""
    _LOGGER.info("=== PRE-CORE SETUP HOOK ===")
    _LOGGER.info("Current state: %s", hass.state)
    _LOGGER.info("Available services: %d", len(hass.services.async_services()))


async def post_core_setup_hook(hass: HomeAssistant) -> None:
    """Hook executed after core setup."""
    _LOGGER.info("=== POST-CORE SETUP HOOK ===")
    _LOGGER.info("Current state: %s", hass.state)
    _LOGGER.info("Config entries: %d", len(hass.config_entries.async_entries()))


async def pre_start_hook(hass: HomeAssistant) -> None:
    """Hook executed before Home Assistant starts."""
    _LOGGER.info("=== PRE-START HOOK ===")
    _LOGGER.info("Current state: %s", hass.state)
    _LOGGER.info("All components: %s", ", ".join(sorted(hass.config.components)))


async def post_start_hook(hass: HomeAssistant) -> None:
    """Hook executed after Home Assistant starts."""
    _LOGGER.info("=== POST-START HOOK ===")
    _LOGGER.info("Current state: %s", hass.state)
    _LOGGER.info("Startup complete! Home Assistant is now running.")


def create_runtime_config_with_hooks(config_dir: str) -> RuntimeConfig:
    """Create a RuntimeConfig with custom plugin hooks."""
    
    # Define plugin hooks
    startup_hooks = {
        PluginHookEvent.PRE_BOOTSTRAP: [pre_bootstrap_hook],
        PluginHookEvent.POST_BOOTSTRAP: [post_bootstrap_hook],
        PluginHookEvent.PRE_CORE_SETUP: [pre_core_setup_hook],
        PluginHookEvent.POST_CORE_SETUP: [post_core_setup_hook],
        PluginHookEvent.PRE_START: [pre_start_hook],
        PluginHookEvent.POST_START: [post_start_hook],
    }
    
    # Create RuntimeConfig with hooks
    runtime_config = RuntimeConfig(
        config_dir=config_dir,
        verbose=True,  # Enable verbose logging
        debug=True,    # Enable debug mode
        startup_hooks=startup_hooks,  # Add custom hooks
    )
    
    return runtime_config


def main():
    """Main function to demonstrate plugin hooks usage."""
    import sys
    import os
    
    # Example usage
    if len(sys.argv) > 1:
        config_dir = sys.argv[1]
    else:
        config_dir = os.path.expanduser("~/.homeassistant")
    
    print(f"Creating RuntimeConfig with plugin hooks for config directory: {config_dir}")
    
    # Create RuntimeConfig with custom hooks
    runtime_config = create_runtime_config_with_hooks(config_dir)
    
    print("Plugin hooks configured:")
    for event, hooks in runtime_config.startup_hooks.items():
        print(f"  {event}: {len(hooks)} hook(s)")
    
    print("\nTo use this with Home Assistant, you would pass this RuntimeConfig")
    print("to the homeassistant.runner.run() function.")
    
    # Note: We can't actually run Home Assistant here as it would require
    # the full Home Assistant environment, but this demonstrates how to
    # configure the plugin hooks.


if __name__ == "__main__":
    main()
