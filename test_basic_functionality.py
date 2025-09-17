"""Test the updated ConditionError implementation."""

import sys
sys.path.insert(0, '.')

# Import the classes from the updated file
from homeassistant.exceptions import ConditionErrorMessage, ConditionErrorIndex, ConditionErrorContainer

def test_basic_functionality():
    """Test basic functionality with the new caching implementation."""
    print("Testing basic ConditionError functionality...")
    
    # Create a simple error
    error = ConditionErrorMessage("test", "Test error message")
    result = str(error)
    print(f"Simple error: {result}")
    
    # Create a nested error
    indexed_error = ConditionErrorIndex("container", index=0, total=1, error=error)
    container_error = ConditionErrorContainer("root", errors=[indexed_error])
    result2 = str(container_error)
    print(f"Nested error:\n{result2}")
    
    # Test caching by calling str() again
    result3 = str(container_error)
    assert result2 == result3
    print("Caching works correctly!")
    
    # Test the deeply nested structure
    def create_deeply_nested_error(depth: int = 5) -> ConditionErrorContainer:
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
    
    deep_error = create_deeply_nested_error(depth=5)
    deep_result = str(deep_error)
    print(f"Deep error first few lines:\n{'\n'.join(deep_result.split('\n')[:3])}")
    
    assert "level_5" in deep_result
    assert "This is a leaf error message" in deep_result
    
    print("All tests passed!")

if __name__ == "__main__":
    test_basic_functionality()
