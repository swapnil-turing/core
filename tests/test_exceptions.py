"""Test to verify that Home Assistant exceptions work."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConditionErrorContainer,
    ConditionErrorIndex,
    ConditionErrorMessage,
    HomeAssistantError,
    ServiceNotSupported,
    TemplateError,
)


def test_conditionerror_format() -> None:
    """Test ConditionError stringifiers."""
    error1 = ConditionErrorMessage("test", "A test error")
    assert str(error1) == "In 'test' condition: A test error"

    error2 = ConditionErrorMessage("test", "Another error")
    assert str(error2) == "In 'test' condition: Another error"

    error_pos1 = ConditionErrorIndex("box", index=0, total=2, error=error1)
    assert (
        str(error_pos1)
        == """In 'box' (item 1 of 2):
  In 'test' condition: A test error"""
    )

    error_pos2 = ConditionErrorIndex("box", index=1, total=2, error=error2)
    assert (
        str(error_pos2)
        == """In 'box' (item 2 of 2):
  In 'test' condition: Another error"""
    )

    error_container1 = ConditionErrorContainer("box", errors=[error_pos1, error_pos2])
    assert (
        str(error_container1)
        == """In 'box' (item 1 of 2):
  In 'test' condition: A test error
In 'box' (item 2 of 2):
  In 'test' condition: Another error"""
    )

    error_pos3 = ConditionErrorIndex("box", index=0, total=1, error=error1)
    assert (
        str(error_pos3)
        == """In 'box':
  In 'test' condition: A test error"""
    )


@pytest.mark.parametrize(
    ("arg", "expected"),
    [
        ("message", "message"),
        (Exception("message"), "Exception: message"),
    ],
)
def test_template_message(arg: str | Exception, expected: str) -> None:
    """Ensure we can create TemplateError."""
    template_error = TemplateError(arg)
    assert str(template_error) == expected


@pytest.mark.parametrize(
    ("exception_args", "exception_kwargs", "args_base_class", "message"),
    [
        ((), {}, (), ""),
        (("bla",), {}, ("bla",), "bla"),
        ((None,), {}, (None,), "None"),
        ((type_error_bla := TypeError("bla"),), {}, (type_error_bla,), "bla"),
        (
            (),
            {"translation_domain": "test", "translation_key": "test"},
            ("test",),
            "test",
        ),
        (
            (),
            {"translation_domain": "test", "translation_key": "bla"},
            ("bla",),
            "{bla} from cache",
        ),
        (
            (),
            {
                "translation_domain": "test",
                "translation_key": "bla",
                "translation_placeholders": {"bla": "Bla"},
            },
            ("bla",),
            "Bla from cache",
        ),
    ],
)
async def test_home_assistant_error(
    hass: HomeAssistant,
    exception_args: tuple[Any, ...],
    exception_kwargs: dict[str, Any],
    args_base_class: tuple[Any],
    message: str,
) -> None:
    """Test edge cases with HomeAssistantError."""

    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations",
        return_value={"component.test.exceptions.bla.message": "{bla} from cache"},
    ):
        with pytest.raises(HomeAssistantError) as exc:
            raise HomeAssistantError(*exception_args, **exception_kwargs)
        assert exc.value.args == args_base_class
        assert str(exc.value) == message
        # Get string of exception again from the cache
        assert str(exc.value) == message


async def test_home_assistant_error_subclass(hass: HomeAssistant) -> None:
    """Test __str__ method on an HomeAssistantError subclass."""

    class _SubExceptionDefault(HomeAssistantError):
        """Sub class, default with generated message."""

    class _SubExceptionConstructor(HomeAssistantError):
        """Sub class with constructor, no generated message."""

        def __init__(
            self,
            custom_arg: str,
            translation_domain: str | None = None,
            translation_key: str | None = None,
            translation_placeholders: dict[str, str] | None = None,
        ) -> None:
            super().__init__(
                translation_domain=translation_domain,
                translation_key=translation_key,
                translation_placeholders=translation_placeholders,
            )
            self.custom_arg = custom_arg

    class _SubExceptionConstructorGenerate(HomeAssistantError):
        """Sub class with constructor, with generated message."""

        generate_message: bool = True

        def __init__(
            self,
            custom_arg: str,
            translation_domain: str | None = None,
            translation_key: str | None = None,
            translation_placeholders: dict[str, str] | None = None,
        ) -> None:
            super().__init__(
                translation_domain=translation_domain,
                translation_key=translation_key,
                translation_placeholders=translation_placeholders,
            )
            self.custom_arg = custom_arg

    class _SubExceptionGenerate(HomeAssistantError):
        """Sub class, no generated message."""

        generate_message: bool = True

    class _SubClassWithExceptionGroup(HomeAssistantError, BaseExceptionGroup):
        """Sub class with exception group, no generated message."""

    class _SubClassWithExceptionGroupGenerate(HomeAssistantError, BaseExceptionGroup):
        """Sub class with exception group and generated message."""

        generate_message: bool = True

    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations",
        return_value={"component.test.exceptions.bla.message": "{bla} from cache"},
    ):
        # A subclass without a constructor generates a message by default
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubExceptionDefault(
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "Bla from cache"

        # A subclass with a constructor that does not parse `args` to the super class
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubExceptionConstructor(
                "custom arg",
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "Bla from cache"
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubExceptionConstructor(
                "custom arg",
            )
        assert str(exc.value) == ""

        # A subclass with a constructor that generates the message
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubExceptionConstructorGenerate(
                "custom arg",
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "Bla from cache"

        # A subclass without overridden constructors and passed args
        # defaults to the passed args
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubExceptionDefault(
                ValueError("wrong value"),
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "wrong value"

        # A subclass without overridden constructors and passed args
        # and generate_message = True,  generates a message
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubExceptionGenerate(
                ValueError("wrong value"),
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "Bla from cache"

        # A subclass with an ExceptionGroup subclass requires a message to be passed.
        # As we pass args, we will not generate the message.
        # The __str__ constructor defaults to that of the super class.
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubClassWithExceptionGroup(
                "group message",
                [ValueError("wrong value"), TypeError("wrong type")],
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "group message (2 sub-exceptions)"
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubClassWithExceptionGroup(
                "group message",
                [ValueError("wrong value"), TypeError("wrong type")],
            )
        assert str(exc.value) == "group message (2 sub-exceptions)"

        # A subclass with an ExceptionGroup subclass requires a message to be passed.
        # The `generate_message` flag is set.`
        # The __str__ constructor will return the generated message.
        with pytest.raises(HomeAssistantError) as exc:
            raise _SubClassWithExceptionGroupGenerate(
                "group message",
                [ValueError("wrong value"), TypeError("wrong type")],
                translation_domain="test",
                translation_key="bla",
                translation_placeholders={"bla": "Bla"},
            )
        assert str(exc.value) == "Bla from cache"


async def test_service_not_supported_translation_placeholders(hass: HomeAssistant) -> None:
    """Test ServiceNotSupported exception with proper translation placeholder substitution."""

    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations",
        return_value={
            "component.homeassistant.exceptions.service_not_supported.message":
            "Entity {entity_id} does not support action {domain}.{service}."
        },
    ):
        # Test basic placeholder substitution
        with pytest.raises(ServiceNotSupported) as exc:
            raise ServiceNotSupported("light", "turn_on", "light.living_room")

        expected_message = "Entity light.living_room does not support action light.turn_on."
        assert str(exc.value) == expected_message

        # Test that placeholders are correctly stored
        assert exc.value.domain == "light"
        assert exc.value.service == "turn_on"
        assert exc.value.translation_placeholders == {
            "domain": "light",
            "service": "turn_on",
            "entity_id": "light.living_room"
        }

        # Test with different values
        with pytest.raises(ServiceNotSupported) as exc2:
            raise ServiceNotSupported("climate", "set_temperature", "climate.thermostat")

        expected_message2 = "Entity climate.thermostat does not support action climate.set_temperature."
        assert str(exc2.value) == expected_message2
        assert exc2.value.translation_placeholders == {
            "domain": "climate",
            "service": "set_temperature",
            "entity_id": "climate.thermostat"
        }


async def test_service_not_supported_edge_cases(hass: HomeAssistant) -> None:
    """Test ServiceNotSupported exception with edge cases and special characters."""

    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations",
        return_value={
            "component.homeassistant.exceptions.service_not_supported.message":
            "Entity {entity_id} does not support action {domain}.{service}."
        },
    ):
        # Test with entity IDs containing special characters
        with pytest.raises(ServiceNotSupported) as exc:
            raise ServiceNotSupported("sensor", "turn_on", "sensor.living_room_temperature")

        expected_message = "Entity sensor.living_room_temperature does not support action sensor.turn_on."
        assert str(exc.value) == expected_message
        assert exc.value.translation_placeholders == {
            "domain": "sensor",
            "service": "turn_on",
            "entity_id": "sensor.living_room_temperature"
        }

        # Test with complex service names
        with pytest.raises(ServiceNotSupported) as exc:
            raise ServiceNotSupported("media_player", "play_media", "media_player.living_room")

        expected_message = "Entity media_player.living_room does not support action media_player.play_media."
        assert str(exc.value) == expected_message
        assert exc.value.translation_placeholders == {
            "domain": "media_player",
            "service": "play_media",
            "entity_id": "media_player.living_room"
        }

        # Test with numeric characters in entity ID
        with pytest.raises(ServiceNotSupported) as exc:
            raise ServiceNotSupported("light", "turn_on", "light.bulb_123_test")

        expected_message = "Entity light.bulb_123_test does not support action light.turn_on."
        assert str(exc.value) == expected_message
        assert exc.value.translation_placeholders == {
            "domain": "light",
            "service": "turn_on",
            "entity_id": "light.bulb_123_test"
        }


async def test_service_not_supported_caching_behavior(hass: HomeAssistant) -> None:
    """Test ServiceNotSupported exception message caching behavior."""

    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations",
        return_value={
            "component.homeassistant.exceptions.service_not_supported.message":
            "Entity {entity_id} does not support action {domain}.{service}."
        },
    ):
        # Create exception and get message (should cache it)
        exc = ServiceNotSupported("switch", "turn_off", "switch.kitchen")
        first_message = str(exc)
        expected_message = "Entity switch.kitchen does not support action switch.turn_off."
        assert first_message == expected_message

        # Get message again (should use cached version)
        second_message = str(exc)
        assert second_message == expected_message
        assert first_message == second_message

        # Verify placeholders are still accessible
        assert exc.translation_placeholders == {
            "domain": "switch",
            "service": "turn_off",
            "entity_id": "switch.kitchen"
        }


async def test_service_not_supported_inheritance_properties(hass: HomeAssistant) -> None:
    """Test ServiceNotSupported exception inheritance and property access."""

    with patch(
        "homeassistant.helpers.translation.async_get_cached_translations",
        return_value={
            "component.homeassistant.exceptions.service_not_supported.message":
            "Entity {entity_id} does not support action {domain}.{service}."
        },
    ):
        # Test that ServiceNotSupported is properly inherited from ServiceValidationError
        exc = ServiceNotSupported("cover", "open_cover", "cover.bedroom")
        assert isinstance(exc, ServiceValidationError)
        assert isinstance(exc, HomeAssistantError)

        # Test that generate_message is properly set
        assert exc.generate_message is True

        # Test that translation properties are correctly set
        assert exc.translation_domain == "homeassistant"
        assert exc.translation_key == "service_not_supported"

        # Test direct property access
        assert hasattr(exc, 'domain')
        assert hasattr(exc, 'service')
        assert exc.domain == "cover"
        assert exc.service == "open_cover"
