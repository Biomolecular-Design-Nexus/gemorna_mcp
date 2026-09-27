#!/usr/bin/env python3
"""Batch processing test for GEMORNA MCP server."""

import json
import time
import sys
from pathlib import Path
import tempfile

# Add src to path to import the server
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import mcp

class BatchProcessingTestResults:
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

def test_batch_cds_generation():
    """Test batch CDS generation with multiple proteins."""
    try:
        # Create a test with multiple protein sequences
        proteins = [
            "MVSKGEELFTG",  # GFP fragment
            "MALKDWLKEQ",   # Random protein
            "MGLVPR",       # Short protein
            "MTEYKLVVVGAGGVGKSALTIQL",  # K-RAS fragment
            "MQIFVKTLTGK"   # Another test protein
        ]

        tool = mcp._tool_manager._tools["generate_cds_sequence"]

        start_time = time.time()
        results = []

        for i, protein in enumerate(proteins):
            print(f"  Processing protein {i+1}/{len(proteins)}: {protein[:10]}...")
            result = tool.fn(protein_seq=protein)

            if result["status"] != "success":
                return False, f"CDS generation failed for protein {i+1}: {result}"

            results.append(result)

        duration = time.time() - start_time
        avg_time = duration / len(proteins)

        print(f"  Processed {len(proteins)} proteins in {duration:.2f}s (avg: {avg_time:.2f}s each)")

        # Verify all results
        # Debug: Print what's actually in the results
        if results:
            print(f"  Debug - Result keys: {list(results[0].keys())}")

        # Verify all results
        for i, result in enumerate(results):
            # Check if results are nested under 'results' key
            actual_results = result.get('results', [result])
            if not actual_results:
                return False, f"No results found in result {i+1}"

            first_result = actual_results[0] if isinstance(actual_results, list) else actual_results

            if "generated_cds" not in first_result:
                return False, f"Missing CDS in result {i+1}, keys: {list(first_result.keys())}"
            if len(first_result["generated_cds"]) == 0:
                return False, f"Empty CDS in result {i+1}"

        return True, {
            "proteins_processed": len(proteins),
            "total_duration": duration,
            "avg_duration_per_protein": avg_time,
            "all_successful": True
        }

    except Exception as e:
        return False, str(e)

def test_batch_utr_generation():
    """Test batch UTR generation with different lengths."""
    try:
        utr5_tool = mcp._tool_manager._tools["generate_utr5_sequence"]
        utr3_tool = mcp._tool_manager._tools["generate_utr3_sequence"]

        lengths = ["short", "medium", "long"]
        results = {"5utr": [], "3utr": []}

        start_time = time.time()

        # Test 5' UTRs
        for length in lengths:
            print(f"  Generating 5' UTR: {length}")
            result = utr5_tool.fn(utr_length=length, num_variants=2)

            if result["status"] != "success":
                return False, f"5' UTR generation failed for {length}: {result}"

            results["5utr"].append(result)

        # Test 3' UTRs
        for length in lengths:
            print(f"  Generating 3' UTR: {length}")
            result = utr3_tool.fn(utr_length=length, num_variants=2)

            if result["status"] != "success":
                return False, f"3' UTR generation failed for {length}: {result}"

            results["3utr"].append(result)

        duration = time.time() - start_time
        total_utrs = len(lengths) * 2  # 5' and 3'

        print(f"  Generated {total_utrs} UTR types in {duration:.2f}s")

        return True, {
            "utr_types_generated": total_utrs,
            "total_duration": duration,
            "results": results
        }

    except Exception as e:
        return False, str(e)

def test_batch_utr_prediction():
    """Test batch UTR prediction with multiple sequences."""
    try:
        utr5_tool = mcp._tool_manager._tools["predict_utr5_properties"]
        utr3_tool = mcp._tool_manager._tools["predict_utr3_properties"]

        # Test sequences (RNA format with U instead of T)
        utr5_sequences = [
            "UACGUUUUGACCUUCGUUCAUUUUG",
            "GCCACCAUGGUGAGCAAGGGCGAG",
            "AAAGUGAGCAGGUUCUACGUUUUG"
        ]

        utr3_sequences = [
            "UGUCCCCGGGUUCUCCAACGGACUGG",
            "AUCUAGAUUCAGCCUUUGGGACUG",
            "GGGAAACCCUUUGCCCAAAGGGUU"
        ]

        start_time = time.time()
        results = {"5utr": [], "3utr": []}

        # Test 5' UTR predictions
        for i, sequence in enumerate(utr5_sequences):
            print(f"  Predicting 5' UTR {i+1}/{len(utr5_sequences)}")
            result = utr5_tool.fn(sequence=sequence)

            if result["status"] != "success":
                return False, f"5' UTR prediction failed for sequence {i+1}: {result}"

            results["5utr"].append(result)

        # Test 3' UTR predictions
        for i, sequence in enumerate(utr3_sequences):
            print(f"  Predicting 3' UTR {i+1}/{len(utr3_sequences)}")
            result = utr3_tool.fn(sequence=sequence)

            if result["status"] != "success":
                return False, f"3' UTR prediction failed for sequence {i+1}: {result}"

            results["3utr"].append(result)

        duration = time.time() - start_time
        total_predictions = len(utr5_sequences) + len(utr3_sequences)

        print(f"  Made {total_predictions} predictions in {duration:.2f}s")

        return True, {
            "predictions_made": total_predictions,
            "total_duration": duration,
            "avg_duration_per_prediction": duration / total_predictions
        }

    except Exception as e:
        return False, str(e)

