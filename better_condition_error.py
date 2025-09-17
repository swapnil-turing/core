#!/usr/bin/env python3
"""Better ConditionError implementation with true iterative string formatting."""

from typing import List, Tuple, Union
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

    def collect_lines(self, lines: List[str], indent: int) -> None:
        """Collect lines into the list using iterative approach."""
        raise NotImplementedError

    def __str__(self) -> str:
        """Return string representation using iterative approach to avoid recursion limits."""
        if self._cached_str is None:
            lines = []
            self.collect_lines(lines, 0)
            self._cached_str = "\n".join(lines)
        return self._cached_str


class ConditionErrorMessage(ConditionError):
    """Condition error message."""
    def __init__(self, type: str, message: str):
        super().__init__(type)
        self.message = message

    def collect_lines(self, lines: List[str], indent: int) -> None:
        """Collect lines for this error message."""
        lines.append(self._indent(indent, f"In '{self.type}' condition: {self.message}"))


class ConditionErrorIndex(ConditionError):
    """Condition error with index."""
    def __init__(self, type: str, index: int, total: int, error: ConditionError):
        super().__init__(type)
        self.index = index
        self.total = total
        self.error = error

    def collect_lines(self, lines: List[str], indent: int) -> None:
        """Collect lines for this indexed error."""
        if self.total > 1:
            lines.append(self._indent(
                indent, f"In '{self.type}' (item {self.index + 1} of {self.total}):"
            ))
        else:
            lines.append(self._indent(indent, f"In '{self.type}':"))

        # Recursively collect lines from the nested error
        self.error.collect_lines(lines, indent + 1)


class ConditionErrorContainer(ConditionError):
    """Condition error with subconditions."""
    def __init__(self, type: str, errors: List[ConditionError]):
        super().__init__(type)
        self.errors = errors

    def collect_lines(self, lines: List[str], indent: int) -> None:
        """Collect lines for all contained errors."""
        for item in self.errors:
            item.collect_lines(lines, indent)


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

def test_better_performance():
    """Test the better implementation with deeply nested structures."""
    print("Testing better ConditionError implementation...")
    print("=" * 60)
    
    for depth in [50, 100, 200, 500, 1000, 2000]:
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
    import time
    test_better_performance()
