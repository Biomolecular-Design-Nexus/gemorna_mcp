#!/usr/bin/env python3
"""Real-world scenarios test for GEMORNA MCP server."""

import json
import time
import sys
from pathlib import Path
import tempfile

# Add src to path to import the server
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import mcp

class RealWorldTestResults:
    def __init__(self):
        self.results = {
            "test_date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "scenarios": {},
            "summary": {},
            "issues": []
        }

    def add_scenario(self, scenario_name: str, status: str, duration: float = None, details: dict = None):
        self.results["scenarios"][scenario_name] = {
            "status": status,
            "duration": duration,
            "details": details or {}
        }
        if status == "failed":
            self.results["issues"].append(scenario_name)

    def get_summary(self):
        total = len(self.results["scenarios"])
        passed = sum(1 for t in self.results["scenarios"].values() if t["status"] == "passed")
        failed = total - passed

        self.results["summary"] = {
            "total_scenarios": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A"
        }
        return self.results

def scenario_mrna_design_pipeline():
    """
    Scenario: Complete mRNA design for therapeutic protein
    Real-world use case: Design optimized mRNA for vaccine or therapeutic protein production
    """
    try:
        print("  === Complete mRNA Design Pipeline ===")

        # Step 1: Design CDS for a therapeutic protein (e.g., spike protein fragment)
        target_protein = "MFVFLVLLPLVSSQCVNLTTRTQLPPAYTNSFTRGVYYPDKVFRSSVLHSTQDLFLPFFS"
        print(f"  Step 1: Generating CDS for therapeutic protein ({len(target_protein)} AA)")

        cds_tool = mcp._tool_manager._tools["generate_cds_sequence"]
        cds_result = cds_tool.fn(protein_seq=target_protein)

        if cds_result["status"] != "success":
            return False, f"CDS generation failed: {cds_result}"

        cds_sequence = cds_result["results"][0]["generated_cds"]
        print(f"    Generated CDS length: {len(cds_sequence)} bp")

        # Step 2: Design 5' UTR for high translation efficiency
        print("  Step 2: Generating optimized 5' UTR")

        utr5_tool = mcp._tool_manager._tools["generate_utr5_sequence"]
        utr5_result = utr5_tool.fn(utr_length="medium", num_variants=3)

        if utr5_result["status"] != "success":
            return False, f"5' UTR generation failed: {utr5_result}"

        # Select best 5' UTR
        best_5utr = utr5_result["results"][0]["generated_5utr"]
        print(f"    Generated 5' UTR length: {len(best_5utr)} bp")

        # Step 3: Predict 5' UTR properties to validate
        print("  Step 3: Validating 5' UTR properties")

        # Convert to RNA for prediction
        utr5_rna = best_5utr.replace('T', 'U')
        utr5_pred_tool = mcp._tool_manager._tools["predict_utr5_properties"]
        utr5_pred_result = utr5_pred_tool.fn(sequence=utr5_rna)

        if utr5_pred_result["status"] != "success":
            return False, f"5' UTR prediction failed: {utr5_pred_result}"

        translation_efficiency = utr5_pred_result["results"][0]["translation_efficiency"]
        print(f"    Predicted translation efficiency: {translation_efficiency}")

        # Step 4: Design 3' UTR for mRNA stability
        print("  Step 4: Generating stabilizing 3' UTR")

        utr3_tool = mcp._tool_manager._tools["generate_utr3_sequence"]
        utr3_result = utr3_tool.fn(utr_length="long", num_variants=2)

        if utr3_result["status"] != "success":
            return False, f"3' UTR generation failed: {utr3_result}"

        best_3utr = utr3_result["results"][0]["generated_3utr"]
        print(f"    Generated 3' UTR length: {len(best_3utr)} bp")

        # Step 5: Predict 3' UTR properties
        print("  Step 5: Validating 3' UTR properties")

        utr3_rna = best_3utr.replace('T', 'U')
        utr3_pred_tool = mcp._tool_manager._tools["predict_utr3_properties"]
        utr3_pred_result = utr3_pred_tool.fn(sequence=utr3_rna)

        if utr3_pred_result["status"] != "success":
            return False, f"3' UTR prediction failed: {utr3_pred_result}"

        mrna_stability = utr3_pred_result["results"][0]["mrna_half_life"]
        print(f"    Predicted mRNA stability: {mrna_stability}")

        # Step 6: Assemble complete mRNA construct
        complete_mrna = best_5utr + cds_sequence + best_3utr
        print(f"  Step 6: Complete mRNA construct assembled")
        print(f"    Total mRNA length: {len(complete_mrna)} bp")
        print(f"    5' UTR: {len(best_5utr)} bp | CDS: {len(cds_sequence)} bp | 3' UTR: {len(best_3utr)} bp")

        return True, {
            "protein_length": len(target_protein),
            "cds_length": len(cds_sequence),
            "utr5_length": len(best_5utr),
            "utr3_length": len(best_3utr),
            "total_mrna_length": len(complete_mrna),
            "translation_efficiency": translation_efficiency,
            "mrna_stability": mrna_stability,
            "complete_construct": complete_mrna
        }

    except Exception as e:
        return False, str(e)

