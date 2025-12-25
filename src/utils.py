"""Utility functions for GEMORNA MCP server."""

from pathlib import Path
from typing import Dict, Any, Optional


def get_script_path(script_name: str) -> str:
    """Get full path to a script in the scripts directory."""
    return str(Path(__file__).parent.parent / "scripts" / script_name)


def validate_sequence(sequence: str, seq_type: str = "dna") -> bool:
    """Validate a biological sequence.

    Args:
        sequence: The sequence string to validate
        seq_type: Type of sequence ("dna", "rna", "protein")

    Returns:
        True if valid, False otherwise
    """
    if not sequence or not isinstance(sequence, str):
        return False

    sequence = sequence.upper().strip()

    if seq_type.lower() == "dna":
        valid_chars = set("ATCG")
    elif seq_type.lower() == "rna":
        valid_chars = set("AUCG")
    elif seq_type.lower() == "protein":
        valid_chars = set("ACDEFGHIKLMNPQRSTVWY")
    else:
        return False

    return all(char in valid_chars for char in sequence)


def format_error_response(error: Exception) -> Dict[str, Any]:
    """Format an error as a structured response."""
    return {
        "status": "error",
        "error": str(error),
        "error_type": type(error).__name__
    }