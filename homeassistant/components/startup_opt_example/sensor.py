"""Example sensor demonstrating lazy loading of heavy dependencies."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from . import DOMAIN, np, pd, sklearn

_LOGGER = logging.getLogger(__name__)


class StartupOptCoordinator(DataUpdateCoordinator):
    """Coordinator for startup optimization example."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=None,  # Manual updates only for demo
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from API."""
        # Heavy computation only happens when actually needed
        # This demonstrates how lazy imports work
        
        _LOGGER.info("Performing heavy computation with lazy-loaded dependencies")
        
        # These imports happen only when this method is called
        # not during integration setup
        if np:
            # Create some sample data with numpy
            data = np.random.rand(1000, 10)
            result = np.mean(data, axis=0)
            _LOGGER.info("Computed mean using numpy: %s", result[:3])  # Log first 3 values
        
        if pd:
            # Create a DataFrame with pandas
            df = pd.DataFrame({
                'A': np.random.rand(100),
                'B': np.random.rand(100),
                'C': np.random.rand(100)
            })
            stats = df.describe()
            _LOGGER.info("Computed statistics using pandas")
        
        if sklearn:
            # Simple machine learning example
            from sklearn.preprocessing import StandardScaler
            scaler = StandardScaler()
            scaled_data = scaler.fit_transform(np.random.rand(100, 5))
            _LOGGER.info("Performed scaling using sklearn")
        
        return {
            "computation_complete": True,
            "samples_processed": 1000,
            "libraries_used": ["numpy", "pandas", "sklearn"]
        }


class StartupOptSensor(SensorEntity):
    """Example sensor that uses lazy-loaded heavy dependencies."""

    def __init__(self, coordinator: StartupOptCoordinator) -> None:
        """Initialize the sensor."""
        self._coordinator = coordinator
        self._attr_name = "Startup Optimization Example"
        self._attr_unique_id = "startup_opt_example"

    @property
    def native_value(self) -> str:
        """Return the state of the sensor."""
        if self._coordinator.data:
            return "active" if self._coordinator.data["computation_complete"] else "idle"
        return "unknown"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        if self._coordinator.data:
            return {
                "samples_processed": self._coordinator.data["samples_processed"],
                "libraries_used": ", ".join(self._coordinator.data["libraries_used"]),
                "lazy_loading": True,
            }
        return {}

    async def async_update(self) -> None:
        """Update the sensor."""
        await self._coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    coordinator = StartupOptCoordinator(hass)
    
    # Create sensor
    sensor = StartupOptSensor(coordinator)
    
    async_add_entities([sensor])
    
    _LOGGER.info(
        "Startup optimization example sensor created. "
        "Heavy dependencies will be loaded only when the sensor is updated."
    )
