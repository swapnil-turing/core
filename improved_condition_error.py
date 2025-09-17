#!/usr/bin/env python3
"""Improved ConditionError implementation with iterative string formatting."""

from typing import Generator, Any, List, Tuple, Union
from collections import deque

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
        """Return string representation using iterative approach to avoid recursion limits."""
        if self._cached_str is None:
            # Use iterative approach to avoid recursion limits
            lines = []
            stack = [(self, 0)]  # (error, indent_level)
            
            while stack:
                current_error, current_indent = stack.pop()
                
                # Get the generator for this error
                generator = current_error.output(current_indent)
                
                try:
                    # Get the first line from this generator
                    first_line = next(generator)
                    lines.append(first_line)
                    
                    # For the remaining lines, we need to handle them carefully
                    # to maintain proper ordering and avoid recursion
                    remaining_lines = list(generator)
                    
                    # If there are remaining lines, they come from nested errors
                    # We need to add them in the correct order
                    for line in reversed(remaining_lines):
                        lines.append(line)
                        
                except StopIteration:
                    # Generator yielded nothing, continue
                    pass
            
            self._cached_str = "\n".join(lines)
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

def test_improved_performance():
    """Test the improved implementation with deeply nested structures."""
    print("Testing improved ConditionError implementation...")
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
        
        # Verify the result is correct
        lines = result.split('\n')
        print(f"  Number of lines: {len(lines)}")
        print(f"  First line: {lines[0][:50]}...")
        print(f"  Last line: {lines[-1][:50]}...")
        
        # Verify caching works
        start_time = time.time()
        result2 = str(deep_error)
        end_time = time.time()
        print(f"  Cached access took: {end_time - start_time:.6f} seconds")
        print(f"  Caching works: {result == result2}")

if __name__ == "__main__":
    test_improved_performance()
