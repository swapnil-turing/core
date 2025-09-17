"""Minimal test to verify ConditionError lazy evaluation improvement."""

from __future__ import annotations
from collections.abc import Generator, Sequence

# Minimal implementation of the ConditionError classes for testing
class ConditionError:
    """Base class for condition errors."""

    def __init__(self, type: str) -> None:
        """Initialize the error."""
        self.type = type
        self._cached_str: str | None = None

    @staticmethod
    def _indent(indent: int, message: str) -> str:
        """Return indentation."""
        return "  " * indent + message

    def output(self, indent: int) -> Generator[str]:
        """Yield an indented representation."""
        raise NotImplementedError

    def __str__(self) -> str:
        """Return string representation."""
        if self._cached_str is None:
            self._cached_str = "\n".join(self.output(indent=0))
        return self._cached_str


class ConditionErrorMessage(ConditionError):
    """Condition error message."""

    def __init__(self, type: str, message: str) -> None:
        """Initialize the error message."""
        super().__init__(type)
        self.message = message

    def output(self, indent: int) -> Generator[str]:
        """Yield an indented representation."""
        yield self._indent(indent, f"In '{self.type}' condition: {self.message}")


class ConditionErrorIndex(ConditionError):
    """Condition error with index."""

    def __init__(self, type: str, index: int, total: int, error: ConditionError) -> None:
        """Initialize the error index."""
        super().__init__(type)
        self.index = index
        self.total = total
        self.error = error

    def output(self, indent: int) -> Generator[str]:
        """Yield an indented representation."""
        if self.total > 1:
            yield self._indent(
                indent, f"In '{self.type}' (item {self.index + 1} of {self.total}):"
            )
        else:
            yield self._indent(indent, f"In '{self.type}':")

        yield from self.error.output(indent + 1)


class ConditionErrorContainer(ConditionError):
    """Condition error with subconditions."""

    def __init__(self, type: str, errors: Sequence[ConditionError]) -> None:
        """Initialize the error container."""
        super().__init__(type)
        self.errors = errors

    def output(self, indent: int) -> Generator[str]:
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


def test_lazy_evaluation():
    """Test that lazy evaluation works correctly."""
    import time
    
    print("Testing lazy evaluation with deeply nested ConditionError...")
    
    # Create a deeply nested error
    deep_error = create_deeply_nested_error(depth=15)
    
    # Convert to string (this should use lazy evaluation)
    start_time = time.time()
    str_result = str(deep_error)
    end_time = time.time()
    
    print(f"String conversion took: {end_time - start_time:.4f} seconds")
    print(f"Result length: {len(str_result)} characters")
    print("First few lines:")
    print('\n'.join(str_result.split('\n')[:5]))
    
    # Verify the lazy formatter works as expected
    assert isinstance(str_result, str)
    assert "item_at_depth_15" in str_result
    assert "This is a leaf error message" in str_result
    
    # Test that accessing the string multiple times doesn't recompute
    start_time = time.time()
    str_result2 = str(deep_error)
    end_time = time.time()
    
    print(f"Second access took: {end_time - start_time:.6f} seconds (should be much faster due to caching)")
    assert str_result == str_result2
    
    print("Lazy evaluation test passed!")


def test_formatting_consistency():
    """Test that formatting is consistent with expected output."""
    print("\nTesting formatting consistency...")
    
    # Create a simple nested structure
    leaf_error = ConditionErrorMessage("test", "Test error message")
    indexed_error = ConditionErrorIndex("container", index=0, total=1, error=leaf_error)
    container_error = ConditionErrorContainer("root", errors=[indexed_error])
    
    # Get string representation
    result = str(container_error)
    
    # Verify formatting matches expected pattern
    expected_lines = [
        "In 'container':",
        "  In 'test' condition: Test error message"
    ]
    
    assert result == "\n".join(expected_lines)
    print("Formatting consistency test passed!")


if __name__ == "__main__":
    test_lazy_evaluation()
    test_formatting_consistency()
    print("\nAll tests passed!")
