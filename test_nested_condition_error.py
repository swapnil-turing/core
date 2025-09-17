"""Test script to demonstrate deeply nested ConditionError performance issues."""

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

def test_deeply_nested_performance():
    """Test performance of deeply nested ConditionError string formatting."""
    import time
    
    # Create a deeply nested error structure
    deep_error = create_deeply_nested_error(depth=15)
    
    # Measure time to convert to string
    start_time = time.time()
    result = str(deep_error)
    end_time = time.time()
    
    print(f"String conversion took: {end_time - start_time:.4f} seconds")
    print(f"Result length: {len(result)} characters")
    print("First few lines:")
    print('\n'.join(result.split('\n')[:5]))

if __name__ == "__main__":
    test_deeply_nested_performance()
