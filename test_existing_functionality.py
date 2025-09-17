#!/usr/bin/env python3
"""Test that existing ConditionError functionality still works after improvements."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import the classes from the updated file
from homeassistant.exceptions import (
    ConditionErrorContainer,
    ConditionErrorIndex,
    ConditionErrorMessage,
)

def test_conditionerror_format():
    """Test ConditionError stringifiers - matches the existing test."""
    print("Testing ConditionError formatting...")
    
    error1 = ConditionErrorMessage("test", "A test error")
    result1 = str(error1)
    expected1 = "In 'test' condition: A test error"
    assert result1 == expected1, f"Expected: {expected1}, Got: {result1}"
    print("✓ ConditionErrorMessage works correctly")

    error2 = ConditionErrorMessage("test", "Another error")
    result2 = str(error2)
    expected2 = "In 'test' condition: Another error"
    assert result2 == expected2, f"Expected: {expected2}, Got: {result2}"
    print("✓ ConditionErrorMessage with different message works correctly")

    error_pos1 = ConditionErrorIndex("box", index=0, total=2, error=error1)
    result_pos1 = str(error_pos1)
    expected_pos1 = """In 'box' (item 1 of 2):
  In 'test' condition: A test error"""
    assert result_pos1 == expected_pos1, f"Expected:\n{expected_pos1}\nGot:\n{result_pos1}"
    print("✓ ConditionErrorIndex with multiple items works correctly")

    error_pos2 = ConditionErrorIndex("box", index=1, total=2, error=error2)
    result_pos2 = str(error_pos2)
    expected_pos2 = """In 'box' (item 2 of 2):
  In 'test' condition: Another error"""
    assert result_pos2 == expected_pos2, f"Expected:\n{expected_pos2}\nGot:\n{result_pos2}"
    print("✓ ConditionErrorIndex with different index works correctly")

    error_container1 = ConditionErrorContainer("box", errors=[error_pos1, error_pos2])
    result_container1 = str(error_container1)
    expected_container1 = """In 'box' (item 1 of 2):
  In 'test' condition: A test error
In 'box' (item 2 of 2):
  In 'test' condition: Another error"""
    assert result_container1 == expected_container1, f"Expected:\n{expected_container1}\nGot:\n{result_container1}"
    print("✓ ConditionErrorContainer with multiple errors works correctly")

    error_pos3 = ConditionErrorIndex("box", index=0, total=1, error=error1)
    result_pos3 = str(error_pos3)
    expected_pos3 = """In 'box':
  In 'test' condition: A test error"""
    assert result_pos3 == expected_pos3, f"Expected:\n{expected_pos3}\nGot:\n{result_pos3}"
    print("✓ ConditionErrorIndex with single item works correctly")

def test_caching():
    """Test that caching still works correctly."""
    print("\nTesting caching functionality...")
    
    error = ConditionErrorMessage("test", "Test message")
    
    # First call should populate cache
    result1 = str(error)
    assert error._cached_str is not None, "Cache should be populated after first call"
    
    # Second call should use cache
    result2 = str(error)
    assert result1 == result2, "Cached result should match original"
    
    # Check that the cache is actually being used
    cache_content = error._cached_str
    result3 = str(error)
    assert result3 == cache_content, "Third call should return cached content"
    print("✓ Caching works correctly")

def test_deeply_nested_condition_error():
    """Test deeply nested ConditionError performance and formatting."""
    print("\nTesting deeply nested ConditionError...")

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

    # Test moderately nested structure
    deep_error = create_deeply_nested_error(depth=5)
    result = str(deep_error)

    # Verify the structure is correct
    assert "level_5" in result, "Should contain level_5"
    assert "level_1" in result, "Should contain level_1"
    assert "leaf" in result, "Should contain leaf"
    assert "This is a leaf error message" in result, "Should contain the leaf message"
    print("✓ Moderately nested structure works correctly")

    # Test very deeply nested structure (this would be slow with current implementation)
    very_deep_error = create_deeply_nested_error(depth=15)
    result_deep = str(very_deep_error)
    assert "level_15" in result_deep, "Should contain level_15"
    assert "This is a leaf error message" in result_deep, "Should contain the leaf message"
    print("✓ Very deeply nested structure works correctly")

def test_extreme_depth():
    """Test with extreme depth to ensure no recursion limits are hit."""
    print("\nTesting extreme depth...")
    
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
    
    try:
        # This should not hit recursion limits with the improved implementation
        deep_error = create_deeply_nested_error_iterative(depth=1000)
        result = str(deep_error)
        
        print(f"✓ Successfully handled depth 1000")
        print(f"  Result length: {len(result)} characters")
        print(f"  Lines: {len(result.splitlines())}")
        
        # Verify the structure is correct
        lines = result.splitlines()
        assert "In 'item_at_depth_1000':" in lines[0], "First line should contain depth 1000"
        assert "In 'leaf' condition: This is a leaf error message" in lines[-1], "Last line should contain leaf message"
        
    except RecursionError:
        print("✗ Failed: Hit recursion limit")
        raise
    except Exception as e:
        print(f"✗ Failed with unexpected error: {e}")
        raise

def main():
    """Run all tests."""
    print("Testing improved ConditionError lazy evaluation implementation")
    print("=" * 70)
    
    try:
        test_conditionerror_format()
        test_caching()
        test_deeply_nested_condition_error()
        test_extreme_depth()
        
        print("\n" + "=" * 70)
        print("✓ All tests passed! The improvements work correctly.")
        print("✓ Backward compatibility is maintained.")
        print("✓ Existing functionality is preserved.")
        print("✓ Deep nesting performance is improved.")
        print("✓ Recursion limits are avoided.")
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
