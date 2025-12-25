#!/usr/bin/env python3
"""Simple test script for GEMORNA MCP server."""

import subprocess
import json
import sys
from pathlib import Path


def test_server_start():
    """Test that the server starts without errors."""
    try:
        # Test server startup
        result = subprocess.run(
            ["mamba", "run", "-p", "env", "python", "src/server.py", "--help"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            print("✅ Server starts successfully")
            return True
        else:
            print(f"❌ Server failed to start: {result.stderr}")
            return False

    except subprocess.TimeoutExpired:
        print("❌ Server startup timeout")
        return False
    except Exception as e:
        print(f"❌ Server test failed: {e}")
        return False


def test_imports():
    """Test that all required modules can be imported."""
    sys.path.insert(0, str(Path(__file__).parent / "src"))

    try:
        # Test imports
        from jobs.manager import job_manager
        from utils import validate_sequence, get_script_path
        print("✅ All imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False


def test_validation():
    """Test sequence validation functions."""
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    from utils import validate_sequence

    try:
        # Test DNA validation
        assert validate_sequence("ATCG", "dna") == True
        assert validate_sequence("ATCGX", "dna") == False

        # Test RNA validation
        assert validate_sequence("AUCG", "rna") == True
        assert validate_sequence("ATCG", "rna") == False

        # Test protein validation
        assert validate_sequence("MVSKGEEL", "protein") == True
        assert validate_sequence("MVSKGEELX", "protein") == False

        print("✅ Sequence validation works correctly")
        return True
    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        return False


def test_job_manager():
    """Test job manager basic functionality."""
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    from jobs.manager import job_manager

    try:
        # Test job listing (should work even with no jobs)
        result = job_manager.list_jobs()
        assert result["status"] == "success"
        assert "jobs" in result

        print("✅ Job manager basic functionality works")
        return True
    except Exception as e:
        print(f"❌ Job manager test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🧪 Testing GEMORNA MCP Server")
    print("=" * 50)

    tests = [
        ("Server Startup", test_server_start),
        ("Module Imports", test_imports),
        ("Sequence Validation", test_validation),
        ("Job Manager", test_job_manager)
    ]

    passed = 0
    total = len(tests)

    for name, test_func in tests:
        print(f"\\nRunning {name} test...")
        if test_func():
            passed += 1

    print("\\n" + "=" * 50)
    print(f"Test Results: {passed}/{total} passed")

    if passed == total:
        print("🎉 All tests passed! MCP server is ready to use.")
        return 0
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())