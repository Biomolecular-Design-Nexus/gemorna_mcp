"""MCP Server for GEMORNA

Provides both synchronous and asynchronous (submit) APIs for all GEMORNA tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List
import sys
import json

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager
from utils import get_script_path, validate_sequence, format_error_response
from loguru import logger

# Create MCP server
mcp = FastMCP("GEMORNA")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations < 3 seconds)
# ==============================================================================

@mcp.tool()
def generate_cds_sequence(
    protein_seq: str,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    device: str = "auto"
) -> dict:
    """
    Generate coding sequences (CDS) from protein sequences using GEMORNA.

    Fast operation suitable for single protein sequences (~2.5s).
    For batch processing multiple proteins, use submit_cds_generation.

    Args:
        protein_seq: Protein sequence string (e.g., "MVSKGEELFTG...")
        input_file: Path to file with protein sequences (alternative to protein_seq)
        output_file: Optional path to save output FASTA file
        device: Computing device ("auto", "cuda", or "cpu")

    Returns:
        Dictionary with generated CDS results and metadata

    Example:
        generate_cds_sequence(protein_seq="MVSKGEELFTG", output_file="output.fasta")
    """
    from cds_generation import run_cds_generation

    try:
        # Validate input
        if not protein_seq and not input_file:
            return {"status": "error", "error": "Either protein_seq or input_file is required"}

        if protein_seq and not validate_sequence(protein_seq, "protein"):
            return {"status": "error", "error": "Invalid protein sequence"}

        result = run_cds_generation(
            input_file=input_file,
            protein_seq=protein_seq,
            output_file=output_file,
            config={"device": device}
        )
        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"CDS generation failed: {e}")
        return format_error_response(e)

@mcp.tool()
def generate_utr5_sequence(
    utr_length: str = "medium",
    num_variants: int = 1,
    output_file: Optional[str] = None,
    device: str = "auto"
) -> dict:
    """
    Generate 5' UTR sequences using GEMORNA.

    Fast operation suitable for generating UTR variants (~1.8s).
    For batch processing, use submit_utr5_generation.

    Args:
        utr_length: Length category ("short", "medium", or "long")
        num_variants: Number of sequence variants to generate
        output_file: Optional path to save output FASTA file
        device: Computing device ("auto", "cuda", or "cpu")

    Returns:
        Dictionary with generated 5' UTR sequences and metadata

    Example:
        generate_utr5_sequence(utr_length="long", num_variants=3)
    """
    from utr5_generation import run_utr5_generation

    try:
        if utr_length not in ["short", "medium", "long"]:
            return {"status": "error", "error": "utr_length must be 'short', 'medium', or 'long'"}

        result = run_utr5_generation(
            utr_length=utr_length,
            num_variants=num_variants,
            output_file=output_file,
            config={"device": device}
        )
        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"5' UTR generation failed: {e}")
        return format_error_response(e)

@mcp.tool()
def generate_utr3_sequence(
    utr_length: str = "medium",
    num_variants: int = 1,
    output_file: Optional[str] = None,
    device: str = "auto"
) -> dict:
    """
    Generate 3' UTR sequences using GEMORNA.

    Fast operation suitable for generating UTR variants (~1.9s).
    For batch processing, use submit_utr3_generation.

    Args:
        utr_length: Length category ("short", "medium", or "long")
        num_variants: Number of sequence variants to generate
        output_file: Optional path to save output FASTA file
        device: Computing device ("auto", "cuda", or "cpu")

    Returns:
        Dictionary with generated 3' UTR sequences and metadata

    Example:
        generate_utr3_sequence(utr_length="short", num_variants=2)
    """
    from utr3_generation import run_utr3_generation

    try:
        if utr_length not in ["short", "medium", "long"]:
            return {"status": "error", "error": "utr_length must be 'short', 'medium', or 'long'"}

        result = run_utr3_generation(
            utr_length=utr_length,
            num_variants=num_variants,
            output_file=output_file,
            config={"device": device}
        )
        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"3' UTR generation failed: {e}")
        return format_error_response(e)

@mcp.tool()
def predict_utr5_properties(
    sequence: str,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    device: str = "auto"
) -> dict:
    """
    Predict 5' UTR properties and translation efficiency using GEMORNA.

    Fast operation suitable for single sequences (~1.5s).
    For batch processing multiple sequences, use submit_utr5_prediction.

    Args:
        sequence: 5' UTR sequence string
        input_file: Path to file with UTR sequences (alternative to sequence)
        output_file: Optional path to save analysis results
        device: Computing device ("auto", "cuda", or "cpu")

    Returns:
        Dictionary with translation efficiency predictions and analysis

    Example:
        predict_utr5_properties(sequence="TACGTTTTGACCTTCGTTCATTTTG")
    """
    from utr5_prediction import run_utr5_prediction

    try:
        # Validate input
        if not sequence and not input_file:
            return {"status": "error", "error": "Either sequence or input_file is required"}

        if sequence and not validate_sequence(sequence, "rna"):
            return {"status": "error", "error": "Invalid RNA sequence"}

        result = run_utr5_prediction(
            input_file=input_file,
            sequence=sequence,
            output_file=output_file,
            config={"device": device}
        )
        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"5' UTR prediction failed: {e}")
        return format_error_response(e)

@mcp.tool()
def predict_utr3_properties(
    sequence: str,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    device: str = "auto"
) -> dict:
    """
    Predict 3' UTR properties and mRNA stability using GEMORNA.

    Fast operation suitable for single sequences (~1.6s).
    For batch processing multiple sequences, use submit_utr3_prediction.

    Args:
        sequence: 3' UTR sequence string
        input_file: Path to file with UTR sequences (alternative to sequence)
        output_file: Optional path to save analysis results
        device: Computing device ("auto", "cuda", or "cpu")

    Returns:
        Dictionary with stability predictions and regulatory element analysis

    Example:
        predict_utr3_properties(sequence="TGTCCCCGGGTCTTCCGGTCCCCAAAGGGGT")
    """
    from utr3_prediction import run_utr3_prediction

    try:
        # Validate input
        if not sequence and not input_file:
            return {"status": "error", "error": "Either sequence or input_file is required"}

        if sequence and not validate_sequence(sequence, "rna"):
            return {"status": "error", "error": "Invalid RNA sequence"}

        result = run_utr3_prediction(
            input_file=input_file,
            sequence=sequence,
            output_file=output_file,
            config={"device": device}
        )
        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"3' UTR prediction failed: {e}")
        return format_error_response(e)

# ==============================================================================
# Submit Tools (for batch processing and long-running operations)
# ==============================================================================

@mcp.tool()
def submit_cds_generation(
    protein_sequences: Optional[List[str]] = None,
    input_file: Optional[str] = None,
    device: str = "auto",
    job_name: Optional[str] = None
) -> dict:
    """
    Submit CDS generation for multiple protein sequences.

    Processes multiple protein sequences in a single job. Suitable for:
    - Processing many protein sequences at once
    - Large-scale CDS generation
    - Parallel processing of independent proteins

    Args:
        protein_sequences: List of protein sequence strings
        input_file: Path to file with protein sequences (alternative to protein_sequences)
        device: Computing device ("auto", "cuda", or "cpu")
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the batch job

    Example:
        submit_cds_generation(protein_sequences=["MVSKGEEL", "MALWMRLL"], job_name="batch_cds")
    """
    script_path = get_script_path("cds_generation.py")

    if not protein_sequences and not input_file:
        return {"status": "error", "error": "Either protein_sequences or input_file is required"}
    if protein_sequences and input_file:
        return {"status": "error", "error": "Provide protein_sequences or input_file, not both"}

    # Convert list to file for batch processing
    if protein_sequences:
        args = {"protein_sequences": protein_sequences}
    else:
        args = {"input_file": input_file}

    args.update({
        "device": device
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"cds_batch_{len(protein_sequences) if protein_sequences else 'file'}"
    )

@mcp.tool()
def submit_utr5_generation(
    utr_length: str = "medium",
    num_variants: int = 10,
    device: str = "auto",
    job_name: Optional[str] = None
) -> dict:
    """
    Submit 5' UTR generation for background processing.

    Use this for generating many UTR variants or when processing in the background.

    Args:
        utr_length: Length category ("short", "medium", or "long")
        num_variants: Number of sequence variants to generate
        device: Computing device ("auto", "cuda", or "cpu")
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the generation job

    Example:
        submit_utr5_generation(utr_length="long", num_variants=50)
    """
    script_path = get_script_path("utr5_generation.py")

    return job_manager.submit_job(
        script_path=script_path,
        args={
            "utr_length": utr_length,
            "num_variants": num_variants,
            "device": device
        },
        job_name=job_name or f"utr5_gen_{utr_length}_{num_variants}"
    )

@mcp.tool()
def submit_utr3_generation(
    utr_length: str = "medium",
    num_variants: int = 10,
    device: str = "auto",
    job_name: Optional[str] = None
) -> dict:
    """
    Submit 3' UTR generation for background processing.

    Use this for generating many UTR variants or when processing in the background.

    Args:
        utr_length: Length category ("short", "medium", or "long")
        num_variants: Number of sequence variants to generate
        device: Computing device ("auto", "cuda", or "cpu")
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the generation job

    Example:
        submit_utr3_generation(utr_length="short", num_variants=20)
    """
    script_path = get_script_path("utr3_generation.py")

    return job_manager.submit_job(
        script_path=script_path,
        args={
            "utr_length": utr_length,
            "num_variants": num_variants,
            "device": device
        },
        job_name=job_name or f"utr3_gen_{utr_length}_{num_variants}"
    )

@mcp.tool()
def submit_utr5_prediction(
    sequences: Optional[List[str]] = None,
    input_file: Optional[str] = None,
    device: str = "auto",
    job_name: Optional[str] = None
) -> dict:
    """
    Submit 5' UTR property prediction for multiple sequences.

    Processes multiple 5' UTR sequences in a single job. Suitable for:
    - Processing many UTR sequences at once
    - Large-scale translation efficiency analysis
    - Parallel processing of independent sequences

    Args:
        sequences: List of 5' UTR sequence strings
        input_file: Path to file with UTR sequences (alternative to sequences)
        device: Computing device ("auto", "cuda", or "cpu")
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the prediction job

    Example:
        submit_utr5_prediction(sequences=["TACGTTTTGACCTTC", "GGGAAACCCUUU"])
    """
    script_path = get_script_path("utr5_prediction.py")

    if not sequences and not input_file:
        return {"status": "error", "error": "Either sequences or input_file is required"}
    if sequences and input_file:
        return {"status": "error", "error": "Provide sequences or input_file, not both"}

    # Convert list to file for batch processing
    if sequences:
        args = {"sequences": sequences}
    else:
        args = {"input_file": input_file}

    args.update({
        "device": device
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"utr5_pred_batch_{len(sequences) if sequences else 'file'}"
    )

@mcp.tool()
def submit_utr3_prediction(
    sequences: Optional[List[str]] = None,
    input_file: Optional[str] = None,
    device: str = "auto",
    job_name: Optional[str] = None
) -> dict:
    """
    Submit 3' UTR property prediction for multiple sequences.

    Processes multiple 3' UTR sequences in a single job. Suitable for:
    - Processing many UTR sequences at once
    - Large-scale mRNA stability analysis
    - Parallel processing of independent sequences

    Args:
        sequences: List of 3' UTR sequence strings
        input_file: Path to file with UTR sequences (alternative to sequences)
        device: Computing device ("auto", "cuda", or "cpu")
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the prediction job

    Example:
        submit_utr3_prediction(sequences=["TGTCCCCGGGTCTTCC", "AAAUUUGGGTCCC"])
    """
    script_path = get_script_path("utr3_prediction.py")

    if not sequences and not input_file:
        return {"status": "error", "error": "Either sequences or input_file is required"}
    if sequences and input_file:
        return {"status": "error", "error": "Provide sequences or input_file, not both"}

    # Convert list to file for batch processing
    if sequences:
        args = {"sequences": sequences}
    else:
        args = {"input_file": input_file}

    args.update({
        "device": device
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"utr3_pred_batch_{len(sequences) if sequences else 'file'}"
    )

# ==============================================================================
# Validation and Information Tools
# ==============================================================================

@mcp.tool()
def validate_sequence_format(sequence: str, sequence_type: str = "auto") -> dict:
    """
    Validate biological sequence format and content.

    Args:
        sequence: The sequence string to validate
        sequence_type: Type of sequence ("dna", "rna", "protein", or "auto" for detection)

    Returns:
        Dictionary with validation results and sequence statistics

    Example:
        validate_sequence_format("ATGAAACGCTAA", "dna")
    """
    try:
        result = {
            "valid": False,
            "sequence_length": len(sequence),
            "detected_type": None,
            "issues": []
        }

        if not sequence or not isinstance(sequence, str):
            result["issues"].append("Empty or invalid sequence")
            return {"status": "success", **result}

        sequence = sequence.upper().strip()
        result["sequence_length"] = len(sequence)

        # Auto-detect sequence type
        if sequence_type == "auto":
            if all(c in "ATCG" for c in sequence):
                sequence_type = "dna"
            elif all(c in "AUCG" for c in sequence):
                sequence_type = "rna"
            elif all(c in "ACDEFGHIKLMNPQRSTVWY" for c in sequence):
                sequence_type = "protein"
            else:
                result["issues"].append("Could not auto-detect sequence type")
                return {"status": "success", **result}

        result["detected_type"] = sequence_type
        result["valid"] = validate_sequence(sequence, sequence_type)

        if not result["valid"]:
            result["issues"].append(f"Invalid characters for {sequence_type} sequence")

        return {"status": "success", **result}

    except Exception as e:
        return format_error_response(e)

@mcp.tool()
def get_gemorna_info() -> dict:
    """
    Get information about GEMORNA tools and capabilities.

    Returns:
        Dictionary with tool information and usage examples
    """
    try:
        # Load master config for tool information
        config_path = MCP_ROOT / "configs" / "master_config.json"
        if config_path.exists():
            with open(config_path) as f:
                config = json.load(f)

            tools_info = {
                "server_name": "GEMORNA MCP Server",
                "description": "MCP server providing GEMORNA tools for RNA sequence generation and prediction",
                "use_cases": config.get("use_cases", {}),
                "capabilities": {
                    "cds_generation": "Generate coding sequences from protein sequences",
                    "utr5_generation": "Generate 5' UTR sequences with length control",
                    "utr3_generation": "Generate 3' UTR sequences with regulatory elements",
                    "utr5_prediction": "Predict translation efficiency and ribosome binding",
                    "utr3_prediction": "Predict mRNA stability and regulatory elements"
                },
                "supported_devices": ["auto", "cuda", "cpu"],
                "execution_modes": {
                    "synchronous": "Fast operations (~1-3 seconds)",
                    "asynchronous": "Batch processing and background jobs"
                }
            }
            return {"status": "success", **tools_info}
        else:
            return {"status": "error", "error": "Configuration file not found"}

    except Exception as e:
        return format_error_response(e)

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()
