"""Utility to  create classes from which frozen or mutable dataclasses can be derived.

This module enabled a non-breaking transition from mutable to frozen dataclasses
derived from EntityDescription and sub classes thereof.
"""

from __future__ import annotations

import dataclasses
import sys
from typing import TYPE_CHECKING, Any, cast, dataclass_transform

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


def _class_fields(cls: type, kw_only: bool) -> list[tuple[str, Any, Any]]:
    """Return a list of dataclass fields without using private dataclasses APIs.

    This processes the class-level annotations and attributes to build field
    specifiers compatible with dataclasses.make_dataclass. It supports the
    KW_ONLY sentinel (even under from __future__ import annotations).
    """
    cls_annotations = cls.__dict__.get("__annotations__", {})

    def _is_kw_only_marker(annotation: Any) -> bool:
        # Direct object identity (when annotations are evaluated)
        if annotation is dataclasses.KW_ONLY:
            return True
        # Common string forms under "from __future__ import annotations"
        if isinstance(annotation, str):
            ann = annotation.strip()
            if ann == "KW_ONLY" or ann.endswith(".KW_ONLY"):
                return True
        return False

    def _copy_field_with_kw_only(f: dataclasses.Field[Any], kw: bool) -> dataclasses.Field[Any]:
        # Preserve as much of the public Field configuration as possible.
        params: dict[str, Any] = {
            "init": f.init,
            "repr": f.repr,
            "hash": f.hash,
            "compare": f.compare,
            "metadata": f.metadata,
            "kw_only": kw,
        }
        if f.default is not dataclasses.MISSING:
            params["default"] = f.default
        if getattr(f, "default_factory", dataclasses.MISSING) is not dataclasses.MISSING:
            params["default_factory"] = f.default_factory  # type: ignore[attr-defined]
        return dataclasses.field(**params)

    fields_out: list[tuple[str, Any, Any]] = []
    kw_only_current = kw_only

    for name, annotation in cls_annotations.items():
        # Handle KW_ONLY marker which switches following fields to kw-only
        if _is_kw_only_marker(annotation):
            kw_only_current = True
            continue

        # Determine default/default_factory or Field spec from the class dict
        default_attr = cls.__dict__.get(name, dataclasses.MISSING)

        if isinstance(default_attr, dataclasses.Field):
            field_spec: Any = (
                _copy_field_with_kw_only(default_attr, True)
                if kw_only_current and not getattr(default_attr, "kw_only", False)
                else default_attr
            )
        else:
            if default_attr is dataclasses.MISSING:
                field_spec = dataclasses.field(kw_only=kw_only_current)
            else:
                field_spec = dataclasses.field(default=default_attr, kw_only=kw_only_current)

        fields_out.append((name, annotation, field_spec))

    return fields_out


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
        **kwargs: Any,
    ) -> Any:
        """Pop frozen_or_thawed and store it in the namespace."""
        namespace["_FrozenOrThawed__frozen_or_thawed"] = frozen_or_thawed
        return super().__new__(mcs, name, bases, namespace)

    def __init__(
        cls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[Any, Any],
        **kwargs: Any,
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
