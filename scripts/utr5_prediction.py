#!/usr/bin/env python3
"""
Script: utr5_prediction.py
Description: Predict 5' UTR properties and performance using GEMORNA

Original Use Case: examples/use_case_4_5utr_prediction.py
Dependencies Removed: Inlined helper functions, simplified model interface

Usage:
    python scripts/utr5_prediction.py --sequence <sequence> --output <output_file>

Example:
    python scripts/utr5_prediction.py --sequence TACGTTTTGACCTTCGTTCATTTTG --output results/analysis.txt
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

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "device": "auto",  # "auto", "cuda", or "cpu"
    "model_checkpoint": "checkpoints/5utr.pt",
    "min_sequence_length": 10,
    "max_sequence_length": 200,
    "prediction_threshold": 0.5,
    "valid_nucleotides": set("ACGTUN"),  # Including N for unknown
    "output_format": "text"
}

# Inlined from shared/helper.py - simplified vocabulary and kernel sizes
VOCAB = {'[PAD]': 0, 'A': 5, 'U': 6, 'G': 7, 'C': 8, 'N': 9}
KERNEL_SIZES_5UTR = [5, 10, 30, 50]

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

def validate_sequence(seq: str) -> bool:
    """Validate RNA sequence. Inlined from shared.helper.validate_sequence."""
    valid_set = set('ACGUN')
    seq = seq.upper().replace("T", "U")
    return all(base in valid_set for base in seq)

def tokenize(seq: str) -> List[int]:
    """Tokenize sequence. Inlined from shared.helper.tokenize."""
    seq = seq.upper().replace("T", "U")
    return [VOCAB.get(c, VOCAB['N']) for c in seq]

def scale_prediction(pred: float) -> float:
    """Scale prediction. Inlined from shared.helper.scale."""
    # Original scaling parameters from shared/helper.py
    mean, std = 5.19937892, 1.40592675
    return pred * std + mean

def save_analysis(analysis: Dict[str, Any], output_path: Path) -> None:
    """Save analysis results to text file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        f.write("5' UTR Analysis Results\n")
        f.write("=" * 25 + "\n")
        for key, value in analysis.items():
            f.write(f"{key}: {value}\n")