def scenario_vaccine_optimization():
    """
    Scenario: Multi-protein vaccine optimization
    Real-world use case: Optimize multiple antigens for multi-target vaccine
    """
    try:
        print("  === Multi-Protein Vaccine Optimization ===")

        # Multiple vaccine target proteins
        vaccine_targets = [
            ("Antigen1", "MFVFLVLLPLVSSQCV"),  # Short antigen 1
            ("Antigen2", "MVSKGEELFTGVVPILVELD"),  # Short antigen 2
            ("Antigen3", "MALWMRLLPLLALLALWGPDPAAA")  # Short antigen 3
        ]

        optimized_constructs = []

        for i, (name, protein) in enumerate(vaccine_targets):
            print(f"  Processing antigen {i+1}/3: {name}")

            # Generate CDS
            cds_tool = mcp._tool_manager._tools["generate_cds_sequence"]
            cds_result = cds_tool.fn(protein_seq=protein)

            if cds_result["status"] != "success":
                return False, f"CDS generation failed for {name}: {cds_result}"

            # Generate UTRs
            utr5_tool = mcp._tool_manager._tools["generate_utr5_sequence"]
            utr5_result = utr5_tool.fn(utr_length="short", num_variants=1)

            if utr5_result["status"] != "success":
                return False, f"5' UTR generation failed for {name}: {utr5_result}"

            utr3_tool = mcp._tool_manager._tools["generate_utr3_sequence"]
            utr3_result = utr3_tool.fn(utr_length="medium", num_variants=1)

            if utr3_result["status"] != "success":
                return False, f"3' UTR generation failed for {name}: {utr3_result}"

            # Assemble construct
            cds = cds_result["results"][0]["generated_cds"]
            utr5 = utr5_result["results"][0]["generated_5utr"]
            utr3 = utr3_result["results"][0]["generated_3utr"]

            construct = {
                "name": name,
                "protein_seq": protein,
                "cds": cds,
                "utr5": utr5,
                "utr3": utr3,
                "complete_construct": utr5 + cds + utr3,
                "lengths": {
                    "protein": len(protein),
                    "cds": len(cds),
                    "utr5": len(utr5),
                    "utr3": len(utr3),
                    "total": len(utr5 + cds + utr3)
                }
            }

            optimized_constructs.append(construct)
            print(f"    Optimized {name}: {construct['lengths']['total']} bp total")

        # Summary statistics
        total_length = sum(c["lengths"]["total"] for c in optimized_constructs)
        avg_length = total_length / len(optimized_constructs)

        print(f"  Vaccine optimization complete:")
        print(f"    Total constructs: {len(optimized_constructs)}")
        print(f"    Total sequence length: {total_length} bp")
        print(f"    Average construct length: {avg_length:.1f} bp")

        return True, {
            "num_antigens": len(vaccine_targets),
            "constructs": optimized_constructs,
            "total_length": total_length,
            "avg_length": avg_length
        }

    except Exception as e:
        return False, str(e)

