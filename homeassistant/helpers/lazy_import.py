"""Helper for lazy importing of heavy dependencies."""

from __future__ import annotations

import functools
import importlib
import logging
import sys
from typing import Any, Callable, TypeVar

_LOGGER = logging.getLogger(__name__)

T = TypeVar("T")


class LazyModule:
    """A wrapper for lazy module importing.
    
    This class allows deferring the import of heavy dependencies until they are
    actually needed, improving startup time for integrations with heavy requirements.
    """

    def __init__(self, module_name: str, import_func: Callable[[], Any] | None = None) -> None:
        """Initialize lazy module wrapper.
        
        Args:
            module_name: The name of the module to import
            import_func: Optional custom import function. If not provided, uses importlib.import_module
        """
        self._module_name = module_name
        self._import_func = import_func or (lambda: importlib.import_module(module_name))
        self._module: Any = None
        self._imported = False

    def __getattr__(self, name: str) -> Any:
        """Get an attribute from the module, importing it if necessary."""
        if not self._imported:
            try:
                _LOGGER.debug("Lazy importing module %s", self._module_name)
                self._module = self._import_func()
                self._imported = True
                _LOGGER.debug("Successfully imported module %s", self._module_name)
            except ImportError as err:
                _LOGGER.error("Failed to import module %s: %s", self._module_name, err)
                raise
        return getattr(self._module, name)

    def __bool__(self) -> bool:
        """Return True to allow checking if the module is available."""
        return True


def lazy_import(module_name: str) -> LazyModule:
    """Create a lazy module importer.
    
    Usage:
        # Instead of: import numpy as np
        np = lazy_import("numpy")
        
        # The module is only imported when first used:
        data = np.array([1, 2, 3])  # Import happens here
    
    Args:
        module_name: The name of the module to import lazily
        
    Returns:
        A LazyModule wrapper that will import the module when first accessed
    """
    return LazyModule(module_name)


def conditional_import(module_name: str, fallback: Any = None) -> Any:
    """Import a module conditionally, returning fallback if import fails.
    
    Usage:
        # Try to import numpy, return None if it fails
        np = conditional_import("numpy")
        if np:
            data = np.array([1, 2, 3])
        else:
            # Handle missing numpy
            pass
    
    Args:
        module_name: The name of the module to import
        fallback: The value to return if import fails (default: None)
        
    Returns:
        The imported module or the fallback value
    """
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return fallback


def lazy_function(func: Callable[..., T]) -> Callable[..., T]:
    """Decorator to make a function that uses heavy imports lazy.
    
    This decorator ensures that heavy imports inside a function only happen
    when the function is actually called, not when it's defined.
    
    Usage:
        @lazy_function
        def process_with_numpy(data):
            import numpy as np  # Only imported when function is called
            return np.array(data)
    """
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        return func(*args, **kwargs)
    return wrapper