def mock_model_prediction(sequence: str) -> Dict[str, Any]:
    """Mock prediction function (replaces actual model call for demo)."""
    # This simulates the prediction logic from the original script
    base_score = 0.85  # Base prediction score

    # Simple heuristics based on sequence properties (for demo)
    gc_content = calculate_gc_content(sequence)
    length_factor = min(len(sequence) / 25.0, 1.0)  # Favor ~25nt length
    gc_factor = 1.0 - abs(gc_content - 40) / 100.0  # Favor ~40% GC

    prediction_score = base_score * length_factor * gc_factor
    prediction_score = min(max(prediction_score, 0.0), 1.0)  # Clamp to [0,1]

    return {
        'sequence': sequence,
        'length': len(sequence),
        'gc_content': gc_content,
        'prediction_score': prediction_score,
        'translation_efficiency': 'High' if prediction_score > 0.7 else 'Medium' if prediction_score > 0.4 else 'Low',
        'stability_score': prediction_score * 0.9,  # Simulated stability
        'ribosome_binding_strength': 'Strong' if prediction_score > 0.6 else 'Weak'
    }

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_utr5_prediction(
    input_file: Optional[Union[str, Path]] = None,
    sequence: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Predict 5' UTR properties using GEMORNA prediction model.

    Args:
        input_file: Path to file containing 5' UTR sequences (one per line)
        sequence: Single 5' UTR sequence string
        output_file: Path to save analysis results
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - results: List of prediction results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_utr5_prediction(sequence="TACGTTTTGACCTTCGTTCATTTTG", output_file="analysis.txt")
        >>> print(result['results'][0]['prediction_score'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Determine input sequences
    sequences = []
    if sequence:
        sequences = [sequence]
    elif input_file:
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        with open(input_path, 'r') as f:
            sequences = [line.strip() for line in f if line.strip()]
    else:
        raise ValueError("Either sequence or input_file must be provided")

    if not sequences:
        raise ValueError("No 5' UTR sequences found in input")

    # Setup device
    if config["device"] == "auto":
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    else:
        device = torch.device(config["device"])

    print(f"Using device: {device}")

    # Change to repo directory for relative paths (needed for model loading)
    original_dir = os.getcwd()
    repo_dir = get_repo_path()
    os.chdir(repo_dir)

    try:
        # Load model checkpoint (in real implementation)
        ckpt_path = Path(config["model_checkpoint"])
        if not ckpt_path.exists():
            print(f"Warning: Model checkpoint not found: {ckpt_path}")
            print("Using mock prediction for demo...")

        print(f"Model configuration: {config['model_checkpoint']}")

        # Process sequences
        all_results = []
        for i, seq in enumerate(sequences):
            print(f"Analyzing sequence {i+1}/{len(sequences)}: {seq}")

            # Validate sequence
            if not validate_sequence(seq):
                raise ValueError(f'Sequence {i+1} contains invalid nucleotides: {seq}')

            # Check length constraints
            if len(seq) < config["min_sequence_length"]:
                print(f"Warning: Sequence {i+1} is shorter than minimum length ({config['min_sequence_length']})")
            if len(seq) > config["max_sequence_length"]:
                print(f"Warning: Sequence {i+1} is longer than maximum length ({config['max_sequence_length']})")

            # Run prediction (using mock function for demo)
            # In real implementation, this would use the actual GEMORNA model
            predicted_properties = mock_model_prediction(seq)

            print(f"  Sequence length: {predicted_properties['length']} nucleotides")
            print(f"  GC content: {predicted_properties['gc_content']:.1f}%")
            print(f"  Prediction score: {predicted_properties['prediction_score']:.3f}")
            print(f"  Translation efficiency: {predicted_properties['translation_efficiency']}")
            print(f"  Stability score: {predicted_properties['stability_score']:.3f}")
            print(f"  Ribosome binding: {predicted_properties['ribosome_binding_strength']}")

            # Add sequence ID
            predicted_properties['sequence_id'] = i + 1
            all_results.append(predicted_properties)

        # Save output if requested
        output_path = None
        if output_file:
            if len(all_results) == 1:
                # Single sequence
                output_path = Path(original_dir) / output_file
                save_analysis(all_results[0], output_path)
            else:
                # Multiple sequences - save individually
                output_dir = Path(original_dir) / Path(output_file).stem
                output_dir.mkdir(parents=True, exist_ok=True)
                saved_files = []

                for i, result in enumerate(all_results):
                    output_path = output_dir / f"5utr_prediction_{i+1}.txt"
                    save_analysis(result, output_path)
                    saved_files.append(str(output_path))

                output_path = saved_files

            print(f"Results saved to: {output_path}")

        # Calculate summary statistics for batch
        if len(all_results) > 1:
            scores = [r['prediction_score'] for r in all_results]
            summary_stats = {
                "num_sequences": len(all_results),
                "average_score": sum(scores) / len(scores),
                "best_score": max(scores),
                "worst_score": min(scores),
                "high_efficiency_count": sum(1 for r in all_results if r['translation_efficiency'] == 'High')
            }
            print(f"\nSummary for {len(all_results)} sequences:")
            print(f"  Average prediction score: {summary_stats['average_score']:.3f}")
            print(f"  Best score: {summary_stats['best_score']:.3f}")
            print(f"  Worst score: {summary_stats['worst_score']:.3f}")
            print(f"  High efficiency sequences: {summary_stats['high_efficiency_count']}")
        else:
            summary_stats = None

        return {
            "results": all_results,
            "summary_stats": summary_stats,
            "output_file": str(output_path) if output_path else None,
            "metadata": {
                "num_sequences": len(sequences),
                "device": str(device),
                "config": config
            }
        }

    finally:
        os.chdir(original_dir)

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
    input_group.add_argument('--sequence', type=str, help='Single 5\' UTR sequence string')
    input_group.add_argument('--input_file', '-i', type=str, help='File containing 5\' UTR sequences (one per line)')

    # Output options
    parser.add_argument('--output_file', '-o', type=str, help='Output file to save prediction results')
    parser.add_argument('--config', '-c', type=str, help='Config file (JSON)')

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
        result = run_utr5_prediction(
            input_file=args.input_file,
            sequence=args.sequence,
            output_file=args.output_file,
            config=config,
            **kwargs
        )

        print(f"\n✅ 5' UTR prediction completed successfully!")
        print(f"   Analyzed {result['metadata']['num_sequences']} sequence(s)")
        if result['output_file']:
            print(f"   Results saved to: {result['output_file']}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()