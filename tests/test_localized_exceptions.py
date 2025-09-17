"""Tests for localized HomeAssistantError functionality."""

from __future__ import annotations

from unittest.mock import Mock, patch

import pytest

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceNotFound,
    ServiceNotSupported,
)


async def test_basic_localized_error(hass: HomeAssistant) -> None:
    """Test basic localized error functionality."""
    
    # Mock the translation function
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Test error message"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
        )
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Test error message"


async def test_error_with_user_context(hass: HomeAssistant) -> None:
    """Test error with user context."""
    
    context = Context(user_id="test_user")
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Test error for user"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
            user_context=context,
        )
        
        # Test that user_id is extracted from context
        assert error.user_id == "test_user"
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Test error for user"


async def test_error_with_user_id_string(hass: HomeAssistant) -> None:
    """Test error with user_id as string."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Test error for user"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
            user_context="test_user",
        )
        
        # Test that user_id is set directly
        assert error.user_id == "test_user"
        
        # Test that the error message is generated
        message = str(error)
        assert message == "Test error for user"


async def test_service_not_found_with_user_context(hass: HomeAssistant) -> None:
    """Test ServiceNotFound error with user context."""
    
    context = Context(user_id="test_user")
    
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
        assert error.user_id == "test_user"
        assert error.domain == "light"
        assert error.service == "turn_on_special"
        
        # Test that the error message is generated
        message = str(error)
        assert "Service not found: light.turn_on_special" in message


async def test_service_not_supported_with_user_context(hass: HomeAssistant) -> None:
    """Test ServiceNotSupported error with user context."""
    
    context = Context(user_id="test_user")
    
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
        assert error.user_id == "test_user"
        assert error.domain == "climate"
        assert error.service == "set_temperature"
        
        # Test that the error message is generated
        message = str(error)
        assert "Service set_temperature not supported for climate.living_room" in message


async def test_error_without_translation_fallback(hass: HomeAssistant) -> None:
    """Test error fallback when translation is not found."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {}
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="nonexistent_key",
            translation_placeholders={"param": "value"},
        )
        
        # Test that the translation key is returned as fallback
        message = str(error)
        assert message == "nonexistent_key"


async def test_error_with_placeholders(hass: HomeAssistant) -> None:
    """Test error with placeholder substitution."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.device_error.message": "Device {device_name} failed with code {error_code}"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="device_error",
            translation_placeholders={
                "device_name": "Smart Light",
                "error_code": "TIMEOUT",
            },
        )
        
        # Test that placeholders are substituted
        message = str(error)
        assert message == "Device Smart Light failed with code TIMEOUT"


async def test_backward_compatibility(hass: HomeAssistant) -> None:
    """Test that existing code without user_context still works."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Test error message"
        }
        
        # Test old-style usage without user_context
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "value"},
        )
        
        # Test that user_id is None
        assert error.user_id is None
        
        # Test that the error message is still generated
        message = str(error)
        assert message == "Test error message"


async def test_error_message_caching(hass: HomeAssistant) -> None:
    """Test that error messages are cached."""
    
    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations"
    ) as mock_get_translations:
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Test error message"
        }
        
        error = HomeAssistantError(
            translation_domain="test_domain",
            translation_key="test_key",
        )
        
        # First access - should call translation function
        message1 = str(error)
        assert message1 == "Test error message"
        
        # Second access - should use cached message
        message2 = str(error)
        assert message2 == "Test error message"
        
        # Translation function should only be called once due to caching
        assert mock_get_translations.call_count == 1
