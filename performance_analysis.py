#!/usr/bin/env python3
"""Performance analysis script to identify bottlenecks in ConditionError string formatting."""

import time
import tracemalloc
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

def analyze_performance():
    """Analyze performance characteristics of current implementation."""
    print("Performance Analysis of ConditionError String Formatting")
    print("=" * 60)
    
    for depth in [5, 10, 15, 20, 25, 30]:
        print(f"\nTesting depth {depth}:")
        
        # Create the error structure
        deep_error = create_deeply_nested_error(depth=depth)
        
        # Measure memory before
        tracemalloc.start()
        
        # Measure time to convert to string
        start_time = time.time()
        result = str(deep_error)
        end_time = time.time()
        
        # Measure memory after
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        print(f"  String conversion took: {end_time - start_time:.6f} seconds")
        print(f"  Result length: {len(result)} characters")
        print(f"  Memory usage: {current / 1024:.2f} KB current, {peak / 1024:.2f} KB peak")
        
        # Test caching effectiveness
        start_time = time.time()
        result2 = str(deep_error)
        end_time = time.time()
        
        print(f"  Cached access took: {end_time - start_time:.6f} seconds")
        print(f"  Cache works: {result == result2}")

def profile_output_method():
    """Profile the output method to identify bottlenecks."""
    print("\n" + "=" * 60)
    print("Profiling the output() method calls")
    print("=" * 60)

    deep_error = create_deeply_nested_error(depth=10)

    # Count generator calls by patching concrete classes
    generator_calls = 0

    # Patch ConditionErrorMessage.output
    original_message_output = ConditionErrorMessage.output
    def counting_message_output(self, indent: int):
        nonlocal generator_calls
        generator_calls += 1
        yield from original_message_output(self, indent)

    # Patch ConditionErrorIndex.output
    original_index_output = ConditionErrorIndex.output
    def counting_index_output(self, indent: int):
        nonlocal generator_calls
        generator_calls += 1
        yield from original_index_output(self, indent)

    # Patch ConditionErrorContainer.output
    original_container_output = ConditionErrorContainer.output
    def counting_container_output(self, indent: int):
        nonlocal generator_calls
        generator_calls += 1
        yield from original_container_output(self, indent)

    # Apply patches
    ConditionErrorMessage.output = counting_message_output
    ConditionErrorIndex.output = counting_index_output
    ConditionErrorContainer.output = counting_container_output

    start_time = time.time()
    result = str(deep_error)
    end_time = time.time()

    print(f"String conversion took: {end_time - start_time:.6f} seconds")
    print(f"Total generator calls: {generator_calls}")
    if generator_calls > 0:
        print(f"Average time per call: {(end_time - start_time) / generator_calls * 1000:.4f} ms")

    # Restore original methods
    ConditionErrorMessage.output = original_message_output
    ConditionErrorIndex.output = original_index_output
    ConditionErrorContainer.output = original_container_output

if __name__ == "__main__":
    analyze_performance()
    profile_output_method()
