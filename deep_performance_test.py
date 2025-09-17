#!/usr/bin/env python3
"""Deep performance test to identify when ConditionError becomes slow."""

import time
from typing import Generator, Any

class ConditionError:
    """Error during condition evaluation."""
    def __init__(self, type: str):
        self.type = type
        self._cached_str = None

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


class ConditionErrorMessage(ConditionError):
    """Condition error message."""
    def __init__(self, type: str, message: str):
        super().__init__(type)
        self.message = message

    def output(self, indent: int) -> Generator[str, Any, None]:
        """Yield an indented representation."""
        yield self._indent(indent, f"In '{self.type}' condition: {self.message}")


class ConditionErrorIndex(ConditionError):
    """Condition error with index."""
    def __init__(self, type: str, index: int, total: int, error: ConditionError):
        super().__init__(type)
        self.index = index
        self.total = total
        self.error = error

    def output(self, indent: int) -> Generator[str, Any, None]:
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
    def __init__(self, type: str, errors: list[ConditionError]):
        super().__init__(type)
        self.errors = errors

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

def test_deep_nesting():
    """Test with very deep nesting to identify performance issues."""
    print("Testing deeply nested ConditionError performance...")
    print("=" * 60)
    
    for depth in [50, 100, 200, 500, 1000]:
        print(f"\nTesting depth {depth}:")
        
        # Create the error structure
        start_create = time.time()
        deep_error = create_deeply_nested_error(depth=depth)
        end_create = time.time()
        
        print(f"  Creation time: {end_create - start_create:.6f} seconds")
        
        # Measure time to convert to string
        start_time = time.time()
        result = str(deep_error)
        end_time = time.time()
        
        print(f"  String conversion took: {end_time - start_time:.6f} seconds")
        print(f"  Result length: {len(result)} characters")
        
        # Test if the result is reasonable
        lines = result.split('\n')
        print(f"  Number of lines: {len(lines)}")
        print(f"  First line: {lines[0][:80]}...")
        print(f"  Last line: {lines[-1][:80]}...")

def test_memory_usage():
    """Test memory usage with large structures."""
    print("\n" + "=" * 60)
    print("Testing memory usage with large structures")
    print("=" * 60)
    
    import tracemalloc
    
    for depth in [100, 500, 1000]:
        print(f"\nTesting memory usage for depth {depth}:")
        
        tracemalloc.start()
        
        # Create the error structure
        deep_error = create_deeply_nested_error(depth=depth)
        
        # Convert to string
        result = str(deep_error)
        
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        print(f"  Current memory: {current / 1024:.2f} KB")
        print(f"  Peak memory: {peak / 1024:.2f} KB")
        print(f"  Memory per nesting level: {current / depth:.2f} bytes")

if __name__ == "__main__":
    test_deep_nesting()
    test_memory_usage()
