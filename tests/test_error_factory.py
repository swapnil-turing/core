"""Test the ErrorFactory class."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from homeassistant.core import Context
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryError,
    ConfigEntryNotReady,
    ConfigValidationError,
    DependencyError,
    ErrorFactory,
    HomeAssistantError,
    IntegrationError,
    InvalidEntityFormatError,
    InvalidStateError,
    MaxLengthExceeded,
    NoEntitySpecifiedError,
    PlatformNotReady,
    ServiceNotFound,
    ServiceNotSupported,
    ServiceValidationError,
    TemplateError,
    Unauthorized,
    UnknownUser,
)


class TestErrorFactory:
    """Test ErrorFactory methods."""

    def test_service_not_found(self) -> None:
        """Test service_not_found method."""
        exc = ErrorFactory.service_not_found("light", "turn_on")
        assert isinstance(exc, ServiceNotFound)
        assert exc.domain == "light"
        assert exc.service == "turn_on"
        assert exc.translation_domain == "homeassistant"
        assert exc.translation_key == "service_not_found"
        assert exc.translation_placeholders == {"domain": "light", "service": "turn_on"}

    def test_service_not_supported(self) -> None:
        """Test service_not_supported method."""
        exc = ErrorFactory.service_not_supported("climate", "set_temperature", "climate.living_room")
        assert isinstance(exc, ServiceNotSupported)
        assert exc.domain == "climate"
        assert exc.service == "set_temperature"
        assert exc.translation_domain == "homeassistant"
        assert exc.translation_key == "service_not_supported"
        assert exc.translation_placeholders == {
            "domain": "climate",
            "service": "set_temperature",
            "entity_id": "climate.living_room",
        }

    def test_unauthorized_with_context(self) -> None:
        """Test unauthorized method with context."""
        context = Context(user_id="test_user")
        exc = ErrorFactory.unauthorized(
            context=context,
            entity_id="light.living_room",
            permission="light.turn_on",
        )
        assert isinstance(exc, Unauthorized)
        assert exc.context == context
        assert exc.user_id == "test_user"
        assert exc.entity_id == "light.living_room"
        assert exc.permission == "light.turn_on"

    def test_unauthorized_minimal(self) -> None:
        """Test unauthorized method with minimal parameters."""
        exc = ErrorFactory.unauthorized()
        assert isinstance(exc, Unauthorized)
        assert exc.context is None
        assert exc.user_id is None
        assert exc.entity_id is None
        assert exc.permission is None

    def test_unknown_user(self) -> None:
        """Test unknown_user method."""
        exc = ErrorFactory.unknown_user()
        assert isinstance(exc, UnknownUser)
        assert isinstance(exc, Unauthorized)

    def test_config_entry_error_with_message(self) -> None:
        """Test config_entry_error method with message."""
        exc = ErrorFactory.config_entry_error("Test error message")
        assert isinstance(exc, ConfigEntryError)
        assert str(exc) == "Test error message"

    def test_config_entry_error_with_translation(self) -> None:
        """Test config_entry_error method with translation."""
        exc = ErrorFactory.config_entry_error(
            message="Test error",
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"key": "value"},
        )
        assert isinstance(exc, ConfigEntryError)
        assert exc.translation_domain == "test_domain"
        assert exc.translation_key == "test_key"
        assert exc.translation_placeholders == {"key": "value"}

    def test_config_entry_not_ready(self) -> None:
        """Test config_entry_not_ready method."""
        exc = ErrorFactory.config_entry_not_ready("Device not ready")
        assert isinstance(exc, ConfigEntryNotReady)
        assert str(exc) == "Device not ready"

    def test_config_entry_auth_failed(self) -> None:
        """Test config_entry_auth_failed method."""
        exc = ErrorFactory.config_entry_auth_failed("Authentication failed")
        assert isinstance(exc, ConfigEntryAuthFailed)
        assert str(exc) == "Authentication failed"

    def test_platform_not_ready(self) -> None:
        """Test platform_not_ready method."""
        exc = ErrorFactory.platform_not_ready("Platform initialization failed")
        assert isinstance(exc, PlatformNotReady)
        assert str(exc) == "Platform initialization failed"

    def test_template_error_with_string(self) -> None:
        """Test template_error method with string."""
        exc = ErrorFactory.template_error("Template syntax error")
        assert isinstance(exc, TemplateError)
        assert str(exc) == "Template syntax error"

    def test_template_error_with_exception(self) -> None:
        """Test template_error method with exception."""
        original_exc = ValueError("Invalid value")
        exc = ErrorFactory.template_error(original_exc)
        assert isinstance(exc, TemplateError)
        assert str(exc) == "ValueError: Invalid value"

    def test_invalid_entity_format(self) -> None:
        """Test invalid_entity_format method."""
        exc = ErrorFactory.invalid_entity_format("invalid.entity.id")
        assert isinstance(exc, InvalidEntityFormatError)
        assert str(exc) == "Invalid entity format: invalid.entity.id"

    def test_no_entity_specified(self) -> None:
        """Test no_entity_specified method."""
        exc = ErrorFactory.no_entity_specified()
        assert isinstance(exc, NoEntitySpecifiedError)
        assert str(exc) == "No entity specified"

    def test_invalid_state(self) -> None:
        """Test invalid_state method."""
        exc = ErrorFactory.invalid_state("invalid_state")
        assert isinstance(exc, InvalidStateError)
        assert str(exc) == "Invalid state: invalid_state"

    def test_max_length_exceeded(self) -> None:
        """Test max_length_exceeded method."""
        exc = ErrorFactory.max_length_exceeded("very_long_value", "name", 50)
        assert isinstance(exc, MaxLengthExceeded)
        assert exc.value == "very_long_value"
        assert exc.property_name == "name"
        assert exc.max_length == 50
        assert exc.translation_domain == "homeassistant"
        assert exc.translation_key == "max_length_exceeded"

    def test_dependency_error(self) -> None:
        """Test dependency_error method."""
        failed_deps = ["integration1", "integration2"]
        exc = ErrorFactory.dependency_error(failed_deps)
        assert isinstance(exc, DependencyError)
        assert exc.failed_dependencies == failed_deps
        assert str(exc) == "Could not setup dependencies: integration1, integration2"

    def test_service_validation_error(self) -> None:
        """Test service_validation_error method."""
        exc = ErrorFactory.service_validation_error("Invalid service data")
        assert isinstance(exc, ServiceValidationError)
        assert str(exc) == "Invalid service data"

    def test_config_validation_error(self) -> None:
        """Test config_validation_error method."""
        exceptions = [ValueError("Error 1"), TypeError("Error 2")]
        exc = ErrorFactory.config_validation_error(
            "config_validation_failed",
            exceptions,
            translation_domain="test_domain",
        )
        assert isinstance(exc, ConfigValidationError)
        assert exc.translation_domain == "test_domain"
        assert exc.translation_key == "config_validation_failed"
        assert exc.exceptions == exceptions

    def test_integration_error(self) -> None:
        """Test integration_error method."""
        exc = ErrorFactory.integration_error("Integration failed")
        assert isinstance(exc, IntegrationError)
        assert str(exc) == "Integration failed"

    def test_home_assistant_error(self) -> None:
        """Test home_assistant_error method."""
        exc = ErrorFactory.home_assistant_error("General error")
        assert isinstance(exc, HomeAssistantError)
        assert str(exc) == "General error"

    @patch("homeassistant.helpers.translation.async_get_cached_translations")
    async def test_error_factory_with_translations(
        self, mock_get_translations: Any
    ) -> None:
        """Test that ErrorFactory exceptions work with translations."""
        mock_get_translations.return_value = {
            "component.test_domain.exceptions.test_key.message": "Translated message: {param}"
        }

        exc = ErrorFactory.config_entry_error(
            translation_domain="test_domain",
            translation_key="test_key",
            translation_placeholders={"param": "test_value"},
        )
        
        # Test that the exception can generate its message
        message = str(exc)
        assert "Translated message: test_value" == message

    def test_error_factory_consistency_with_direct_construction(self) -> None:
        """Test that ErrorFactory creates exceptions consistent with direct construction."""
        # ServiceNotFound
        factory_exc = ErrorFactory.service_not_found("light", "turn_on")
        direct_exc = ServiceNotFound("light", "turn_on")
        assert type(factory_exc) == type(direct_exc)
        assert factory_exc.domain == direct_exc.domain
        assert factory_exc.service == direct_exc.service
        assert str(factory_exc) == str(direct_exc)

        # ServiceNotSupported
        factory_exc = ErrorFactory.service_not_supported("climate", "set_temp", "climate.living")
        direct_exc = ServiceNotSupported("climate", "set_temp", "climate.living")
        assert type(factory_exc) == type(direct_exc)
        assert factory_exc.domain == direct_exc.domain
        assert factory_exc.service == direct_exc.service
        assert str(factory_exc) == str(direct_exc)

        # Unauthorized
        factory_exc = ErrorFactory.unauthorized(user_id="test_user", entity_id="light.test")
        direct_exc = Unauthorized(user_id="test_user", entity_id="light.test")
        assert type(factory_exc) == type(direct_exc)
        assert factory_exc.user_id == direct_exc.user_id
        assert factory_exc.entity_id == direct_exc.entity_id

        # TemplateError with string
        factory_exc = ErrorFactory.template_error("Template error")
        direct_exc = TemplateError("Template error")
        assert type(factory_exc) == type(direct_exc)
        assert str(factory_exc) == str(direct_exc)

        # DependencyError
        deps = ["dep1", "dep2"]
        factory_exc = ErrorFactory.dependency_error(deps)
        direct_exc = DependencyError(deps)
        assert type(factory_exc) == type(direct_exc)
        assert factory_exc.failed_dependencies == direct_exc.failed_dependencies
        assert str(factory_exc) == str(direct_exc)

    def test_error_factory_chaining_with_integration_errors(self) -> None:
        """Test ErrorFactory with integration error patterns."""
        # Test that integration errors can be chained properly
        try:
            raise ValueError("Original error")
        except ValueError as original:
            exc = ErrorFactory.integration_error(
                "Setup failed",
                translation_domain="test_integration",
                translation_key="setup_failed",
            )
            exc.__cause__ = original

            assert isinstance(exc, IntegrationError)
            assert exc.__cause__ == original
            assert exc.translation_domain == "test_integration"
            assert exc.translation_key == "setup_failed"

    def test_error_factory_with_inheritance(self) -> None:
        """Test that ErrorFactory respects inheritance hierarchies."""
        # UnknownUser should inherit from Unauthorized
        exc = ErrorFactory.unknown_user()
        assert isinstance(exc, UnknownUser)
        assert isinstance(exc, Unauthorized)
        assert isinstance(exc, HomeAssistantError)

        # ConfigEntryAuthFailed should inherit from IntegrationError
        exc = ErrorFactory.config_entry_auth_failed()
        assert isinstance(exc, ConfigEntryAuthFailed)
        assert isinstance(exc, IntegrationError)
        assert isinstance(exc, HomeAssistantError)

        # ServiceNotFound should inherit from ServiceValidationError
        exc = ErrorFactory.service_not_found("domain", "service")
        assert isinstance(exc, ServiceNotFound)
        assert isinstance(exc, ServiceValidationError)
        assert isinstance(exc, HomeAssistantError)
