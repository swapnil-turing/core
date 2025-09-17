"""Helper functions for user-specific language preferences."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import callback

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


@callback
def async_get_user_language(hass: HomeAssistant, user_id: str) -> str | None:
    """Get the user's preferred language from frontend storage.

    Returns None if no language is set, in which case the system language should be used.
    """
    # For now, return None to use system language as fallback
    # This can be enhanced later to actually fetch user preferences
    # when we have a synchronous way to access user storage
    return None
