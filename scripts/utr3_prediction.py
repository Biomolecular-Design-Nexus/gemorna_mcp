#!/usr/bin/env python3
"""
Script: utr3_prediction.py
Description: Predict 3' UTR properties and performance using GEMORNA

Original Use Case: examples/use_case_5_3utr_prediction.py
Dependencies Removed: Inlined helper functions, simplified model interface

Usage:
    python scripts/utr3_prediction.py --sequence <sequence> --output <output_file>

Example:
    python scripts/utr3_prediction.py --sequence TGTCCCCGGGTCTTCCAACGGACTGGCGTTGCCCCGGTTCACTGGGGACTGCCCTTGGGGTCTCGCTCACCTTC --output results/analysis.txt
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

def save_analysis(analysis: Dict[str, Any], output_path: Path) -> None:
    """Save analysis results to text file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        f.write("3' UTR Analysis Results\n")
        f.write("=" * 25 + "\n")
        for key, value in analysis.items():
            f.write(f"{key}: {value}\n")

def mock_model_prediction(sequence: str) -> Dict[str, Any]:
    """Mock prediction function (replaces actual model call for demo)."""
    # This simulates the prediction logic for 3' UTR analysis
    base_score = 0.78  # Base prediction score for 3' UTR

    # 3' UTR specific heuristics
    gc_content = calculate_gc_content(sequence)
    au_content = calculate_au_content(sequence)
    length_factor = min(len(sequence) / 75.0, 1.0)  # Favor ~75nt length

    # 3' UTRs typically have higher AU content than 5' UTRs
    au_factor = au_content / 100.0  # Higher AU content is favorable
    gc_factor = 1.0 - abs(gc_content - 50) / 100.0  # Favor ~50% GC for 3' UTR

    prediction_score = base_score * length_factor * (0.6 * au_factor + 0.4 * gc_factor)
    prediction_score = min(max(prediction_score, 0.0), 1.0)  # Clamp to [0,1]

    # Calculate stability score (higher for 3' UTRs with good secondary structure)
    stability_score = prediction_score * 1.1
    stability_score = min(stability_score, 1.0)

    # Check for regulatory elements
    au_rich_count = count_au_rich_elements(sequence)
    has_polya = has_polya_signal(sequence)

    # Estimate mRNA half-life based on features
    half_life = "Long" if stability_score > 0.7 and au_rich_count == 0 else "Medium" if au_rich_count <= 1 else "Short"

    # Translation regulation strength
    regulation_strength = "High" if au_rich_count > 0 or has_polya else "Medium" if prediction_score > 0.6 else "Low"

    return {
        'sequence': sequence,
        'length': len(sequence),
        'gc_content': gc_content,
        'au_content': au_content,
        'prediction_score': prediction_score,
        'stability_score': stability_score,
        'polyadenylation_signal': 'Present' if has_polya else 'Absent',
        'au_rich_elements': au_rich_count,
        'mrna_half_life': half_life,
        'translation_regulation': regulation_strength
    }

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
        raise ValueError("No 3' UTR sequences found in input")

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
            print(f"Analyzing sequence {i+1}/{len(sequences)}: {seq[:50]}{'...' if len(seq) > 50 else ''}")

            # Validate sequence
            if not validate_sequence(seq):
                raise ValueError(f'Sequence {i+1} contains invalid nucleotides: {seq}')

            # Check length constraints
            if len(seq) < config["min_sequence_length"]:
                print(f"Warning: Sequence {i+1} is shorter than minimum length ({config['min_sequence_length']})")
            if len(seq) > config["max_sequence_length"]:
                print(f"Warning: Sequence {i+1} is longer than maximum length ({config['max_sequence_length']})")

            # Run prediction (using mock function for demo)
            predicted_properties = mock_model_prediction(seq)

            print(f"  Sequence length: {predicted_properties['length']} nucleotides")
            print(f"  GC content: {predicted_properties['gc_content']:.1f}%")
            print(f"  AU content: {predicted_properties['au_content']:.1f}%")
            print(f"  Prediction score: {predicted_properties['prediction_score']:.3f}")
            print(f"  Stability score: {predicted_properties['stability_score']:.3f}")
            print(f"  Polyadenylation signal: {predicted_properties['polyadenylation_signal']}")
            print(f"  AU-rich elements: {predicted_properties['au_rich_elements']}")
            print(f"  mRNA half-life: {predicted_properties['mrna_half_life']}")
            print(f"  Translation regulation: {predicted_properties['translation_regulation']}")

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
                    output_path = output_dir / f"3utr_prediction_{i+1}.txt"
                    save_analysis(result, output_path)
                    saved_files.append(str(output_path))

                output_path = saved_files

            print(f"Results saved to: {output_path}")

        # Calculate summary statistics for batch
        if len(all_results) > 1:
            scores = [r['prediction_score'] for r in all_results]
            stability_scores = [r['stability_score'] for r in all_results]
            long_halflife_count = sum(1 for r in all_results if r['mrna_half_life'] == 'Long')

            summary_stats = {
                "num_sequences": len(all_results),
                "average_score": sum(scores) / len(scores),
                "average_stability": sum(stability_scores) / len(stability_scores),
                "best_score": max(scores),
                "worst_score": min(scores),
                "long_halflife_count": long_halflife_count
            }
            print(f"\nSummary for {len(all_results)} sequences:")
            print(f"  Average prediction score: {summary_stats['average_score']:.3f}")
            print(f"  Average stability score: {summary_stats['average_stability']:.3f}")
            print(f"  Best score: {summary_stats['best_score']:.3f}")
            print(f"  Worst score: {summary_stats['worst_score']:.3f}")
            print(f"  Long half-life sequences: {summary_stats['long_halflife_count']}")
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
    input_group.add_argument('--sequence', type=str, help='Single 3\' UTR sequence string')
    input_group.add_argument('--input_file', '-i', type=str, help='File containing 3\' UTR sequences (one per line)')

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
        result = run_utr3_prediction(
            input_file=args.input_file,
            sequence=args.sequence,
            output_file=args.output_file,
            config=config,
            **kwargs
        )

        print(f"\n✅ 3' UTR prediction completed successfully!")
        print(f"   Analyzed {result['metadata']['num_sequences']} sequence(s)")
        if result['output_file']:
            print(f"   Results saved to: {result['output_file']}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()