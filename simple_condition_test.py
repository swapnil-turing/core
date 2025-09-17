#!/usr/bin/env python3
"""Simple test script to demonstrate ConditionError lazy evaluation performance issues."""

import time
from dataclasses import dataclass
from typing import Generator, Sequence, Any

# Minimal implementation of ConditionError classes for testing
@dataclass(slots=True)
class ConditionError:
    """Error during condition evaluation."""
    type: str
    _cached_str: str | None = None

    @staticmethod
    def _indent(indent: int, message: str) -> str:
        """Return indentation."""
        return "  " * indent + message

    def output(self, indent: int) -> Generator[str, Any, None]:
        """Yield an indented representation."""
        raise NotImplementedError

    def __str__(self) -> str:
        """Return string representation."""
        if self._cached_str is None:
            self._cached_str = "\n".join(self.output(indent=0))
        return self._cached_str


@dataclass(slots=True)
class ConditionErrorMessage(ConditionError):
    """Condition error message."""
    message: str

    def output(self, indent: int) -> Generator[str, Any, None]:
        """Yield an indented representation."""
        yield self._indent(indent, f"In '{self.type}' condition: {self.message}")


@dataclass(slots=True)
class ConditionErrorIndex(ConditionError):
    """Condition error with index."""
    index: int
    total: int
    error: ConditionError

    def output(self, indent: int) -> Generator[str, Any, None]:
        """Yield an indented representation."""
        if self.total > 1:
            yield self._indent(
                indent, f"In '{self.type}' (item {self.index + 1} of {self.total}):"
            )
        else:
            yield self._indent(indent, f"In '{self.type}':")

        yield from self.error.output(indent + 1)


@dataclass(slots=True)
class ConditionErrorContainer(ConditionError):
    """Condition error with subconditions."""
    errors: Sequence[ConditionError]

    def output(self, indent: int) -> Generator[str, Any, None]:
        """Yield an indented representation."""
        for item in self.errors:
            yield from item.output(indent)


def create_deeply_nested_error(depth: int = 10) -> ConditionErrorContainer:
    """Create a deeply nested ConditionError structure."""
    if depth == 0:
        return ConditionErrorMessage("leaf", "This is a leaf error message")
    
    # Create nested structure
    inner_error = create_deeply_nested_error(depth - 1)
    return ConditionErrorContainer(
        f"level_{depth}",
        errors=[
            ConditionErrorIndex(f"item_at_depth_{depth}", index=0, total=1, error=inner_error)
        ]
    )

def test_current_performance():
    """Test current performance of deeply nested ConditionError string formatting."""
    print("Testing current ConditionError performance...")
    
    # Create a deeply nested error structure
    deep_error = create_deeply_nested_error(depth=15)
    
    # Measure time to convert to string
    start_time = time.time()
    result = str(deep_error)
    end_time = time.time()
    
    print(f"String conversion took: {end_time - start_time:.4f} seconds")
    print(f"Result length: {len(result)} characters")
    print("First few lines:")
    print('\n'.join(result.split('\n')[:5]))
    
    # Test with even deeper nesting
    print("\nTesting with depth 20...")
    deeper_error = create_deeply_nested_error(depth=20)
    start_time = time.time()
    result2 = str(deeper_error)
    end_time = time.time()
    
    print(f"String conversion took: {end_time - start_time:.4f} seconds")
    print(f"Result length: {len(result2)} characters")

if __name__ == "__main__":
    test_current_performance()