def scenario_research_workflow():
    """
    Scenario: Research lab UTR analysis workflow
    Real-world use case: Compare UTR variants for research publication
    """
    try:
        print("  === Research UTR Analysis Workflow ===")

        # Research question: How do different UTR lengths affect predicted properties?
        print("  Research question: UTR length optimization study")

        # Test different 5' UTR lengths
        utr5_variants = ["short", "medium", "long"]
        utr5_analysis = []

        print("  Part 1: 5' UTR length comparison")
        for length in utr5_variants:
            print(f"    Testing {length} 5' UTR...")

            # Generate UTR
            gen_tool = mcp._tool_manager._tools["generate_utr5_sequence"]
            gen_result = gen_tool.fn(utr_length=length, num_variants=1)

            if gen_result["status"] != "success":
                return False, f"5' UTR generation failed for {length}: {gen_result}"

            sequence = gen_result["results"][0]["generated_5utr"]

            # Predict properties
            pred_tool = mcp._tool_manager._tools["predict_utr5_properties"]
            # Convert to RNA
            rna_seq = sequence.replace('T', 'U')
            pred_result = pred_tool.fn(sequence=rna_seq)

            if pred_result["status"] != "success":
                return False, f"5' UTR prediction failed for {length}: {pred_result}"

            # Access nested prediction results
            prediction_data = pred_result.get("results", [pred_result])[0]

            analysis = {
                "length_type": length,
                "sequence": sequence,
                "length": len(sequence),
                "gc_content": gen_result["results"][0]["gc_content"],
                "prediction_score": prediction_data.get("prediction_score", 0.0),
                "translation_efficiency": prediction_data.get("translation_efficiency", 0.0),
                "stability_score": prediction_data.get("stability_score", 0.0)
            }

            utr5_analysis.append(analysis)
            print(f"      Length: {analysis['length']} bp, Score: {analysis['prediction_score']:.3f}")

        # Test different 3' UTR lengths
        utr3_variants = ["short", "medium", "long"]
        utr3_analysis = []

        print("  Part 2: 3' UTR length comparison")
        for length in utr3_variants:
            print(f"    Testing {length} 3' UTR...")

            # Generate UTR
            gen_tool = mcp._tool_manager._tools["generate_utr3_sequence"]
            gen_result = gen_tool.fn(utr_length=length, num_variants=1)

            if gen_result["status"] != "success":
                return False, f"3' UTR generation failed for {length}: {gen_result}"

            sequence = gen_result["results"][0]["generated_3utr"]

            # Predict properties
            pred_tool = mcp._tool_manager._tools["predict_utr3_properties"]
            rna_seq = sequence.replace('T', 'U')
            pred_result = pred_tool.fn(sequence=rna_seq)

            if pred_result["status"] != "success":
                return False, f"3' UTR prediction failed for {length}: {pred_result}"

            # Access nested prediction results
            prediction_data = pred_result.get("results", [pred_result])[0]

            analysis = {
                "length_type": length,
                "sequence": sequence,
                "length": len(sequence),
                "gc_content": gen_result["results"][0]["gc_content"],
                "prediction_score": prediction_data.get("prediction_score", 0.0),
                "stability_score": prediction_data.get("stability_score", 0.0),
                "mrna_half_life": prediction_data.get("mrna_half_life", 0.0)  # Use lowercase key
            }

            utr3_analysis.append(analysis)
            print(f"      Length: {analysis['length']} bp, Score: {analysis['prediction_score']:.3f}")

        # Analysis summary
        print("  Part 3: Comparative analysis")
        best_5utr = max(utr5_analysis, key=lambda x: x["prediction_score"])
        best_3utr = max(utr3_analysis, key=lambda x: x["prediction_score"])

        print(f"    Best 5' UTR: {best_5utr['length_type']} (score: {best_5utr['prediction_score']:.3f})")
        print(f"    Best 3' UTR: {best_3utr['length_type']} (score: {best_3utr['prediction_score']:.3f})")

        return True, {
            "utr5_analysis": utr5_analysis,
            "utr3_analysis": utr3_analysis,
            "best_5utr": best_5utr,
            "best_3utr": best_3utr,
            "total_variants_tested": len(utr5_variants) + len(utr3_variants)
        }

    except Exception as e:
        return False, str(e)

