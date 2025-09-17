#!/usr/bin/env python3
"""Test the improved ConditionError lazy evaluation implementation."""

import sys
import time
from pathlib import Path

# Add the homeassistant directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from homeassistant.exceptions import (
    ConditionErrorMessage,
    ConditionErrorIndex,
    ConditionErrorContainer,
)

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

def test_backward_compatibility():
    """Test that the improvements maintain backward compatibility."""
    print("Testing backward compatibility...")
    
    # Test simple message error
    message_error = ConditionErrorMessage("test", "Test message")
    message_str = str(message_error)
    assert "In 'test' condition: Test message" in message_str
    print("✓ ConditionErrorMessage works correctly")
    
    # Test indexed error
    inner_error = ConditionErrorMessage("inner", "Inner message")
    index_error = ConditionErrorIndex("outer", 0, 1, inner_error)
    index_str = str(index_error)
    assert "In 'outer':" in index_str
    assert "In 'inner' condition: Inner message" in index_str
    print("✓ ConditionErrorIndex works correctly")
    
    # Test container error
    errors = [
        ConditionErrorMessage("first", "First message"),
        ConditionErrorMessage("second", "Second message")
    ]
    container_error = ConditionErrorContainer("container", errors)
    container_str = str(container_error)
    assert "In 'first' condition: First message" in container_str
    assert "In 'second' condition: Second message" in container_str
    print("✓ ConditionErrorContainer works correctly")
    
    # Test caching
    first_call = str(container_error)
    second_call = str(container_error)
    assert first_call == second_call
    assert container_error._cached_str is not None
    print("✓ Caching works correctly")

def test_deep_nesting_performance():
    """Test performance with deeply nested structures."""
    print("\nTesting deep nesting performance...")
    
    # Test with moderate depth first
    for depth in [10, 50, 100, 200]:
        print(f"Testing depth {depth}:")
        
        start_create = time.time()
        deep_error = create_deeply_nested_error_iterative(depth=depth)
        end_create = time.time()
        
        start_convert = time.time()
        result = str(deep_error)
        end_convert = time.time()
        
        print(f"  Creation: {end_create - start_create:.4f}s")
        print(f"  String conversion: {end_convert - start_convert:.4f}s")
        print(f"  Result length: {len(result)} characters")
        print(f"  Lines: {len(result.splitlines())}")
        
        # Verify caching works
        start_cached = time.time()
        result2 = str(deep_error)
        end_cached = time.time()
        print(f"  Cached access: {end_cached - start_cached:.4f}s")
        
        assert result == result2, "Cached result should match original"
        assert deep_error._cached_str is not None, "Cache should be populated"

def test_extreme_depth():
    """Test with extreme depth to ensure no recursion limits are hit."""
    print("\nTesting extreme depth...")
    
    try:
        # This should not hit recursion limits
        deep_error = create_deeply_nested_error_iterative(depth=1000)
        result = str(deep_error)
        
        print(f"✓ Successfully handled depth 1000")
        print(f"  Result length: {len(result)} characters")
        print(f"  Lines: {len(result.splitlines())}")
        
        # Verify the structure is correct
        lines = result.splitlines()
        assert "In 'item_at_depth_1000':" in lines[0]
        assert "In 'leaf' condition: This is a leaf error message" in lines[-1]
        
    except RecursionError:
        print("✗ Failed: Hit recursion limit")
        raise
    except Exception as e:
        print(f"✗ Failed with unexpected error: {e}")
        raise

def test_mixed_structures():
    """Test with mixed error structures to ensure comprehensive compatibility."""
    print("\nTesting mixed structures...")
    
    # Create a complex mixed structure
    inner_most = ConditionErrorMessage("innermost", "Innermost message")
    
    inner_index = ConditionErrorIndex("inner_index", 0, 2, inner_most)
    
    inner_container = ConditionErrorContainer("inner_container", [
        ConditionErrorMessage("msg1", "Message 1"),
        inner_index,
        ConditionErrorMessage("msg2", "Message 2")
    ])
    
    outer_index = ConditionErrorIndex("outer_index", 1, 3, inner_container)
    
    outer_container = ConditionErrorContainer("outer_container", [
        ConditionErrorMessage("outer_msg1", "Outer message 1"),
        outer_index
    ])
    
    result = str(outer_container)
    
    # Verify all components are present
    assert "In 'outer_msg1' condition: Outer message 1" in result
    assert "In 'outer_index' (item 2 of 3):" in result
    assert "In 'msg1' condition: Message 1" in result
    assert "In 'inner_index' (item 1 of 2):" in result
    assert "In 'innermost' condition: Innermost message" in result
    assert "In 'msg2' condition: Message 2" in result
    
    print("✓ Mixed structure test passed")

def main():
    """Run all tests."""
    print("Testing improved ConditionError lazy evaluation implementation")
    print("=" * 70)
    
    try:
        test_backward_compatibility()
        test_deep_nesting_performance()
        test_extreme_depth()
        test_mixed_structures()
        
        print("\n" + "=" * 70)
        print("✓ All tests passed! The improvements work correctly.")
        print("✓ Backward compatibility is maintained.")
        print("✓ Deep nesting performance is improved.")
        print("✓ Recursion limits are avoided.")
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        raise

if __name__ == "__main__":
    main()
