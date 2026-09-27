#!/usr/bin/env python3
"""Integration test script for GEMORNA MCP server."""

import json
import time
import sys
from pathlib import Path

# Add src to path to import the server
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import mcp

class TestResults:
    def __init__(self):
        self.results = {
            "test_date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "tests": {},
            "summary": {},
            "issues": []
        }

    def add_test(self, test_name: str, status: str, duration: float = None, details: dict = None):
        self.results["tests"][test_name] = {
            "status": status,
            "duration": duration,
            "details": details or {}
        }
        if status == "failed":
            self.results["issues"].append(test_name)

    def get_summary(self):
        total = len(self.results["tests"])
        passed = sum(1 for t in self.results["tests"].values() if t["status"] == "passed")
        failed = total - passed

        self.results["summary"] = {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A"
        }
        return self.results

def test_tool_listing():
    """Test that tools are properly registered."""
    try:
        tools = mcp._tool_manager._tools
        return len(tools) >= 10  # We expect at least 10 tools
    except Exception as e:
        print(f"Tool listing failed: {e}")
        return False

def test_validate_sequence():
    """Test sequence validation tool."""
    try:
        # Get the tool function
        tool = mcp._tool_manager._tools["validate_sequence_format"]

        # Test valid DNA
        result = tool.fn("ATCGATCG", "dna")
        if result["status"] != "success" or not result["valid"]:
            return False

        # Test invalid sequence
        result = tool.fn("ATCXYZ", "dna")
        if result["status"] != "success" or result["valid"]:
            return False

        return True
    except Exception as e:
        print(f"Sequence validation failed: {e}")
        return False

def test_get_info():
    """Test getting GEMORNA info."""
    try:
        tool = mcp._tool_manager._tools["get_gemorna_info"]
        result = tool.fn()
        return result["status"] == "success" and "capabilities" in result
    except Exception as e:
        print(f"Get info failed: {e}")
        return False

def test_cds_generation():
    """Test CDS generation with a simple protein."""
    try:
        tool = mcp._tool_manager._tools["generate_cds_sequence"]
        protein = "MVSKGEELFTG"  # Short protein for quick test
        result = tool.fn(protein_seq=protein)
        return result["status"] == "success"
    except Exception as e:
        print(f"CDS generation failed: {e}")
        return False

def test_utr5_generation():
    """Test 5' UTR generation."""
    try:
        tool = mcp._tool_manager._tools["generate_utr5_sequence"]
        result = tool.fn(utr_length="short", num_variants=1)
        return result["status"] == "success"
    except Exception as e:
        print(f"5' UTR generation failed: {e}")
        return False

def test_utr3_generation():
    """Test 3' UTR generation."""
    try:
        tool = mcp._tool_manager._tools["generate_utr3_sequence"]
        result = tool.fn(utr_length="short", num_variants=1)
        return result["status"] == "success"
    except Exception as e:
        print(f"3' UTR generation failed: {e}")
        return False

def test_utr5_prediction():
    """Test 5' UTR prediction."""
    try:
        tool = mcp._tool_manager._tools["predict_utr5_properties"]
        sequence = "UACGUUUUGACCUUCGUUCAUUUUG"  # RNA sequence with U instead of T
        result = tool.fn(sequence=sequence)
        return result["status"] == "success"
    except Exception as e:
        print(f"5' UTR prediction failed: {e}")
        return False

def test_utr3_prediction():
    """Test 3' UTR prediction."""
    try:
        tool = mcp._tool_manager._tools["predict_utr3_properties"]
        sequence = "UGUCCCCGGGUUCUCCAACGGACUGG"  # RNA sequence with U instead of T
        result = tool.fn(sequence=sequence)
        return result["status"] == "success"
    except Exception as e:
        print(f"3' UTR prediction failed: {e}")
        return False

def test_submit_api():
    """Test job submission API."""
    try:
        # Submit a job
        submit_tool = mcp._tool_manager._tools["submit_cds_generation"]
        result = submit_tool.fn(
            protein_sequences=["MVSK"],
            job_name="test_submit"
        )

        if result["status"] != "submitted":
            return False

        job_id = result["job_id"]

        # Check status
        status_tool = mcp._tool_manager._tools["get_job_status"]
        status_result = status_tool.fn(job_id)
        if "job_id" not in status_result:
            return False

        # List jobs
        list_tool = mcp._tool_manager._tools["list_jobs"]
        jobs_result = list_tool.fn()
        if jobs_result["status"] != "success":
            return False

        return True
    except Exception as e:
        print(f"Submit API test failed: {e}")
        return False

def run_all_tests():
    """Run all integration tests."""
    results = TestResults()

    tests = [
        ("tool_listing", test_tool_listing),
        ("validate_sequence", test_validate_sequence),
        ("get_info", test_get_info),
        ("cds_generation", test_cds_generation),
        ("utr5_generation", test_utr5_generation),
        ("utr3_generation", test_utr3_generation),
        ("utr5_prediction", test_utr5_prediction),
        ("utr3_prediction", test_utr3_prediction),
        ("submit_api", test_submit_api)
    ]

    for test_name, test_func in tests:
        print(f"Running {test_name}...")
        start_time = time.time()

        try:
            success = test_func()
            duration = time.time() - start_time

            status = "passed" if success else "failed"
            results.add_test(test_name, status, duration)

            print(f"  {status.upper()} ({duration:.2f}s)")

        except Exception as e:
            duration = time.time() - start_time
            results.add_test(test_name, "failed", duration, {"error": str(e)})
            print(f"  FAILED ({duration:.2f}s): {e}")

    summary = results.get_summary()

    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    print(f"Total Tests: {summary['summary']['total_tests']}")
    print(f"Passed: {summary['summary']['passed']}")
    print(f"Failed: {summary['summary']['failed']}")
    print(f"Pass Rate: {summary['summary']['pass_rate']}")

    if summary["issues"]:
        print(f"\nFailed Tests: {', '.join(summary['issues'])}")

    # Save results
    results_file = Path(__file__).parent.parent / "reports" / "integration_test_results.json"
    results_file.parent.mkdir(exist_ok=True)
    with open(results_file, 'w') as f:
        json.dump(summary, f, indent=2)

    print(f"\nDetailed results saved to: {results_file}")

    return summary["summary"]["failed"] == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)