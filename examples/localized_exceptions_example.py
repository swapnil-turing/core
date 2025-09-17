"""
Example demonstrating localized HomeAssistantError usage.

This example shows how to use the enhanced HomeAssistantError class
with user-specific language preferences.
"""

from __future__ import annotations

from homeassistant.core import Context
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceNotFound,
    ServiceNotSupported,
    Unauthorized,
)


def example_basic_usage():
    """Basic usage of localized exceptions."""
    
    # Example 1: Basic error with translation
    error = HomeAssistantError(
        translation_domain="my_integration",
        translation_key="device_offline",
        translation_placeholders={"device_name": "Living Room Light"},
    )
    print(f"Basic error: {error}")
    
    # Example 2: Service not found with user context
    context = Context(user_id="user123")
    service_error = ServiceNotFound(
        domain="light",
        service="turn_on_special",
        user_context=context,
    )
    print(f"Service error with context: {service_error}")


def example_user_specific_language():
    """Example showing user-specific language support."""
    
    # Create errors for different users with different language preferences
    english_context = Context(user_id="user_english")
    spanish_context = Context(user_id="user_spanish")
    
    # Same error, but will be displayed in different languages based on user preference
    error_english = ServiceNotSupported(
        domain="climate",
        service="set_temperature",
        entity_id="climate.living_room",
        user_context=english_context,
    )
    
    error_spanish = ServiceNotSupported(
        domain="climate", 
        service="set_temperature",
        entity_id="climate.living_room", 
        user_context=spanish_context,
    )
    
    print(f"English user sees: {error_english}")
    print(f"Spanish user sees: {error_spanish}")


def example_custom_integration_error():
    """Example of creating custom errors for integrations."""
    
    class DeviceCommunicationError(HomeAssistantError):
        """Error when device communication fails."""
        
        def __init__(
            self,
            device_name: str,
            error_code: str,
            user_context: Context | str | None = None,
        ) -> None:
            """Initialize device communication error."""
            super().__init__(
                translation_domain="my_device_integration",
                translation_key="communication_failed",
                translation_placeholders={
                    "device_name": device_name,
                    "error_code": error_code,
                },
                user_context=user_context,
            )
            self.device_name = device_name
            self.error_code = error_code
            self.generate_message = True
    
    # Usage
    context = Context(user_id="user123")
    comm_error = DeviceCommunicationError(
        device_name="Smart Thermostat",
        error_code="CONN_TIMEOUT",
        user_context=context,
    )
    print(f"Device communication error: {comm_error}")


def example_unauthorized_with_context():
    """Example of unauthorized error with user context."""
    
    context = Context(user_id="limited_user")
    unauthorized_error = Unauthorized(
        context=context,
        entity_id="switch.admin_switch",
        perm_category="switch",
        permission="write",
    )
    print(f"Unauthorized error: {unauthorized_error}")


# Example translation files that would be needed:
# 
# For English (en.json):
# {
#   "component": {
#     "my_integration": {
#       "exceptions": {
#         "device_offline": {
#           "message": "Device {device_name} is offline"
#         }
#       }
#     },
#     "my_device_integration": {
#       "exceptions": {
#         "communication_failed": {
#           "message": "Failed to communicate with {device_name} (Error: {error_code})"
#         }
#       }
#     }
#   }
# }
#
# For Spanish (es.json):
# {
#   "component": {
#     "my_integration": {
#       "exceptions": {
#         "device_offline": {
#           "message": "Dispositivo {device_name} está desconectado"
#         }
#       }
#     },
#     "my_device_integration": {
#       "exceptions": {
#         "communication_failed": {
#           "message": "Error al comunicarse con {device_name} (Error: {error_code})"
#         }
#       }
#     }
#   }
# }


if __name__ == "__main__":
    print("=== Home Assistant Localized Exceptions Examples ===\n")
    
    print("1. Basic Usage:")
    example_basic_usage()
    print()
    
    print("2. User-Specific Language:")
    example_user_specific_language()
    print()
    
    print("3. Custom Integration Error:")
    example_custom_integration_error()
    print()
    
    print("4. Unauthorized with Context:")
    example_unauthorized_with_context()
    print()
    
    print("=== Examples Complete ===")
