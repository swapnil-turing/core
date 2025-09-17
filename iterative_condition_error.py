#!/usr/bin/env python3
"""Iterative ConditionError implementation to eliminate recursion completely."""

from typing import List, Tuple, Union, Optional
from collections import deque
from enum import Enum

class ActionType(Enum):
    """Types of actions for the iterative processing."""
    PROCESS_ERROR = "process_error"
    PROCESS_MESSAGE = "process_message"
    PROCESS_INDEX = "process_index"
    PROCESS_CONTAINER = "process_container"

class ConditionError:
    """Error during condition evaluation."""
    def __init__(self, type: str):
        self.type = type
        self._cached_str = None

    @staticmethod
    def _indent(indent: int, message: str) -> str:
        """Return indentation."""
        return "  " * indent + message

    def collect_lines_iterative(self, lines: List[str], initial_indent: int = 0) -> None:
        """Collect lines using iterative approach to avoid recursion limits."""
        # Stack holds (action_type, data, indent_level)
        stack = [(ActionType.PROCESS_ERROR, self, initial_indent)]
        
        while stack:
            action_type, data, indent = stack.pop()
            
            if action_type == ActionType.PROCESS_ERROR:
                # Process the specific error type
                if isinstance(data, ConditionErrorMessage):
                    stack.append((ActionType.PROCESS_MESSAGE, data, indent))
                elif isinstance(data, ConditionErrorIndex):
                    stack.append((ActionType.PROCESS_INDEX, data, indent))
                elif isinstance(data, ConditionErrorContainer):
                    stack.append((ActionType.PROCESS_CONTAINER, data, indent))
                    
            elif action_type == ActionType.PROCESS_MESSAGE:
                # Process message error
                error = data
                lines.append(self._indent(indent, f"In '{error.type}' condition: {error.message}"))
                
            elif action_type == ActionType.PROCESS_INDEX:
                # Process index error
                error = data
                if error.total > 1:
                    lines.append(self._indent(
                        indent, f"In '{error.type}' (item {error.index + 1} of {error.total}):"
                    ))
                else:
                    lines.append(self._indent(indent, f"In '{error.type}':"))
                
                # Process the nested error with increased indent
                stack.append((ActionType.PROCESS_ERROR, error.error, indent + 1))
                
            elif action_type == ActionType.PROCESS_CONTAINER:
                # Process container error
                error = data
                # Process errors in reverse order to maintain correct sequence
                for item in reversed(error.errors):
                    stack.append((ActionType.PROCESS_ERROR, item, indent))

    def __str__(self) -> str:
        """Return string representation using iterative approach."""
        if self._cached_str is None:
            lines = []
            self.collect_lines_iterative(lines, 0)
            self._cached_str = "\n".join(lines)
        return self._cached_str


class ConditionErrorMessage(ConditionError):
    """Condition error message."""
    def __init__(self, type: str, message: str):
        super().__init__(type)
        self.message = message


class ConditionErrorIndex(ConditionError):
    """Condition error with index."""
    def __init__(self, type: str, index: int, total: int, error: ConditionError):
        super().__init__(type)
        self.index = index
        self.total = total
        self.error = error


class ConditionErrorContainer(ConditionError):
    """Condition error with subconditions."""
    def __init__(self, type: str, errors: List[ConditionError]):
        super().__init__(type)
        self.errors = errors


def create_deeply_nested_error_iterative(depth: int = 10) -> ConditionErrorContainer:
    """Create a deeply nested ConditionError structure iteratively."""
    if depth == 0:
        return ConditionErrorMessage("leaf", "This is a leaf error message")

    # Build from bottom up iteratively
    current_error = ConditionErrorMessage("leaf", "This is a leaf error message")

    for level in range(1, depth + 1):
        current_error = ConditionErrorContainer(
            f"level_{level}",
            errors=[
                ConditionErrorIndex(f"item_at_depth_{level}", index=0, total=1, error=current_error)
            ]
        )

    return current_error

def test_iterative_performance():
    """Test the iterative implementation with deeply nested structures."""
    print("Testing iterative ConditionError implementation...")
    print("=" * 60)

    for depth in [50, 100, 200, 500, 1000, 2000, 5000]:
        print(f"\nTesting depth {depth}:")

        # Create the error structure
        start_create = time.time()
        deep_error = create_deeply_nested_error_iterative(depth=depth)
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
    test_iterative_performance()
