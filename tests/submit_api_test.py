#!/usr/bin/env python3
"""Submit API workflow test for GEMORNA MCP server."""

import json
import time
import sys
from pathlib import Path

# Add src to path to import the server
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import mcp

class SubmitAPITestResults:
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

def test_submit_cds_generation():
    """Test CDS generation job submission and completion."""
    try:
        # Submit job
        submit_tool = mcp._tool_manager._tools["submit_cds_generation"]
        result = submit_tool.fn(
            protein_sequences=["MVSKGEELFTG", "MALKDWLKEQ"],
            job_name="test_cds_submit"
        )

        if result["status"] != "submitted":
            return False, f"Job submission failed: {result}"

        job_id = result["job_id"]
        print(f"  Submitted job with ID: {job_id}")

        # Check status immediately
        status_tool = mcp._tool_manager._tools["get_job_status"]
        status_result = status_tool.fn(job_id)

        if "job_id" not in status_result:
            return False, f"Status check failed: {status_result}"

        print(f"  Initial status: {status_result.get('status', 'unknown')}")

        # Wait for completion (with timeout)
        max_wait = 30  # seconds
        start_time = time.time()

        while time.time() - start_time < max_wait:
            status_result = status_tool.fn(job_id)
            status = status_result.get("status", "unknown")

            if status in ["completed", "failed"]:
                break

            time.sleep(1)

        # Get final result
        result_tool = mcp._tool_manager._tools["get_job_result"]
        final_result = result_tool.fn(job_id)

        print(f"  Final status: {status_result.get('status', 'unknown')}")
        print(f"  Result keys: {list(final_result.keys())}")

        if status_result.get("status") != "completed":
            return False, f"Job did not complete: {status_result}"
        if final_result.get("status") != "success":
            return False, f"Job result failed: {final_result}"
        return True, final_result

    except Exception as e:
        return False, str(e)

def test_submit_utr5_generation():
    """Test 5' UTR generation job submission."""
    try:
        submit_tool = mcp._tool_manager._tools["submit_utr5_generation"]
        result = submit_tool.fn(
            utr_length="short",
            num_variants=2,
            job_name="test_utr5_submit"
        )

        if result["status"] != "submitted":
            return False, f"Job submission failed: {result}"

        job_id = result["job_id"]
        print(f"  Submitted UTR5 job with ID: {job_id}")

        status_tool = mcp._tool_manager._tools["get_job_status"]
        result_tool = mcp._tool_manager._tools["get_job_result"]
        deadline = time.time() + 30
        while time.time() < deadline:
            status_result = status_tool.fn(job_id)
            if status_result.get("status") in {"completed", "failed", "cancelled"}:
                break
            time.sleep(1)
        if status_result.get("status") != "completed":
            return False, status_result
        final_result = result_tool.fn(job_id)
        return final_result.get("status") == "success", final_result

    except Exception as e:
        return False, str(e)

def test_submit_utr3_generation():
    """Test 3' UTR generation job submission."""
    try:
        submit_tool = mcp._tool_manager._tools["submit_utr3_generation"]
        result = submit_tool.fn(
            utr_length="medium",
            num_variants=1,
            job_name="test_utr3_submit"
        )

        if result["status"] != "submitted":
            return False, f"Job submission failed: {result}"

        job_id = result["job_id"]
        print(f"  Submitted UTR3 job with ID: {job_id}")

        status_tool = mcp._tool_manager._tools["get_job_status"]
        result_tool = mcp._tool_manager._tools["get_job_result"]
        deadline = time.time() + 30
        while time.time() < deadline:
            status_result = status_tool.fn(job_id)
            if status_result.get("status") in {"completed", "failed", "cancelled"}:
                break
            time.sleep(1)
        if status_result.get("status") != "completed":
            return False, status_result
        final_result = result_tool.fn(job_id)
        return final_result.get("status") == "success", final_result

    except Exception as e:
        return False, str(e)

def test_list_jobs():
    """Test job listing functionality."""
    try:
        list_tool = mcp._tool_manager._tools["list_jobs"]
        result = list_tool.fn()

        if result["status"] != "success":
            return False, f"List jobs failed: {result}"

        jobs = result.get("jobs", [])
        print(f"  Found {len(jobs)} jobs")

        if jobs:
            print(f"  Recent job: {jobs[0].get('job_name', 'unnamed')} - {jobs[0].get('status', 'unknown')}")

        return True, result

    except Exception as e:
        return False, str(e)

def test_cancel_job():
    """Test job cancellation (submit a job then cancel it)."""
    try:
        # Submit a job to cancel
        submit_tool = mcp._tool_manager._tools["submit_cds_generation"]
        result = submit_tool.fn(
            protein_sequences=["MVSK"],
            job_name="test_cancel_job"
        )

        if result["status"] != "submitted":
            return False, f"Job submission failed: {result}"

        job_id = result["job_id"]
        print(f"  Submitted job to cancel: {job_id}")

        # Cancel the job
        cancel_tool = mcp._tool_manager._tools["cancel_job"]
        cancel_result = cancel_tool.fn(job_id)

        print(f"  Cancel result: {cancel_result}")

        if cancel_result.get("status") != "success":
            return False, f"Cancel failed: {cancel_result}"

        # Check status after cancellation
        status_tool = mcp._tool_manager._tools["get_job_status"]
        status_result = status_tool.fn(job_id)

        print(f"  Status after cancel: {status_result.get('status', 'unknown')}")

        if status_result.get("status") != "cancelled":
            return False, f"Unexpected post-cancel status: {status_result}"
        return True, cancel_result

    except Exception as e:
        return False, str(e)

def run_submit_api_tests():
    """Run all submit API workflow tests."""
    results = SubmitAPITestResults()

    tests = [
        ("submit_cds_generation", test_submit_cds_generation),
        ("submit_utr5_generation", test_submit_utr5_generation),
        ("submit_utr3_generation", test_submit_utr3_generation),
        ("list_jobs", test_list_jobs),
        ("cancel_job", test_cancel_job)
    ]

    for test_name, test_func in tests:
        print(f"\nRunning {test_name}...")
        start_time = time.time()

        try:
            success, details = test_func()
            duration = time.time() - start_time

            status = "passed" if success else "failed"
            results.add_test(test_name, status, duration, {"details": details})

            print(f"  {status.upper()} ({duration:.2f}s)")
            if not success:
                print(f"    Error: {details}")

        except Exception as e:
            duration = time.time() - start_time
            results.add_test(test_name, "failed", duration, {"error": str(e)})
            print(f"  FAILED ({duration:.2f}s): {e}")

    summary = results.get_summary()

    print("\n" + "="*60)
    print("SUBMIT API WORKFLOW TEST SUMMARY")
    print("="*60)
    print(f"Total Tests: {summary['summary']['total_tests']}")
    print(f"Passed: {summary['summary']['passed']}")
    print(f"Failed: {summary['summary']['failed']}")
    print(f"Pass Rate: {summary['summary']['pass_rate']}")

    if summary["issues"]:
        print(f"\nFailed Tests: {', '.join(summary['issues'])}")

    # Save results
    results_file = Path(__file__).parent.parent / "reports" / "submit_api_test_results.json"
    results_file.parent.mkdir(exist_ok=True)
    with open(results_file, 'w') as f:
        json.dump(summary, f, indent=2)

    print(f"\nDetailed results saved to: {results_file}")

    return summary["summary"]["failed"] == 0

if __name__ == "__main__":
    success = run_submit_api_tests()
    sys.exit(0 if success else 1)
