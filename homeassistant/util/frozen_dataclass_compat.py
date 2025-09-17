"""Utility to  create classes from which frozen or mutable dataclasses can be derived.

This module enabled a non-breaking transition from mutable to frozen dataclasses
derived from EntityDescription and sub classes thereof.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any, cast, dataclass_transform

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


def _class_fields(cls: type, kw_only: bool) -> list[tuple[str, Any, Any]]:
    """Return a list of dataclass fields.

    Extracted from dataclasses._process_class.
    """
    cls_annotations = cls.__dict__.get("__annotations__", {})

    cls_fields: list[dataclasses.Field[Any]] = []

    # Get the current kw_only setting by checking for KW_ONLY marker
    current_kw_only = kw_only

    for name, _type in cls_annotations.items():
        # Check if this is a KW_ONLY marker - we need to check both the annotation
        # and whether it's actually defined as KW_ONLY in the class
        if (_type is dataclasses.KW_ONLY or
            (hasattr(cls, name) and getattr(cls, name) is dataclasses.KW_ONLY)):
            current_kw_only = True
            continue

        # Get the default value from the class if it exists
        default_value = getattr(cls, name, dataclasses.MISSING)

        # Create the field using dataclasses.field() which is the public API
        if default_value is dataclasses.MISSING:
            # No default value, create field without default
            field = dataclasses.field()
        else:
            # Has default value, create field with default
            field = dataclasses.field(default=default_value)

        # Set field attributes that dataclasses.make_dataclass expects
        field.name = name
        field.type = _type

        # These are internal attributes that we need to set for compatibility
        # We'll use a more defensive approach by trying to access them first
        try:
            # Try to set the internal field type attribute if it exists
            if hasattr(field, '_field_type'):
                field._field_type = getattr(dataclasses, '_FIELD', None)  # type: ignore[attr-defined]
            # Try to set the kw_only attribute if it exists
            if hasattr(field, '_kw_only'):
                field._kw_only = current_kw_only  # type: ignore[attr-defined]
        except AttributeError:
            # If these attributes don't exist, that's okay - we'll let dataclasses
            # handle the field creation internally
            pass

        cls_fields.append(field)

    return [(field.name, field.type, field) for field in cls_fields]


@dataclass_transform(
    field_specifiers=(dataclasses.field, dataclasses.Field),
    frozen_default=True,  # Set to allow setting frozen in child classes
    kw_only_default=True,  # Set to allow setting kw_only in child classes
)
class FrozenOrThawed(type):
    """Metaclass which which makes classes which behave like a dataclass.

    This allows child classes to be either mutable or frozen dataclasses.
    """

    def _make_dataclass(cls, name: str, bases: tuple[type, ...], kw_only: bool) -> None:
        class_fields = _class_fields(cls, kw_only)
        dataclass_bases = [getattr(base, "_dataclass", base) for base in bases]
        cls._dataclass = dataclasses.make_dataclass(
            name, class_fields, bases=tuple(dataclass_bases), frozen=True
        )

    def __new__(
        mcs,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[Any, Any],
        frozen_or_thawed: bool = False,
        **_kwargs: Any,  # Accept additional kwargs but don't use them
    ) -> Any:
        """Pop frozen_or_thawed and store it in the namespace."""
        namespace["_FrozenOrThawed__frozen_or_thawed"] = frozen_or_thawed
        return super().__new__(mcs, name, bases, namespace)

    def __init__(
        cls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[Any, Any],
        **_kwargs: Any,  # Accept additional kwargs but don't use them
    ) -> None:
        """Optionally create a dataclass and store it in cls._dataclass.

        A dataclass will be created if frozen_or_thawed is set, if not we assume the
        class will be a real dataclass, i.e. it's decorated with @dataclass.
        """
        if not namespace["_FrozenOrThawed__frozen_or_thawed"]:
            # This class is a real dataclass, optionally inject the parent's annotations
            if all(dataclasses.is_dataclass(base) for base in bases):
                # All direct parents are dataclasses, rely on dataclass inheritance
                return
            # Parent is not a dataclass, inject all parents' annotations
            annotations: dict = {}
            for parent in cls.__mro__[::-1]:
                if parent is object:
                    continue
                annotations |= parent.__annotations__
            cls.__annotations__ = annotations
            return

        # First try without setting the kw_only flag, and if that fails, try setting it
        try:
            cls._make_dataclass(name, bases, False)
        except TypeError:
            cls._make_dataclass(name, bases, True)

        def __new__(*args: Any, **kwargs: Any) -> object:
            """Create a new instance.

            The function has no named arguments to avoid name collisions with dataclass
            field names.
            """
            cls, *_args = args
            if dataclasses.is_dataclass(cls):
                if TYPE_CHECKING:
                    cls = cast(type[DataclassInstance], cls)
                return object.__new__(cls)
            return cls._dataclass(*_args, **kwargs)

        cls.__init__ = cls._dataclass.__init__  # type: ignore[misc]
        cls.__new__ = __new__  # type: ignore[method-assign]
