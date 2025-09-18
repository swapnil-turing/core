"""Example integration demonstrating startup optimization techniques."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.lazy_import import lazy_import

_LOGGER = logging.getLogger(__name__)

# Lazy imports for heavy dependencies
# These will only be imported when actually used, not during integration setup
np = lazy_import("numpy")
pd = lazy_import("pandas")
sklearn = lazy_import("sklearn")

DOMAIN = "startup_opt_example"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Startup Optimization Example from a config entry."""
    _LOGGER.info("Setting up Startup Optimization Example integration")
    
    # Store the config entry
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = entry.data
    
    # Forward to platforms
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["sensor"])
    
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    
    return unload_ok