def scenario_high_throughput_screening():
    """
    Scenario: High-throughput sequence validation and screening
    Real-world use case: Process large batch of sequences for quality control
    """
    try:
        print("  === High-Throughput Sequence Screening ===")

        # Simulate a batch of sequences from different sources
        test_sequences = [
            ("DNA_Sample_001", "ATCGATCGATCGATCGATCG", "dna"),
            ("DNA_Sample_002", "GGCCTTAAGCGCGCGCGCGC", "dna"),
            ("RNA_Sample_001", "AUCGAUCGAUCGAUCGAUCG", "rna"),
            ("RNA_Sample_002", "GGGAAACCCUUUGCCCAAAG", "rna"),
            ("Protein_001", "MVSKGEELFTGVVPILVELD", "protein"),
            ("Protein_002", "MALWMRLLPLLALLALWGPD", "protein"),
            ("Invalid_DNA", "ATCGXYZ", "dna"),  # Should fail
            ("Invalid_RNA", "AUCGZYX", "rna"),  # Should fail
            ("Invalid_Protein", "MVSKZ", "protein"),  # Should fail
            ("Empty_Seq", "", "dna")  # Should fail
        ]

        print(f"  Processing {len(test_sequences)} sequences for validation...")

        validation_tool = mcp._tool_manager._tools["validate_sequence_format"]

        results = []
        valid_count = 0
        invalid_count = 0

        for i, (sample_id, sequence, seq_type) in enumerate(test_sequences):
            print(f"    Validating {sample_id} ({seq_type})")

            result = validation_tool.fn(sequence, seq_type)

            if result["status"] != "success":
                return False, f"Validation tool failed for {sample_id}: {result}"

            is_valid = result["valid"]
            if is_valid:
                valid_count += 1
            else:
                invalid_count += 1

            validation_result = {
                "sample_id": sample_id,
                "sequence": sequence,
                "type": seq_type,
                "valid": is_valid,
                "length": len(sequence),
                "error": result.get("error", None)
            }

            results.append(validation_result)

            status = "PASS" if is_valid else "FAIL"
            print(f"      {status} - Length: {len(sequence)}")

        # Generate summary report
        pass_rate = (valid_count / len(test_sequences)) * 100

        print(f"  Screening complete:")
        print(f"    Total samples: {len(test_sequences)}")
        print(f"    Valid: {valid_count}")
        print(f"    Invalid: {invalid_count}")
        print(f"    Pass rate: {pass_rate:.1f}%")

        # Expected: 6 valid (first 6), 4 invalid (last 4)
        expected_valid = 6
        if valid_count == expected_valid:
            screening_success = True
        else:
            screening_success = False

        return screening_success, {
            "total_samples": len(test_sequences),
            "valid_count": valid_count,
            "invalid_count": invalid_count,
            "pass_rate": pass_rate,
            "expected_valid": expected_valid,
            "validation_correct": valid_count == expected_valid,
            "results": results
        }

    except Exception as e:
        return False, str(e)

