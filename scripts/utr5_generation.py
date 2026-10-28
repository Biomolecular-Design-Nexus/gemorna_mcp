#!/usr/bin/env python3
"""
Script: utr5_generation.py
Description: Generate 5' untranslated regions (5' UTRs) using GEMORNA

Original Use Case: examples/use_case_2_5utr_generation.py
Dependencies Removed: Inlined vocabulary handling, simplified model interface

Usage:
    python3 scripts/utr5_generation.py --utr_length <length> --output_file <output_file>

Example:
    python3 scripts/utr5_generation.py --utr_length short --output_file results/5utr.fasta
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

from lib.gemorna_adapter import (
    describe_mode,
    execution_capability as _adapter_capability,
    generate_variants,
    resolve_output_path,
)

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
        print(f"Warning: Could not import platform module: {e}", file=sys.stderr)
        print("Continuing with limited functionality...", file=sys.stderr)
        return None

def generate_mock_5utr(utr_length: str) -> str:
    """Generate mock 5' UTR sequences for demo (extracted from original use case)."""
    if utr_length == "short":
        return "TACGTTTTGACCTTCGTTCATTTTG"
    elif utr_length == "medium":
        return "TACGTTTTGACCTTCGTTCATTTTGAGCGTCGACTGATCGTAGCTAGCTAG"
    else:  # long
        return "TACGTTTTGACCTTCGTTCATTTTGAGCGTCGACTGATCGTAGCTAGCTAGATCGATCGATCGTAGCTAGCTAG"


def execution_capability(mode: str = "5utr") -> dict:
    return _adapter_capability(mode)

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
    allow_mock = bool(config.get("allow_mock", False))
    original_dir = Path.cwd()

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

    print(f"Using device: {device}", file=sys.stderr)
    capability = execution_capability("5utr")
    mode = describe_mode(capability, allow_mock)
    print(f"Execution mode: {mode}", file=sys.stderr)

    if capability["real_model_available"]:
        generated = generate_variants("5utr", num_variants=num_variants, utr_length=utr_length, device=str(device))
    else:
        generated = [generate_mock_5utr(utr_length) for _ in range(num_variants)]

    all_results = []
    for i, generated_5utr in enumerate(generated):
        print(f"Generating variant {i+1}/{num_variants} for {utr_length} 5' UTR...", file=sys.stderr)
        result = {
            'utr_length': utr_length,
            'variant_id': i + 1,
            'generated_5utr': generated_5utr,
            'length': len(generated_5utr),
            'gc_content': calculate_gc_content(generated_5utr),
            'target_length': config["length_targets"][utr_length]
        }
        print(f"  Generated 5' UTR length: {result['length']} nucleotides", file=sys.stderr)
        print(f"  GC content: {result['gc_content']:.1f}%", file=sys.stderr)
        all_results.append(result)

    output_path = None
    if output_file:
        if num_variants == 1:
            output_path = resolve_output_path(output_file)
            save_fasta(all_results[0]['generated_5utr'], f"5UTR_generated_{utr_length}", output_path)
        else:
            output_dir = resolve_output_path(output_file).parent / Path(output_file).stem
            output_dir.mkdir(parents=True, exist_ok=True)
            saved_files = []
            for result in all_results:
                output_path = output_dir / f"5utr_{utr_length}_variant_{result['variant_id']}.fasta"
                save_fasta(result['generated_5utr'], f"5UTR_{utr_length}_variant_{result['variant_id']}", output_path)
                saved_files.append(str(output_path))
            output_path = saved_files
        print(f"Results saved to: {output_path}", file=sys.stderr)

    return {
        "results": all_results,
        "output_file": output_path if isinstance(output_path, list) else (str(output_path) if output_path else None),
        "metadata": {
            "utr_length": utr_length,
            "num_variants": num_variants,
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

    # Parameters
    parser.add_argument('--utr_length', type=str, choices=['short', 'medium', 'long'],
                       default='short', help='Length of UTR to generate')
    parser.add_argument('--num_variants', type=int, default=1,
                       help='Number of variants to generate')

    # Output options
    parser.add_argument('--output_file', '-o', type=str, help='Output file to save generated 5\' UTR (FASTA format)')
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
        # Run generation
        result = run_utr5_generation(
            utr_length=args.utr_length,
            num_variants=args.num_variants,
            output_file=args.output_file,
            config=config,
            **kwargs
        )

        print(f"\n✅ 5' UTR generation completed successfully!", file=sys.stderr)
        print(f"   Generated {result['metadata']['num_variants']} variant(s) of {result['metadata']['utr_length']} UTR", file=sys.stderr)
        if result['output_file']:
            print(f"   Output saved to: {result['output_file']}", file=sys.stderr)

        _write_result_json(args.result_json, result)
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
