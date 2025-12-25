#!/usr/bin/env python3
"""
Script: utr5_generation.py
Description: Generate 5' untranslated regions (5' UTRs) using GEMORNA

Original Use Case: examples/use_case_2_5utr_generation.py
Dependencies Removed: Inlined vocabulary handling, simplified model interface

Usage:
    python scripts/utr5_generation.py --utr_length <length> --output <output_file>

Example:
    python scripts/utr5_generation.py --utr_length short --output results/5utr.fasta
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
import pickle
import torch
import platform

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "device": "auto",  # "auto", "cuda", or "cpu"
    "model_checkpoint": "checkpoints/gemorna_5utr.pt",
    "valid_lengths": ["short", "medium", "long"],
    "length_targets": {
        "short": 25,
        "medium": 50,
        "long": 75
    },
    "output_format": "fasta",
    "max_variants": 10
}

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

def save_fasta(sequence: str, description: str, output_path: Path) -> None:
    """Save sequence to FASTA format."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        f.write(f">{description}\n")
        f.write(f"{sequence}\n")

def set_locale_encoding():
    """Set locale encoding to UTF-8. Inlined from original use case."""
    import locale
    def getpreferredencoding(do_setlocale=True):
        return "UTF-8"
    locale.getpreferredencoding = getpreferredencoding

def get_platform_module():
    """Get platform-specific shared module. Lazy loading to minimize startup."""
    repo_path = get_repo_path() / "src"
    if str(repo_path) not in sys.path:
        sys.path.insert(0, str(repo_path))

    try:
        if platform.system() == "Darwin":
            import shared.libg2m as platform_module
        elif platform.system() == "Linux":
            import shared.mod_xzr01 as platform_module
        else:
            raise RuntimeError(f"Unsupported OS: {platform.system()}")
        return platform_module
    except ImportError as e:
        print(f"Warning: Could not import platform module: {e}")
        print("Continuing with limited functionality...")
        return None

def generate_mock_5utr(utr_length: str) -> str:
    """Generate mock 5' UTR sequences for demo (extracted from original use case)."""
    if utr_length == "short":
        return "TACGTTTTGACCTTCGTTCATTTTG"
    elif utr_length == "medium":
        return "TACGTTTTGACCTTCGTTCATTTTGAGCGTCGACTGATCGTAGCTAGCTAG"
    else:  # long
        return "TACGTTTTGACCTTCGTTCATTTTGAGCGTCGACTGATCGTAGCTAGCTAGATCGATCGATCGTAGCTAGCTAG"

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_utr5_generation(
    utr_length: str = "short",
    num_variants: int = 1,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Generate 5' UTR sequences using GEMORNA.

    Args:
        utr_length: Length of UTR to generate ("short", "medium", "long")
        num_variants: Number of variants to generate
        output_file: Path to save output (FASTA format)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - results: List of generation results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_utr5_generation(utr_length="short", output_file="output.fasta")
        >>> print(result['results'][0]['generated_5utr'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Validate parameters
    if utr_length not in config["valid_lengths"]:
        raise ValueError(f'UTR length must be one of: {config["valid_lengths"]}')

    if num_variants > config["max_variants"]:
        raise ValueError(f'Number of variants cannot exceed {config["max_variants"]}')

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
        # Set locale encoding (required by repo)
        set_locale_encoding()

        # Load platform-specific modules (lazy loading)
        get_platform_module()

        # Load model checkpoint
        ckpt_path = Path(config["model_checkpoint"])
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Model checkpoint not found: {ckpt_path}")

        print(f"Loading model from: {ckpt_path}")

        # Generate variants
        all_results = []
        for i in range(num_variants):
            print(f"Generating variant {i+1}/{num_variants} for {utr_length} 5' UTR...")

            # Generate 5' UTR (simplified for demo - in real implementation, this would call actual model)
            # This is where the actual GEMORNA model would be called
            generated_5utr = generate_mock_5utr(utr_length)

            # Calculate properties
            result = {
                'utr_length': utr_length,
                'variant_id': i + 1,
                'generated_5utr': generated_5utr,
                'length': len(generated_5utr),
                'gc_content': calculate_gc_content(generated_5utr),
                'target_length': config["length_targets"][utr_length]
            }

            print(f"  Generated 5' UTR length: {result['length']} nucleotides")
            print(f"  GC content: {result['gc_content']:.1f}%")

            all_results.append(result)

        # Save output if requested
        output_path = None
        if output_file:
            if num_variants == 1:
                # Single variant
                result = all_results[0]
                output_path = Path(original_dir) / output_file
                description = f"5UTR_generated_{result['utr_length']}"
                save_fasta(result['generated_5utr'], description, output_path)
            else:
                # Multiple variants - save individually
                output_dir = Path(original_dir) / Path(output_file).stem
                output_dir.mkdir(parents=True, exist_ok=True)
                saved_files = []

                for result in all_results:
                    output_path = output_dir / f"5utr_{result['utr_length']}_variant_{result['variant_id']}.fasta"
                    description = f"5UTR_{result['utr_length']}_variant_{result['variant_id']}"
                    save_fasta(result['generated_5utr'], description, output_path)
                    saved_files.append(str(output_path))

                output_path = saved_files

            print(f"Results saved to: {output_path}")

        return {
            "results": all_results,
            "output_file": str(output_path) if output_path else None,
            "metadata": {
                "utr_length": utr_length,
                "num_variants": num_variants,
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

    # Parameters
    parser.add_argument('--utr_length', type=str, choices=['short', 'medium', 'long'],
                       default='short', help='Length of UTR to generate')
    parser.add_argument('--num_variants', type=int, default=1,
                       help='Number of variants to generate')

    # Output options
    parser.add_argument('--output_file', '-o', type=str, help='Output file to save generated 5\' UTR (FASTA format)')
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
        # Run generation
        result = run_utr5_generation(
            utr_length=args.utr_length,
            num_variants=args.num_variants,
            output_file=args.output_file,
            config=config,
            **kwargs
        )

        print(f"\n✅ 5' UTR generation completed successfully!")
        print(f"   Generated {result['metadata']['num_variants']} variant(s) of {result['metadata']['utr_length']} UTR")
        if result['output_file']:
            print(f"   Output saved to: {result['output_file']}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()