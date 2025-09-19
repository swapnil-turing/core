"""Tests for startup optimization mechanisms."""

import asyncio
from time import monotonic
from unittest.mock import Mock, patch

from homeassistant import bootstrap, setup
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_get_slow_integrations, async_optimize_setup_order


async def test_setup_order_optimization() -> None:
    """Test that setup order optimization works correctly."""
    hass = Mock(spec=HomeAssistant)

    # Test with mixed heavy and light integrations
    domains = {
        "light", "switch", "sensor", "recorder", "history", "cloud",
        "google_assistant", "mqtt", "automation"
    }

    optimized_order = async_optimize_setup_order(hass, domains)

    # Heavy integrations should come first
    heavy_integrations = {
        "recorder", "history", "cloud", "google_assistant", "mqtt", "automation"
    }

    # Check that heavy integrations appear before light ones
    heavy_indices = [optimized_order.index(domain) for domain in heavy_integrations if domain in optimized_order]
    light_indices = [optimized_order.index(domain) for domain in domains - heavy_integrations]

    if heavy_indices and light_indices:
        assert max(heavy_indices) < min(light_indices), "Heavy integrations should be setup before light ones"


async def test_slow_integration_detection(hass: HomeAssistant) -> None:
    """Test detection of slow integrations."""
    # Mock some setup times
    with patch("homeassistant.setup._setup_times") as mock_setup_times:
        mock_setup_times.return_value = {
            "fast_integration": {None: {"setup": 1.0}},
            "slow_integration": {None: {"setup": 8.0}},
            "medium_integration": {None: {"setup": 3.5}},
        }

        slow_integrations = async_get_slow_integrations(hass, threshold=5.0)

        assert "slow_integration" in slow_integrations
        assert slow_integrations["slow_integration"] == 8.0
        assert "fast_integration" not in slow_integrations
        assert "medium_integration" not in slow_integrations


async def test_heavy_integration_scheduling() -> None:
    """Test that heavy integrations are scheduled with limited concurrency."""
    hass = Mock(spec=HomeAssistant)
    config = {}

    # Mock the async_setup_component to track calls
    setup_calls = []

    async def mock_async_setup_component(hass, domain, config):
        setup_calls.append(domain)
        await asyncio.sleep(0.1)  # Simulate setup time
        return True

    with patch("homeassistant.bootstrap.async_setup_component", side_effect=mock_async_setup_component):
        with patch("homeassistant.bootstrap.gather_with_limited_concurrency") as mock_gather:
            mock_gather.return_value = [True] * 6  # Mock successful setup results

            # Test with heavy integrations
            heavy_domains = {"recorder", "history", "cloud", "google_assistant", "mqtt", "automation"}

            await bootstrap._async_setup_multi_components(hass, heavy_domains, config)

            # Verify that gather_with_limited_concurrency was called with concurrency limit of 3
            mock_gather.assert_called_once()
            call_args = mock_gather.call_args
            assert call_args[0][0] == 3  # First argument should be the concurrency limit


async def test_deferred_integration_setup() -> None:
    """Test deferred integration setup mechanism."""
    hass = Mock(spec=HomeAssistant)
    config = {}
    deferred_domains = {"history", "cloud", "google_assistant"}

    setup_calls = []

    async def mock_async_setup_component(hass, domain, config):
        setup_calls.append(domain)
        return True

    with patch("homeassistant.bootstrap.async_setup_component", side_effect=mock_async_setup_component):
        with patch("homeassistant.bootstrap.gather_with_limited_concurrency") as mock_gather:
            mock_gather.return_value = [True] * 3  # Mock successful setup results

            # Start deferred setup
            start_time = monotonic()
            await bootstrap._async_setup_deferred_integrations(hass, deferred_domains, config)
            elapsed = monotonic() - start_time

            # Verify that gather_with_limited_concurrency was called with concurrency limit of 2
            mock_gather.assert_called_once()
            call_args = mock_gather.call_args
            assert call_args[0][0] == 2  # First argument should be the concurrency limit
