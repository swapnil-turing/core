"""Tests for enhanced localized Home Assistant exceptions."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant, Context
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceNotFound,
    ServiceNotSupported,
    MaxLengthExceeded,
)


async def test_home_assistant_error_with_user_context_object(hass: HomeAssistant) -> None:
    """Test HomeAssistantError with user context as Context object."""
    
    context = Context(user_id="test_user_123")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Localized message for user"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
            user_context=context,
        )
        
        # Test that user_id is extracted from context
        assert error.user_id == "test_user_123"
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Localized message for user"


async def test_home_assistant_error_with_user_id_string(hass: HomeAssistant) -> None:
    """Test HomeAssistantError with user context as user_id string."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Localized message for user"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
            user_context="test_user_456",
        )
        
        # Test that user_id is set directly
        assert error.user_id == "test_user_456"
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Localized message for user"


async def test_home_assistant_error_without_user_context(hass: HomeAssistant) -> None:
    """Test HomeAssistantError without user context."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Default localized message"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
        )
        
        # Test that user_id is None
        assert error.user_id is None
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Default localized message"


async def test_service_not_found_with_user_context(hass: HomeAssistant) -> None:
    """Test ServiceNotFound with user context."""
    
    context = Context(user_id="service_user")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.homeassistant.exceptions.service_not_found.message": "Service not found: {domain}.{service}"
        }
        
        error = ServiceNotFound(
            domain="light",
            service="turn_on_special",
            user_context=context,
        )
        
        # Test that user_id is extracted from context
        assert error.user_id == "service_user"
        assert error.domain == "light"
        assert error.service == "turn_on_special"
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Service not found: light.turn_on_special"


async def test_service_not_supported_with_user_context(hass: HomeAssistant) -> None:
    """Test ServiceNotSupported with user context."""
    
    context = Context(user_id="support_user")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.homeassistant.exceptions.service_not_supported.message": "Service {service} not supported for {entity_id}"
        }
        
        error = ServiceNotSupported(
            domain="climate",
            service="set_temperature",
            entity_id="climate.living_room",
            user_context=context,
        )
        
        # Test that user_id is extracted from context
        assert error.user_id == "support_user"
        assert error.domain == "climate"
        assert error.service == "set_temperature"
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Service set_temperature not supported for climate.living_room"


async def test_max_length_exceeded_with_user_context(hass: HomeAssistant) -> None:
    """Test MaxLengthExceeded with user context."""
    
    context = Context(user_id="length_user")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.homeassistant.exceptions.max_length_exceeded.message": "Value {value} for {property_name} exceeds maximum length of {max_length}"
        }
        
        error = MaxLengthExceeded(
            value="very_long_string_that_exceeds_limit",
            property_name="entity_id",
            max_length=50,
            user_context=context,
        )
        
        # Test that user_id is extracted from context
        assert error.user_id == "length_user"
        assert error.value == "very_long_string_that_exceeds_limit"
        assert error.property_name == "entity_id"
        assert error.max_length == 50
        
        # Test that the error message is generated
        message = str(error)
        assert "very_long_string_that_exceeds_limit" in message
        assert "entity_id" in message
        assert "50" in message


async def test_user_language_preference_in_translation(hass: HomeAssistant) -> None:
    """Test that user language preference is used in translation."""
    
    context = Context(user_id="spanish_user")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations, \
         patch("homeassistant.helpers.translation.async_get_user_language") as mock_get_user_language:
        
        # Mock user language preference
        mock_get_user_language.return_value = "es"
        
        # Mock different translations for different languages
        def mock_get_translations_side_effect(hass, language, category):
            if language == "es":
                return {"component.test_domain.exceptions.test_key.message": "Mensaje en español"}
            else:
                return {"component.test_domain.exceptions.test_key.message": "English message"}
        
        mock_get_translations.side_effect = mock_get_translations_side_effect
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            user_context=context,
        )
        
        # Test that user language is used
        message = str(error)
        assert message == "Mensaje en español"
        
        # Verify user language helper was called
        mock_get_user_language.assert_called_once_with(hass, "spanish_user")


async def test_error_message_caching_with_user_context(hass: HomeAssistant) -> None:
    """Test that error messages are cached with user context."""
    
    context = Context(user_id="cache_user")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Cached message"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            user_context=context,
        )
        
        # First access - should call translation function
        message1 = str(error)
        assert message1 == "Cached message"
        
        # Second access - should use cached message
        message2 = str(error)
        assert message2 == "Cached message"
        
        # Translation function should only be called once due to caching
        assert mock_get_translations.call_count == 1
