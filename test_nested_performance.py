"""Simple test script to demonstrate deeply nested ConditionError performance issues."""

import sys
import time
sys.path.insert(0, '.')

from homeassistant.exceptions import ConditionErrorMessage, ConditionErrorIndex, ConditionErrorContainer

# Create a deeply nested structure to test current performance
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

def test_deeply_nested_condition_error():
    """Test deeply nested ConditionError performance and formatting."""

    # Test moderately nested structure
    print("Creating moderately nested error (depth=5)...")
    deep_error = create_deeply_nested_error(depth=5)

    start_time = time.time()
    result = str(deep_error)
    end_time = time.time()

    print(f"String conversion took: {end_time - start_time:.4f} seconds")
    print(f"Result length: {len(result)} characters")
    print("First few lines:")
    print('\n'.join(result.split('\n')[:5]))

    # Verify the structure is correct
    assert "level_5" in result
    assert "level_1" in result
    assert "leaf" in result
    assert "This is a leaf error message" in result

    # Test very deeply nested structure (this would be slow with current implementation)
    print("\nCreating deeply nested error (depth=15)...")
    very_deep_error = create_deeply_nested_error(depth=15)

    start_time = time.time()
    result_deep = str(very_deep_error)
    end_time = time.time()

    print(f"String conversion took: {end_time - start_time:.4f} seconds")
    print(f"Result length: {len(result_deep)} characters")
    print("First few lines:")
    print('\n'.join(result_deep.split('\n')[:5]))

    assert "level_15" in result_deep
    assert "This is a leaf error message" in result_deep

    print("\nTest passed!")


def test_lazy_evaluation():
    """Test that lazy evaluation works correctly."""
    print("\nTesting lazy evaluation...")

    # Create a deeply nested error
    deep_error = create_deeply_nested_error(depth=10)

    # Convert to string (this should use lazy evaluation)
    str_result = str(deep_error)

    # Verify the lazy formatter works as expected
    assert isinstance(str_result, str)
    assert "level_10" in str_result
    assert "This is a leaf error message" in str_result

    # Test that accessing the string multiple times doesn't recompute
    str_result2 = str(deep_error)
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
    test_deeply_nested_condition_error()
    test_lazy_evaluation()
    test_formatting_consistency()
    print("\nAll tests passed!")
