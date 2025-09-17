#!/usr/bin/env python3
"""Simple test to verify enhanced localization functionality."""

import sys
import os

# Add the current directory to Python path to import homeassistant modules
sys.path.insert(0, '/home/swapnil/turing/K/core_k')

def test_import():
    """Test that we can import the enhanced classes."""
    try:
        from homeassistant.exceptions import HomeAssistantError, ServiceNotFound, ServiceNotSupported, MaxLengthExceeded
        from homeassistant.core import Context
        print("✓ Successfully imported all enhanced exception classes")
        return True
    except Exception as e:
        print(f"✗ Import failed: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality without full Home Assistant setup."""
    
    try:
        from homeassistant.exceptions import HomeAssistantError
        from homeassistant.core import Context
        
        print("\nTesting basic instantiation...")
        
        # Test basic error (should work as before)
        error = HomeAssistantError("Test message")
        print(f"✓ Basic error created: {error}")
        
        # Test with translation parameters (no user context)
        error = HomeAssistantError(
            translation_domain="test",
            translation_key="test_key",
            translation_placeholders={"param": "value"}
        )
        print(f"✓ Translation error created: {error}")
        
        # Test with user context (Context object)
        context = Context(user_id="test_user")
        error = HomeAssistantError(
            translation_domain="test",
            translation_key="test_key",
            user_context=context
        )
        print(f"✓ Error with Context created: {error}")
        print(f"  User ID: {error.user_id}")
        
        # Test with user context (user_id string)
        error = HomeAssistantError(
            translation_domain="test",
            translation_key="test_key",
            user_context="another_user"
        )
        print(f"✓ Error with user_id string created: {error}")
        print(f"  User ID: {error.user_id}")
        
        return True
        
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_service_errors():
    """Test service-specific errors with user context."""
    
    try:
        from homeassistant.exceptions import ServiceNotFound, ServiceNotSupported
        from homeassistant.core import Context
        
        print("\nTesting service errors...")
        
        context = Context(user_id="service_user")
        
        # Test ServiceNotFound with user context
        error = ServiceNotFound(
            domain="light",
            service="turn_on_special",
            user_context=context
        )
        print(f"✓ ServiceNotFound with user context: {error}")
        print(f"  User ID: {error.user_id}")
        
        # Test ServiceNotSupported with user context
        error = ServiceNotSupported(
            domain="climate",
            service="set_temperature",
            entity_id="climate.living_room",
            user_context=context
        )
        print(f"✓ ServiceNotSupported with user context: {error}")
        print(f"  User ID: {error.user_id}")
        
        return True
        
    except Exception as e:
        print(f"✗ Service errors test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_max_length_error():
    """Test MaxLengthExceeded error with user context."""
    
    try:
        from homeassistant.exceptions import MaxLengthExceeded
        from homeassistant.core import Context
        
        print("\nTesting MaxLengthExceeded error...")
        
        context = Context(user_id="length_user")
        
        error = MaxLengthExceeded(
            value="very_long_string_that_exceeds_the_maximum_allowed_length",
            property_name="entity_id",
            max_length=50,
            user_context=context
        )
        print(f"✓ MaxLengthExceeded with user context: {error}")
        print(f"  User ID: {error.user_id}")
        
        return True
        
    except Exception as e:
        print(f"✗ MaxLengthExceeded test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_backward_compatibility():
    """Test that existing code still works (backward compatibility)."""
    
    try:
        from homeassistant.exceptions import HomeAssistantError, ServiceNotFound, ServiceNotSupported, MaxLengthExceeded
        
        print("\nTesting backward compatibility...")
        
        # Old way - should still work
        error = HomeAssistantError("Simple message")
        print(f"✓ Basic HomeAssistantError: {error}")
        
        error = HomeAssistantError(
            translation_domain="test",
            translation_key="test_key"
        )
        print(f"✓ Translation HomeAssistantError: {error}")
        
        error = ServiceNotFound("light", "turn_on")
        print(f"✓ ServiceNotFound: {error}")
        
        error = ServiceNotSupported("climate", "set_temperature", "climate.living_room")
        print(f"✓ ServiceNotSupported: {error}")
        
        error = MaxLengthExceeded("long_string", "entity_id", 50)
        print(f"✓ MaxLengthExceeded: {error}")
        
        return True
        
    except Exception as e:
        print(f"✗ Backward compatibility test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("=== Testing Enhanced Localized Exceptions ===")
    
    tests = [
        test_import,
        test_basic_functionality,
        test_service_errors,
        test_max_length_error,
        test_backward_compatibility,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n=== Test Results ===")
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