def scenario_background_job_workflow():
    """
    Scenario: Background processing for large datasets
    Real-world use case: Submit long-running jobs and monitor progress
    """
    try:
        print("  === Background Job Processing Workflow ===")

        # Simulate researcher submitting multiple background jobs
        job_configs = [
            ("Large CDS batch", "submit_cds_generation", {
                "protein_sequences": ["MVSKGEELFTG", "MALKDWLKEQ", "MGLVPR"],
                "job_name": "research_cds_batch_1"
            }),
            ("UTR5 optimization", "submit_utr5_generation", {
                "utr_length": "medium",
                "num_variants": 5,
                "job_name": "utr5_optimization_study"
            }),
            ("UTR3 variants", "submit_utr3_generation", {
                "utr_length": "long",
                "num_variants": 3,
                "job_name": "utr3_stability_test"
            })
        ]

        submitted_jobs = []

        # Submit all jobs
        print(f"  Submitting {len(job_configs)} background jobs...")

        for job_desc, tool_name, params in job_configs:
            print(f"    Submitting: {job_desc}")

            submit_tool = mcp._tool_manager._tools[tool_name]
            result = submit_tool.fn(**params)

            if result["status"] != "submitted":
                return False, f"Job submission failed for {job_desc}: {result}"

            job_info = {
                "description": job_desc,
                "job_id": result["job_id"],
                "tool": tool_name,
                "params": params
            }
            submitted_jobs.append(job_info)

            print(f"      Job ID: {result['job_id']}")

        # Check job status
        print("  Monitoring job progress...")

        status_tool = mcp._tool_manager._tools["get_job_status"]

        for job in submitted_jobs:
            status_result = status_tool.fn(job["job_id"])

            if "job_id" not in status_result:
                return False, f"Status check failed for {job['description']}: {status_result}"

            job["status"] = status_result.get("status", "unknown")
            print(f"    {job['description']}: {job['status']}")

        # List all jobs to verify they're in the system
        list_tool = mcp._tool_manager._tools["list_jobs"]
        list_result = list_tool.fn()

        if list_result["status"] != "success":
            return False, f"List jobs failed: {list_result}"

        total_jobs_in_system = len(list_result["jobs"])

        print(f"  Workflow complete:")
        print(f"    Jobs submitted: {len(submitted_jobs)}")
        print(f"    Total jobs in system: {total_jobs_in_system}")

        return True, {
            "jobs_submitted": len(submitted_jobs),
            "submitted_job_details": submitted_jobs,
            "total_jobs_in_system": total_jobs_in_system
        }

    except Exception as e:
        return False, str(e)

def run_real_world_scenarios():
    """Run all real-world scenario tests."""
    results = RealWorldTestResults()

    scenarios = [
        ("mrna_design_pipeline", scenario_mrna_design_pipeline),
        ("vaccine_optimization", scenario_vaccine_optimization),
        ("research_workflow", scenario_research_workflow),
        ("high_throughput_screening", scenario_high_throughput_screening),
        ("background_job_workflow", scenario_background_job_workflow)
    ]

    total_start_time = time.time()

    for scenario_name, scenario_func in scenarios:
        print(f"\n{'='*80}")
        print(f"SCENARIO: {scenario_name.upper()}")
        print(f"{'='*80}")

        start_time = time.time()

        try:
            success, details = scenario_func()
            duration = time.time() - start_time

            status = "passed" if success else "failed"
            results.add_scenario(scenario_name, status, duration, {"details": details})

            print(f"\n  SCENARIO {status.upper()} ({duration:.2f}s)")
            if not success:
                print(f"  Error: {details}")

        except Exception as e:
            duration = time.time() - start_time
            results.add_scenario(scenario_name, "failed", duration, {"error": str(e)})
            print(f"\n  SCENARIO FAILED ({duration:.2f}s): {e}")

    total_duration = time.time() - total_start_time
    summary = results.get_summary()

    print("\n" + "="*100)
    print("REAL-WORLD SCENARIOS TEST SUMMARY")
    print("="*100)
    print(f"Total Scenarios: {summary['summary']['total_scenarios']}")
    print(f"Passed: {summary['summary']['passed']}")
    print(f"Failed: {summary['summary']['failed']}")
    print(f"Pass Rate: {summary['summary']['pass_rate']}")
    print(f"Total Duration: {total_duration:.2f}s")

    if summary["issues"]:
        print(f"\nFailed Scenarios: {', '.join(summary['issues'])}")

    # Save results
    results_file = Path(__file__).parent.parent / "reports" / "real_world_scenarios_test_results.json"
    results_file.parent.mkdir(exist_ok=True)
    with open(results_file, 'w') as f:
        json.dump(summary, f, indent=2)

    print(f"\nDetailed results saved to: {results_file}")

    return summary["summary"]["failed"] == 0

if __name__ == "__main__":
    success = run_real_world_scenarios()
    sys.exit(0 if success else 1)