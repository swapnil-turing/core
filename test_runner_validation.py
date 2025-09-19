#!/usr/bin/env python3
"""Validate the single instance runner tests."""

import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, '/home/swapnil/turing/K/core_k')

from homeassistant import runner
from homeassistant.const import __version__


def test_concurrent_instances():
    """Test that multiple concurrent instances are properly prevented."""
    print("Testing concurrent instance prevention...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_dir = str(tmp_dir)
        lock_file_path = Path(config_dir) / runner.LOCK_FILE_NAME

        # First instance successfully acquires the lock
        with runner.ensure_single_execution(config_dir) as first_lock:
            assert first_lock.exit_code is None, "First instance should succeed"
            assert lock_file_path.exists(), "Lock file should exist"

            # Try to start a second instance concurrently (should be blocked)
            with runner.ensure_single_execution(config_dir) as second_lock:
                assert second_lock.exit_code == 1, "Second instance should be blocked"

        # After first instance releases lock, a new instance should be able to start
        with runner.ensure_single_execution(config_dir) as third_lock:
            assert third_lock.exit_code is None, "Third instance should succeed after lock release"
            assert lock_file_path.exists(), "Lock file should still exist"

    print("✓ Concurrent instance prevention test passed")


def test_simultaneous_attempts():
    """Test multiple simultaneous attempts to start instances."""
    print("Testing simultaneous instance attempts...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_dir = str(tmp_dir)
        
        # Use threading to simulate multiple processes trying to start simultaneously
        results = []
        threads = []

        def attempt_start_instance(instance_id: int) -> None:
            """Attempt to start a Home Assistant instance."""
            try:
                with runner.ensure_single_execution(config_dir) as lock:
                    results.append((instance_id, lock.exit_code))
                    if lock.exit_code is None:
                        # Hold the lock briefly to simulate startup
                        time.sleep(0.1)
            except Exception as e:
                results.append((instance_id, f"exception: {e}"))

        # Create multiple threads attempting to start instances simultaneously
        for i in range(5):
            thread = threading.Thread(target=attempt_start_instance, args=(i,))
            threads.append(thread)

        # Start all threads at nearly the same time
        for thread in threads:
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Exactly one instance should succeed (exit_code is None)
        successful_instances = [item for item in results if item[1] is None]
        blocked_instances = [item for item in results if item[1] == 1]

        assert len(successful_instances) == 1, f"Expected exactly 1 successful instance, got {len(successful_instances)}"
        assert len(blocked_instances) == 4, f"Expected 4 blocked instances, got {len(blocked_instances)}"

    print("✓ Simultaneous attempts test passed")


def test_sequential_runs():
    """Test that sequential runs work correctly after lock is released."""
    print("Testing sequential runs...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_dir = str(tmp_dir)
        lock_file_path = Path(config_dir) / runner.LOCK_FILE_NAME

        with runner.ensure_single_execution(config_dir) as lock:
            assert lock.exit_code is None, "First instance should succeed"
            assert lock_file_path.exists(), "Lock file should exist"
            with open(lock_file_path, encoding="utf-8") as f:
                first_data = json.load(f)

        # Lock file should still exist after first run (not unlinked)
        assert lock_file_path.exists(), "Lock file should persist"

        # Small delay to ensure different timestamp
        time.sleep(0.00001)

        with runner.ensure_single_execution(config_dir) as lock:
            assert lock.exit_code is None, "Second instance should succeed"
            assert lock_file_path.exists(), "Lock file should still exist"
            with open(lock_file_path, encoding="utf-8") as f:
                second_data = json.load(f)
                assert second_data["pid"] == os.getpid(), "PID should match current process"
                assert second_data["start_ts"] > first_data["start_ts"], "Timestamp should be newer"

        # Lock file should still exist after second run (not unlinked)
        assert lock_file_path.exists(), "Lock file should persist after second run"

    print("✓ Sequential runs test passed")


def test_lock_file_persistence():
    """Test that lock file is never unlinked to avoid race conditions."""
    print("Testing lock file persistence...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_dir = str(tmp_dir)
        lock_file_path = Path(config_dir) / runner.LOCK_FILE_NAME

        # First run creates the lock file
        with runner.ensure_single_execution(config_dir) as lock:
            assert lock.exit_code is None, "First instance should succeed"
            assert lock_file_path.exists(), "Lock file should exist"
            # Get inode to verify it's the same file
            stat1 = lock_file_path.stat()

        # After context exit, file should still exist
        assert lock_file_path.exists(), "Lock file should persist after context exit"
        stat2 = lock_file_path.stat()
        # Verify it's the exact same file (same inode)
        assert stat1.st_ino == stat2.st_ino, "Lock file should be the same inode"

        # Second run should reuse the same file
        with runner.ensure_single_execution(config_dir) as lock:
            assert lock.exit_code is None, "Second instance should succeed"
            assert lock_file_path.exists(), "Lock file should exist"
            stat3 = lock_file_path.stat()
            # Still the same file (not recreated)
            assert stat1.st_ino == stat3.st_ino, "Lock file should still be the same inode"

        # After second run, still the same file
        assert lock_file_path.exists(), "Lock file should persist after second run"
        stat4 = lock_file_path.stat()
        assert stat1.st_ino == stat4.st_ino, "Lock file should remain the same inode"

    print("✓ Lock file persistence test passed")


def main():
    """Run all validation tests."""
    print("Running Home Assistant single instance validation tests...\n")
    
    try:
        test_concurrent_instances()
        test_simultaneous_attempts()
        test_sequential_runs()
        test_lock_file_persistence()
        
        print("\n✅ All tests passed! Single instance validation is working correctly.")
        return 0
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