def test_concurrent_job_submission():
    """Test submitting multiple jobs concurrently."""
    try:
        submit_tools = {
            "cds": mcp._tool_manager._tools["submit_cds_generation"],
            "utr5": mcp._tool_manager._tools["submit_utr5_generation"],
            "utr3": mcp._tool_manager._tools["submit_utr3_generation"]
        }

        start_time = time.time()
        submitted_jobs = []

        # Submit multiple jobs
        job_configs = [
            ("cds", {"protein_sequences": ["MVSKGEELFTG"], "job_name": "batch_cds_1"}),
            ("utr5", {"utr_length": "short", "num_variants": 1, "job_name": "batch_utr5_1"}),
            ("utr3", {"utr_length": "medium", "num_variants": 1, "job_name": "batch_utr3_1"}),
            ("cds", {"protein_sequences": ["MALKDWLKEQ"], "job_name": "batch_cds_2"}),
            ("utr5", {"utr_length": "long", "num_variants": 1, "job_name": "batch_utr5_2"})
        ]

        for job_type, config in job_configs:
            print(f"  Submitting {job_type} job: {config['job_name']}")
            result = submit_tools[job_type].fn(**config)

            if result["status"] != "submitted":
                return False, f"Job submission failed for {config['job_name']}: {result}"

            submitted_jobs.append({
                "job_id": result["job_id"],
                "job_name": config["job_name"],
                "job_type": job_type
            })

        submission_duration = time.time() - start_time

        # Check that all jobs were submitted
        list_tool = mcp._tool_manager._tools["list_jobs"]
        jobs_list = list_tool.fn()

        if jobs_list["status"] != "success":
            return False, f"Failed to list jobs: {jobs_list}"

        total_jobs = len(jobs_list["jobs"])

        print(f"  Submitted {len(submitted_jobs)} jobs in {submission_duration:.2f}s")
        print(f"  Total jobs in system: {total_jobs}")

        return True, {
            "jobs_submitted": len(submitted_jobs),
            "submission_duration": submission_duration,
            "total_jobs_in_system": total_jobs,
            "submitted_job_ids": [job["job_id"] for job in submitted_jobs]
        }

    except Exception as e:
        return False, str(e)

def test_sequence_validation_batch():
    """Test batch sequence validation with different types."""
    try:
        validate_tool = mcp._tool_manager._tools["validate_sequence_format"]

        test_cases = [
            ("ATCGATCGATCG", "dna", True),
            ("AUCGAUCGAUCG", "rna", True),
            ("MVSKGEELFTG", "protein", True),
            ("ATCXYZ", "dna", False),
            ("AUCZYX", "rna", False),
            ("MVSKZ", "protein", False),
            ("", "dna", False),
            ("12345", "protein", False)
        ]

        start_time = time.time()
        results = []

        for i, (sequence, seq_type, expected_valid) in enumerate(test_cases):
            print(f"  Validating sequence {i+1}/{len(test_cases)}: {seq_type}")
            result = validate_tool.fn(sequence, seq_type)

            if result["status"] != "success":
                return False, f"Validation failed for test case {i+1}: {result}"

            actual_valid = result["valid"]
            if actual_valid != expected_valid:
                return False, f"Validation mismatch for test case {i+1}: expected {expected_valid}, got {actual_valid}"

            results.append(result)

        duration = time.time() - start_time

        print(f"  Validated {len(test_cases)} sequences in {duration:.2f}s")

        return True, {
            "sequences_validated": len(test_cases),
            "total_duration": duration,
            "all_validations_correct": True
        }

    except Exception as e:
        return False, str(e)

def run_batch_processing_tests():
    """Run all batch processing tests."""
    results = BatchProcessingTestResults()

    tests = [
        ("batch_cds_generation", test_batch_cds_generation),
        ("batch_utr_generation", test_batch_utr_generation),
        ("batch_utr_prediction", test_batch_utr_prediction),
        ("concurrent_job_submission", test_concurrent_job_submission),
        ("sequence_validation_batch", test_sequence_validation_batch)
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

    print("\n" + "="*70)
    print("BATCH PROCESSING TEST SUMMARY")
    print("="*70)
    print(f"Total Tests: {summary['summary']['total_tests']}")
    print(f"Passed: {summary['summary']['passed']}")
    print(f"Failed: {summary['summary']['failed']}")
    print(f"Pass Rate: {summary['summary']['pass_rate']}")

    if summary["issues"]:
        print(f"\nFailed Tests: {', '.join(summary['issues'])}")

    # Save results
    results_file = Path(__file__).parent.parent / "reports" / "batch_processing_test_results.json"
    results_file.parent.mkdir(exist_ok=True)
    with open(results_file, 'w') as f:
        json.dump(summary, f, indent=2)

    print(f"\nDetailed results saved to: {results_file}")

    return summary["summary"]["failed"] == 0

if __name__ == "__main__":
    success = run_batch_processing_tests()
    sys.exit(0 if success else 1)