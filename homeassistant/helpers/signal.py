"""Signal handling related helpers."""

import asyncio
import logging
import signal

from homeassistant.const import RESTART_EXIT_CODE
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import bind_hass
from homeassistant.util.hass_dict import HassKey

_LOGGER = logging.getLogger(__name__)

KEY_HA_STOP: HassKey[asyncio.Task[None]] = HassKey("homeassistant_stop")


@callback
@bind_hass
def async_register_signal_handling(hass: HomeAssistant) -> None:
    """Register system signal handler for core."""

    @callback
    def async_signal_handle(exit_code: int, *, graceful_reload: bool = False) -> None:
        """Wrap signal handling.

        * queue call to shutdown task
        * re-instate default handler
        * graceful_reload flag indicates this is a reload operation
        """
        hass.loop.remove_signal_handler(signal.SIGTERM)
        hass.loop.remove_signal_handler(signal.SIGINT)
        hass.loop.remove_signal_handler(signal.SIGHUP)
        hass.data[KEY_HA_STOP] = asyncio.create_task(hass.async_stop(exit_code, graceful_reload=graceful_reload))

    try:
        hass.loop.add_signal_handler(signal.SIGTERM, async_signal_handle, 0)
    except ValueError:
        _LOGGER.warning("Could not bind to SIGTERM")

    try:
        hass.loop.add_signal_handler(signal.SIGINT, async_signal_handle, 0)
    except ValueError:
        _LOGGER.warning("Could not bind to SIGINT")

    try:
        hass.loop.add_signal_handler(
            signal.SIGHUP, async_signal_handle, RESTART_EXIT_CODE, True  # graceful_reload=True
        )
    except ValueError:
        _LOGGER.warning("Could not bind to SIGHUP")
