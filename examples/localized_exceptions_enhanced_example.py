"""
Example demonstrating enhanced localized Home Assistant exceptions with user context support.

This example shows how to use the extended HomeAssistantError class to provide
user-specific localized error messages beyond English.
"""

from homeassistant.core import Context
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceNotFound,
    ServiceNotSupported,
    MaxLengthExceeded,
)


def example_basic_localized_error_with_user():
    """Basic usage of localized exceptions with user context."""
    
    # Example 1: Error with user context (Context object)
    user_context = Context(user_id="user123")
    error = HomeAssistantError(
        translation_domain="my_integration",
        translation_key="device_offline",
        translation_placeholders={"device_name": "Living Room Light"},
        user_context=user_context,
    )
    print(f"Error for user123: {error}")
    
    # Example 2: Error with user context (user_id string)
    error = HomeAssistantError(
        translation_domain="my_integration",
        translation_key="device_offline",
        translation_placeholders={"device_name": "Bedroom Fan"},
        user_context="user456",  # Can also pass user_id directly
    )
    print(f"Error for user456: {error}")


def example_service_errors_with_user_context():
    """Example of service errors with user context."""
    
    # Service not found with user context
    context = Context(user_id="admin_user")
    service_error = ServiceNotFound(
        domain="light",
        service="turn_on_special",
        user_context=context,
    )
    print(f"Service error for admin_user: {service_error}")
    
    # Service not supported with user context
    support_error = ServiceNotSupported(
        domain="climate",
        service="set_temperature",
        entity_id="climate.living_room",
        user_context=context,
    )
    print(f"Support error for admin_user: {support_error}")


def example_validation_errors_with_user_context():
    """Example of validation errors with user context."""
    
    context = Context(user_id="regular_user")
    
    # Max length exceeded error
    length_error = MaxLengthExceeded(
        value="very_long_entity_id_that_exceeds_the_maximum_allowed_length",
        property_name="entity_id",
        max_length=50,
        user_context=context,
    )
    print(f"Length error for regular_user: {length_error}")


def example_multi_language_scenario():
    """Example showing how different users see different languages."""
    
    # Simulate different users with different language preferences
    english_context = Context(user_id="user_english")
    spanish_context = Context(user_id="user_spanish")
    french_context = Context(user_id="user_french")
    
    # Same error, but will be displayed in different languages based on user preference
    # (assuming translations are available)
    
    error_english = ServiceNotFound(
        domain="media_player",
        service="play_media",
        user_context=english_context,
    )
    
    error_spanish = ServiceNotFound(
        domain="media_player", 
        service="play_media",
        user_context=spanish_context,
    )
    
    error_french = ServiceNotFound(
        domain="media_player",
        service="play_media", 
        user_context=french_context,
    )
    
    print(f"English user sees: {error_english}")
    print(f"Spanish user sees: {error_spanish}")
    print(f"French user sees: {error_french}")


def example_custom_integration_error():
    """Example of creating custom integration errors with localization."""
    
    class DeviceCommunicationError(HomeAssistantError):
        """Custom error for device communication issues."""
        
        def __init__(
            self,
            device_name: str,
            error_code: str,
            user_context: Context | str | None = None,
        ) -> None:
            """Initialize device communication error."""
            super().__init__(
                translation_domain="my_custom_integration",
                translation_key="device_communication_failed",
                translation_placeholders={
                    "device_name": device_name,
                    "error_code": error_code,
                },
                user_context=user_context,
            )
            self.device_name = device_name
            self.error_code = error_code
            self.generate_message = True
    
    # Usage with different users
    admin_context = Context(user_id="admin")
    user_context = Context(user_id="regular_user")
    
    admin_error = DeviceCommunicationError(
        device_name="Smart Thermostat",
        error_code="CONN_TIMEOUT",
        user_context=admin_context,
    )
    
    user_error = DeviceCommunicationError(
        device_name="Smart Thermostat",
        error_code="CONN_TIMEOUT", 
        user_context=user_context,
    )
    
    print(f"Admin sees: {admin_error}")
    print(f"User sees: {user_error}")


def example_unauthorized_with_user_context():
    """Example of unauthorized error with user context."""
    
    # Note: Unauthorized class already supports user context through its constructor
    context = Context(user_id="limited_user")
    
    # This would work with the existing Unauthorized class
    # since it already has user_context support
    print(f"User context would be: {context.user_id}")


if __name__ == "__main__":
    print("=== Enhanced Localized Exceptions Examples ===\n")
    
    print("1. Basic Usage with User Context:")
    example_basic_localized_error_with_user()
    print()
    
    print("2. Service Errors with User Context:")
    example_service_errors_with_user_context()
    print()
    
    print("3. Validation Errors with User Context:")
    example_validation_errors_with_user_context()
    print()
    
    print("4. Multi-Language Scenario:")
    example_multi_language_scenario()
    print()
    
    print("5. Custom Integration Error:")
    example_custom_integration_error()
    print()
    
    print("6. Unauthorized with Context:")
    example_unauthorized_with_user_context()
    print()
    
    print("=== Examples Complete ===")
    print("\nNote: To see actual localized messages, you would need to:")
    print("1. Set up translation files for each language")
    print("2. Configure user language preferences in Home Assistant")
    print("3. Have the translation system loaded with appropriate translations")
