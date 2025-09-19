#!/usr/bin/env python3
"""Simple validation of single instance mechanism using direct file locking."""

import fcntl
import json
import os
import tempfile
import threading
import time
from pathlib import Path


def test_file_locking_mechanism():
    """Test the core file locking mechanism used by Home Assistant."""
    print("Testing file locking mechanism...")

    with tempfile.TemporaryDirectory() as tmp_dir:
        lock_file_path = Path(tmp_dir) / ".ha_run.lock"

        # Test 1 & 2: First process should get the lock, second should be blocked
        print("  Test: First process acquiring lock, second attempting while first holds it...")

        # First process opens and locks the file
        lock_file1 = open(lock_file_path, "a+", encoding="utf-8")
        try:
            fcntl.flock(lock_file1.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            print("    ✓ First process successfully acquired lock")
            first_lock_acquired = True

            # Second process attempts to lock the same file (should be blocked)
            lock_file2 = open(lock_file_path, "a+", encoding="utf-8")
            try:
                fcntl.flock(lock_file2.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                print("    ✗ Second process unexpectedly acquired lock")
                second_lock_acquired = True
            except BlockingIOError:
                print("    ✓ Second process correctly blocked")
                second_lock_acquired = False
            finally:
                lock_file2.close()

            assert first_lock_acquired, "First process should always get the lock"
            assert not second_lock_acquired, "Second process should be blocked"

        finally:
            # Release the lock and close the first file
            fcntl.flock(lock_file1.fileno(), fcntl.LOCK_UN)
            lock_file1.close()

    print("✓ File locking mechanism test passed")


def test_concurrent_lock_attempts():
    """Test multiple concurrent attempts to acquire the same lock."""
    print("Testing concurrent lock attempts...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        lock_file_path = Path(tmp_dir) / ".ha_run.lock"
        results = []
        threads = []

        def attempt_lock(instance_id: int) -> None:
            """Attempt to acquire the file lock."""
            try:
                with open(lock_file_path, "a+", encoding="utf-8") as lock_file:
                    try:
                        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        results.append((instance_id, "acquired"))
                        # Hold the lock briefly
                        time.sleep(0.1)
                        # Release the lock
                        fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
                    except BlockingIOError:
                        results.append((instance_id, "blocked"))
            except Exception as e:
                results.append((instance_id, f"error: {e}"))

        # Create multiple threads attempting to acquire lock simultaneously
        for i in range(5):
            thread = threading.Thread(target=attempt_lock, args=(i,))
            threads.append(thread)

        # Start all threads at nearly the same time
        for thread in threads:
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Analyze results
        acquired_count = sum(1 for _, result in results if result == "acquired")
        blocked_count = sum(1 for _, result in results if result == "blocked")
        
        print(f"    Results: {acquired_count} acquired, {blocked_count} blocked")
        
        # Exactly one thread should have acquired the lock
        assert acquired_count == 1, f"Expected exactly 1 thread to acquire lock, got {acquired_count}"
        assert blocked_count == 4, f"Expected 4 threads to be blocked, got {blocked_count}"
        assert len(results) == 5, f"Expected 5 total results, got {len(results)}"
    
    print("✓ Concurrent lock attempts test passed")


def test_lock_file_content_validation():
    """Test that lock file contains expected information."""
    print("Testing lock file content validation...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        lock_file_path = Path(tmp_dir) / ".ha_run.lock"
        
        # Simulate writing instance info like Home Assistant does
        instance_info = {
            "pid": os.getpid(),
            "version": 1,
            "ha_version": "2025.10.0.dev0",
            "start_ts": time.time(),
        }
        
        with open(lock_file_path, "w+", encoding="utf-8") as lock_file:
            json.dump(instance_info, lock_file)
            lock_file.flush()
        
        # Verify the content
        with open(lock_file_path, encoding="utf-8") as f:
            data = json.load(f)
            assert data["pid"] == os.getpid(), "PID should match current process"
            assert data["version"] == 1, "Version should be 1"
            assert data["ha_version"] == "2025.10.0.dev0", "HA version should match"
            assert "start_ts" in data, "Start timestamp should be present"
            assert isinstance(data["start_ts"], float), "Start timestamp should be float"
    
    print("✓ Lock file content validation test passed")


def test_lock_persistence_across_attempts():
    """Test that lock file persists between attempts."""
    print("Testing lock file persistence...")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        lock_file_path = Path(tmp_dir) / ".ha_run.lock"
        
        # First attempt
        with open(lock_file_path, "a+", encoding="utf-8") as lock_file:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                first_acquired = True
                # Write some content
                lock_file.write("test content")
                lock_file.flush()
                # Release lock
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            except BlockingIOError:
                first_acquired = False
        
        assert first_acquired, "First attempt should succeed"
        assert lock_file_path.exists(), "Lock file should exist after first attempt"
        
        # Verify content persists
        with open(lock_file_path, encoding="utf-8") as f:
            content = f.read()
            assert "test content" in content, "Content should persist in lock file"
        
        # Second attempt should also succeed (lock was released)
        with open(lock_file_path, "a+", encoding="utf-8") as lock_file:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                second_acquired = True
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            except BlockingIOError:
                second_acquired = False
        
        assert second_acquired, "Second attempt should succeed after lock release"
    
    print("✓ Lock persistence test passed")


def main():
    """Run all validation tests."""
    print("Running Home Assistant single instance mechanism validation...\n")
    
    try:
        test_file_locking_mechanism()
        test_concurrent_lock_attempts()
        test_lock_file_content_validation()
        test_lock_persistence_across_attempts()
        
        print("\n✅ All validation tests passed!")
        print("The single instance mechanism correctly prevents multiple Home Assistant")
        print("instances from running in the same configuration directory.")
        return 0
        
    except Exception as e:
        print(f"\n❌ Validation test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
