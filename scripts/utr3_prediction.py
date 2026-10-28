#!/usr/bin/env python3
"""
Script: utr3_prediction.py
Description: Predict 3' UTR properties and performance using GEMORNA

Original Use Case: examples/use_case_5_3utr_prediction.py
Dependencies Removed: Inlined helper functions, simplified model interface

Usage:
    python3 scripts/utr3_prediction.py --sequence <sequence> --output_file <output_file>

Example:
    python3 scripts/utr3_prediction.py --sequence TGTCCCCGGGTCTTCCAACGGACTGGCGTTGCCCCGGTTCACTGGGGACTGCCCTTGGGGTCTCGCTCACCTTC --output_file results/analysis.txt
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import os
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import json

# Essential scientific packages
import torch

from lib.gemorna_adapter import (
    describe_mode,
    execution_capability as _adapter_capability,
    parse_prediction as _parse_prediction,
    read_sequences,
    resolve_output_path,
    run_upstream,
)

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "device": "auto",  # "auto", "cuda", or "cpu"
    "model_checkpoint": "checkpoints/3utr.pt",
    "min_sequence_length": 15,
    "max_sequence_length": 300,
    "prediction_threshold": 0.5,
    "valid_nucleotides": set("ACGTUN"),  # Including N for unknown
    "output_format": "text"
}

# Inlined from shared/helper.py - simplified vocabulary and kernel sizes
VOCAB = {'[PAD]': 0, 'A': 5, 'U': 6, 'G': 7, 'C': 8, 'N': 9}
KERNEL_SIZES_3UTR = [2, 4, 6, 8, 10]

# ==============================================================================
# Inlined Utility Functions (simplified from repo)
# ==============================================================================
def get_repo_path() -> Path:
    """Get the repo path relative to this script."""
    return Path(__file__).parent.parent / "repo" / "GEMORNA"

def calculate_gc_content(sequence: str) -> float:
    """Calculate GC content percentage."""
    if not sequence:
        return 0.0
    return (sequence.count('G') + sequence.count('C')) / len(sequence) * 100

def calculate_au_content(sequence: str) -> float:
    """Calculate AU content percentage (3' UTR specific metric)."""
    if not sequence:
        return 0.0
    return (sequence.count('A') + sequence.count('U') + sequence.count('T')) / len(sequence) * 100

def count_au_rich_elements(sequence: str) -> int:
    """Count AU-rich elements (simplified heuristic)."""
    sequence = sequence.upper().replace('T', 'U')
    au_pattern = 'AUUUA'  # Common AU-rich element pattern
    return sequence.count(au_pattern)

def has_polya_signal(sequence: str) -> bool:
    """Check for polyadenylation signal (simplified)."""
    sequence = sequence.upper().replace('T', 'U')
    polya_signals = ['AAUAAA', 'AUUAAA', 'AGUAAA']
    return any(signal in sequence for signal in polya_signals)

def validate_sequence(seq: str) -> bool:
    """Validate RNA sequence. Inlined from shared.helper.validate_sequence."""
    valid_set = set('ACGUN')
    seq = seq.upper().replace("T", "U")
    return all(base in valid_set for base in seq)


def execution_capability(mode: str = "pred3") -> dict:
    return _adapter_capability(mode)


def parse_prediction(stdout: str) -> float:
    return _parse_prediction(stdout)

def save_analysis(analysis: Dict[str, Any], output_path: Path) -> None:
    """Save analysis results to text file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        f.write("3' UTR Analysis Results\n")
        f.write("=" * 25 + "\n")
        for key, value in analysis.items():
            f.write(f"{key}: {value}\n")

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_utr3_prediction(
    input_file: Optional[Union[str, Path]] = None,
    sequence: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Predict 3' UTR properties using GEMORNA prediction model.

    Args:
        input_file: Path to file containing 3' UTR sequences (one per line)
        sequence: Single 3' UTR sequence string
        output_file: Path to save analysis results
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - results: List of prediction results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_utr3_prediction(sequence="TGTCCCCGGGTCTTCC...", output_file="analysis.txt")
        >>> print(result['results'][0]['prediction_score'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    allow_mock = bool(config.get("allow_mock", False))
    original_dir = Path.cwd()

    # Determine input sequences
    sequences = []
    if sequence:
        sequences = [sequence]
    elif input_file:
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        sequences = read_sequences(input_path)
    else:
        raise ValueError("Either sequence or input_file must be provided")

    if not sequences:
        raise ValueError("No 3' UTR sequences found in input")

    # Setup device
    if config["device"] == "auto":
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    else:
        device = torch.device(config["device"])

    print(f"Using device: {device}", file=sys.stderr)
    capability = execution_capability("pred3")
    mode = describe_mode(capability, allow_mock)
    print(f"Execution mode: {mode}", file=sys.stderr)

    # Process sequences
    all_results = []
    for i, seq in enumerate(sequences):
        print(f"Analyzing sequence {i+1}/{len(sequences)}: {seq[:50]}{'...' if len(seq) > 50 else ''}", file=sys.stderr)

        # Validate sequence
        if not validate_sequence(seq):
            raise ValueError(f'Sequence {i+1} contains invalid nucleotides: {seq}')

        # Check length constraints
        if len(seq) < config["min_sequence_length"]:
            print(f"Warning: Sequence {i+1} is shorter than minimum length ({config['min_sequence_length']})", file=sys.stderr)
        if len(seq) > config["max_sequence_length"]:
            print(f"Warning: Sequence {i+1} is longer than maximum length ({config['max_sequence_length']})", file=sys.stderr)

        if capability["real_model_available"]:
            predicted_properties = {
                'sequence': seq,
                'length': len(seq),
                'gc_content': calculate_gc_content(seq),
                'au_content': calculate_au_content(seq),
                'polyadenylation_signal': 'Present' if has_polya_signal(seq) else 'Absent',
                'au_rich_elements': count_au_rich_elements(seq),
            }
            predicted_properties['prediction_score'] = parse_prediction(
                run_upstream("pred3", sequence=seq.replace("T", "U"), device=str(device))
            )
        else:
            predicted_properties = {
                'sequence': seq,
                'length': len(seq),
                'gc_content': calculate_gc_content(seq),
                'au_content': calculate_au_content(seq),
                'prediction_score': 0.0,
                'mock': True,
            }

        print(f"  Sequence length: {predicted_properties['length']} nucleotides", file=sys.stderr)
        print(f"  GC content: {predicted_properties['gc_content']:.1f}%", file=sys.stderr)
        print(f"  AU content: {predicted_properties['au_content']:.1f}%", file=sys.stderr)
        print(f"  Prediction score: {predicted_properties['prediction_score']:.3f}", file=sys.stderr)

        # Add sequence ID
        predicted_properties['sequence_id'] = i + 1
        all_results.append(predicted_properties)

    # Save output if requested
    output_path = None
    if output_file:
        if len(all_results) == 1:
            # Single sequence
            output_path = resolve_output_path(output_file)
            save_analysis(all_results[0], output_path)
        else:
            # Multiple sequences - save individually
            output_dir = resolve_output_path(output_file).parent / Path(output_file).stem
            output_dir.mkdir(parents=True, exist_ok=True)
            saved_files = []

            for i, result in enumerate(all_results):
                output_path = output_dir / f"3utr_prediction_{i+1}.txt"
                save_analysis(result, output_path)
                saved_files.append(str(output_path))

            output_path = saved_files

        print(f"Results saved to: {output_path}", file=sys.stderr)

    # Calculate summary statistics for batch
    if len(all_results) > 1:
        scores = [r['prediction_score'] for r in all_results]
        summary_stats = {
            "num_sequences": len(all_results),
            "average_score": sum(scores) / len(scores),
            "best_score": max(scores),
            "worst_score": min(scores)
        }
        print(f"\nSummary for {len(all_results)} sequences:", file=sys.stderr)
        print(f"  Average prediction score: {summary_stats['average_score']:.3f}", file=sys.stderr)
        print(f"  Best score: {summary_stats['best_score']:.3f}", file=sys.stderr)
        print(f"  Worst score: {summary_stats['worst_score']:.3f}", file=sys.stderr)
    else:
        summary_stats = None

    return {
        "results": all_results,
        "summary_stats": summary_stats,
        "output_file": output_path if isinstance(output_path, list) else (str(output_path) if output_path else None),
        "metadata": {
            "num_sequences": len(sequences),
            "device": str(device),
                "execution_mode": mode,
                "mock_used": mode == "mock_explicit",
            "config": config
        }
    }


def _write_result_json(path, result):
    if not path:
        return
    from pathlib import Path as _Path
    target = _Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(result, indent=2, default=str))
    temporary.replace(target)

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--sequence', type=str, help='Single 3\' UTR sequence string')
    input_group.add_argument('--input_file', '-i', type=str, help='File containing 3\' UTR sequences (one per line)')

    # Output options
    parser.add_argument('--output_file', '-o', type=str, help='Output file to save prediction results')
    parser.add_argument('--config', '-c', type=str, help='Config file (JSON)')
    parser.add_argument('--result_json', type=str, help='Optional structured result output')

    # Device options
    parser.add_argument('--device', type=str, choices=['auto', 'cuda', 'cpu'],
                       help='Computing device (overrides config)')

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)

    # Override config with command line args
    kwargs = {}
    if args.device:
        kwargs['device'] = args.device

    try:
        # Run prediction
        result = run_utr3_prediction(
            input_file=args.input_file,
            sequence=args.sequence,
            output_file=args.output_file,
            config=config,
            **kwargs
        )

        print(f"\n✅ 3' UTR prediction completed successfully!", file=sys.stderr)
        print(f"   Analyzed {result['metadata']['num_sequences']} sequence(s)", file=sys.stderr)
        if result['output_file']:
            print(f"   Results saved to: {result['output_file']}", file=sys.stderr)

        _write_result_json(args.result_json, result)
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
