#!/usr/bin/env python3
"""Test basic imports from the runner module."""

import sys
import os

# Add the project root to the Python path
sys.path.insert(0, '/home/swapnil/turing/K/core_k')

try:
    # Test basic imports that don't require full HA setup
    from homeassistant.runner import (
        LOCK_FILE_NAME,
        LOCK_FILE_VERSION,
        SingleExecutionLock,
        ensure_single_execution,
        _write_lock_info,
        _report_existing_instance,
    )
    
    print("✓ Successfully imported runner module components")
    print(f"  LOCK_FILE_NAME: {LOCK_FILE_NAME}")
    print(f"  LOCK_FILE_VERSION: {LOCK_FILE_VERSION}")
    print(f"  SingleExecutionLock: {SingleExecutionLock}")
    print(f"  ensure_single_execution: {ensure_single_execution}")
    
    # Test that the constants have expected values
    assert LOCK_FILE_NAME == ".ha_run.lock", f"Expected '.ha_run.lock', got {LOCK_FILE_NAME}"
    assert LOCK_FILE_VERSION == 1, f"Expected version 1, got {LOCK_FILE_VERSION}"
    
    print("✓ All basic validation checks passed")
    
except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Validation failed: {e}")
    sys.exit(1)

print("\n✅ Runner module imports are working correctly!")
