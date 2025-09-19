#!/usr/bin/env python3
"""Integration test for optimized lock mechanism."""

import subprocess
import sys
import tempfile
import time
from pathlib import Path


def test_multiple_instance_startup():
    """Test that multiple Home Assistant instances handle locking correctly."""
    print("Testing multiple Home Assistant instance startup...")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        config_dir = Path(tmpdir)
        
        # Start first instance (should succeed)
        print("Starting first instance...")
        proc1 = subprocess.Popen([
            sys.executable, "-m", "homeassistant", 
            "--config", str(config_dir),
            "--script", "check_config"  # Use check_config script for quick test
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Wait a bit for first instance to start
        time.sleep(0.5)
        
        # Start second instance (should fail due to lock)
        print("Starting second instance...")
        proc2 = subprocess.Popen([
            sys.executable, "-m", "homeassistant",
            "--config", str(config_dir),
            "--script", "check_config"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Wait for both processes to complete
        stdout1, stderr1 = proc1.communicate(timeout=10)
        stdout2, stderr2 = proc2.communicate(timeout=10)
        
        print(f"First instance exit code: {proc1.returncode}")
        print(f"Second instance exit code: {proc2.returncode}")
        
        # First instance should succeed or fail for reasons other than lock
        # Second instance should fail with lock error
        if "Another Home Assistant instance is already running" in stderr2:
            print("✓ Second instance correctly detected existing lock")
            return True
        else:
            print("✗ Second instance did not detect existing lock")
            print("STDERR1:", stderr1)
            print("STDERR2:", stderr2)
            return False


def test_stale_lock_recovery():
    """Test that stale locks are handled correctly."""
    print("\nTesting stale lock recovery...")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        config_dir = Path(tmpdir)
        lock_file = config_dir / ".ha_run.lock"
        
        # Create a stale lock file
        import json
        import os
        
        stale_info = {
            "pid": 99999,  # Non-existent PID
            "version": 2,
            "ha_version": "2025.1.0",
            "start_ts": time.time() - 400,  # Very old timestamp
            "hostname": "test-host",
        }
        
        with open(lock_file, "w") as f:
            json.dump(stale_info, f)
        
        # Set file modification time to be very old
        os.utime(lock_file, (time.time() - 400, time.time() - 400))
        
        print("Starting instance with stale lock...")
        proc = subprocess.Popen([
            sys.executable, "-m", "homeassistant",
            "--config", str(config_dir),
            "--script", "check_config"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        stdout, stderr = proc.communicate(timeout=10)
        
        print(f"Instance exit code: {proc.returncode}")
        
        # Should succeed after detecting and cleaning up stale lock
        if proc.returncode == 0 or "stale" in stderr.lower():
            print("✓ Stale lock handled correctly")
            return True
        else:
            print("✗ Stale lock not handled correctly")
            print("STDERR:", stderr)
            return False


if __name__ == "__main__":
    print("Testing Home Assistant lock mechanism integration...\n")
    
    try:
        success1 = test_multiple_instance_startup()
        success2 = test_stale_lock_recovery()
        
        if success1 and success2:
            print("\n🎉 Integration tests passed!")
        else:
            print("\n❌ Some integration tests failed")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n💥 Integration test error: {e}")
        sys.exit(1)
