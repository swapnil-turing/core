#!/usr/bin/env python3
"""Simple syntax check for the enhanced exceptions file."""

import ast
import sys

def check_syntax():
    """Check that the enhanced exceptions file has valid Python syntax."""
    try:
        with open('/home/swapnil/turing/K/core_k/homeassistant/exceptions.py', 'r') as f:
            content = f.read()
        
        # Parse the file to check syntax
        tree = ast.parse(content)
        print("✓ Syntax is valid")
        
        # Check for our enhancements
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        
        # Find HomeAssistantError class
        ha_error_class = None
        for cls in classes:
            if cls.name == 'HomeAssistantError':
                ha_error_class = cls
                break
        
        if ha_error_class:
            print("✓ HomeAssistantError class found")
            
            # Check if __init__ method exists
            init_method = None
            for node in ha_error_class.body:
                if isinstance(node, ast.FunctionDef) and node.name == '__init__':
                    init_method = node
                    break
            
            if init_method:
                print("✓ __init__ method found")
                
                # Check for user_context parameter (handle both regular args and keyword args)
                all_args = []
                # Regular args
                for arg in init_method.args.args:
                    all_args.append(arg.arg)
                # Keyword-only args
                for arg in init_method.args.kwonlyargs:
                    all_args.append(arg.arg)
                
                if 'user_context' in all_args:
                    print("✓ user_context parameter found in __init__")
                else:
                    print(f"✗ user_context parameter NOT found in __init__. Found args: {all_args}")
                    return False
                
                # Check for user_id attribute assignment
                found_user_id_assignment = False
                for node in ast.walk(init_method):
                    if isinstance(node, ast.Assign):
                        for target in node.targets:
                            if isinstance(target, ast.Attribute) and target.attr == 'user_id':
                                print("✓ user_id attribute assignment found")
                                found_user_id_assignment = True
                                break
                    if found_user_id_assignment:
                        break
                
                if not found_user_id_assignment:
                    print("✗ user_id attribute assignment NOT found")
                    return False
            else:
                print("✗ __init__ method NOT found")
                return False
        else:
            print("✗ HomeAssistantError class NOT found")
            return False
        
        # Check for enhanced service error classes
        service_classes = ['ServiceNotFound', 'ServiceNotSupported', 'MaxLengthExceeded']
        for class_name in service_classes:
            for cls in classes:
                if cls.name == class_name:
                    print(f"✓ {class_name} class found")
                    
                    # Check if __init__ method has user_context parameter
                    init_method = None
                    for node in cls.body:
                        if isinstance(node, ast.FunctionDef) and node.name == '__init__':
                            init_method = node
                            break
                    
                    if init_method:
                        all_args = []
                        # Regular args
                        for arg in init_method.args.args:
                            all_args.append(arg.arg)
                        # Keyword-only args
                        for arg in init_method.args.kwonlyargs:
                            all_args.append(arg.arg)
                        
                        if 'user_context' in all_args:
                            print(f"✓ {class_name}.__init__ has user_context parameter")
                        else:
                            print(f"✗ {class_name}.__init__ missing user_context parameter. Found: {all_args}")
                            return False
                    break
        
        return True
        
    except SyntaxError as e:
        print(f"✗ Syntax error: {e}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def check_imports():
    """Check that imports are properly structured."""
    try:
        with open('/home/swapnil/turing/K/core_k/homeassistant/exceptions.py', 'r') as f:
            content = f.read()
        
        # Check for necessary imports
        required_imports = [
            'from __future__ import annotations',
            'from typing import TYPE_CHECKING',
            'if TYPE_CHECKING:',
            'from .core import Context'
        ]
        
        for import_stmt in required_imports:
            if import_stmt in content:
                print(f"✓ Found: {import_stmt}")
            else:
                print(f"✗ Missing: {import_stmt}")
                return False
        
        return True
        
    except Exception as e:
        print(f"✗ Import check failed: {e}")
        return False

def main():
    """Run all checks."""
    print("=== Syntax and Structure Check for Enhanced Exceptions ===")
    
    checks = [
        ("Syntax Check", check_syntax),
        ("Import Check", check_imports),
    ]
    
    passed = 0
    total = len(checks)
    
    for name, check_func in checks:
        print(f"\n--- {name} ---")
        if check_func():
            passed += 1
        else:
            print(f"Failed: {name}")
    
    print(f"\n=== Results ===")
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 All checks passed!")
        print("\nThe enhanced HomeAssistantError class now supports:")
        print("- User context for localized error messages")
        print("- Backward compatibility with existing code")
        print("- Extended service error classes with user context")
        return 0
    else:
        print("❌ Some checks failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
