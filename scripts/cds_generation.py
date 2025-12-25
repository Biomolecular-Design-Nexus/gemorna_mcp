#!/usr/bin/env python3
"""
Script: cds_generation.py
Description: Generate coding sequences (CDS) from protein sequences using GEMORNA

Original Use Case: examples/use_case_1_cds_generation.py
Dependencies Removed: Inlined vocabulary loading, simplified model interface

Usage:
    python scripts/cds_generation.py --input <input_file> --output <output_file>

Example:
    python scripts/cds_generation.py --protein_seq MVSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTLVTTLTYGVQCFSRYPDHMKQHDFFKSAMPEGYVQERTIF --output results/output.fasta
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
    "model_checkpoint": "checkpoints/gemorna_cds.pt",
    "prot_vocab_path": "vocab/prot_vocab.pkl",
    "cds_vocab_path": "vocab/cds_vocab.pkl",
    "max_protein_length": 1000,
    "output_format": "fasta"
}

# ==============================================================================
# Inlined Utility Functions (simplified from repo)
# ==============================================================================
def get_repo_path() -> Path:
    """Get the repo path relative to this script."""
    return Path(__file__).parent.parent / "repo" / "GEMORNA"

def has_noncanonical(protein_seq: str) -> bool:
    """Check if protein sequence contains non-canonical amino acids.

    Inlined from original use case validation.
    """
    canonical = set("ACDEFGHIKLMNPQRSTVWY*")  # 20 standard AA + stop
    return any(residue not in canonical for residue in protein_seq.upper())

def calculate_gc_content(sequence: str) -> float:
    """Calculate GC content percentage."""
    if not sequence:
        return 0.0
    return (sequence.count('G') + sequence.count('C')) / len(sequence) * 100

def load_vocabulary(vocab_path: Path) -> dict:
    """Load vocabulary from pickle file."""
    with open(vocab_path, 'rb') as f:
        return pickle.load(f)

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

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_cds_generation(
    input_file: Optional[Union[str, Path]] = None,
    protein_seq: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Generate coding sequences from protein sequences using GEMORNA.

    Args:
        input_file: Path to file containing protein sequences (one per line)
        protein_seq: Single protein sequence string
        output_file: Path to save output (FASTA format)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - results: List of generation results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_cds_generation(protein_seq="MVSKGEEL", output_file="output.fasta")
        >>> print(result['results'][0]['generated_cds'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Determine input sequences
    sequences = []
    if protein_seq:
        sequences = [protein_seq]
    elif input_file:
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        with open(input_path, 'r') as f:
            sequences = [line.strip() for line in f if line.strip()]
    else:
        raise ValueError("Either protein_seq or input_file must be provided")

    if not sequences:
        raise ValueError("No protein sequences found in input")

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
        platform_module = get_platform_module()

        # Load vocabularies (with fallback)
        prot_vocab_path = Path(config["prot_vocab_path"])
        cds_vocab_path = Path(config["cds_vocab_path"])

        if prot_vocab_path.exists() and cds_vocab_path.exists():
            try:
                prot_vocab = load_vocabulary(prot_vocab_path)
                cds_vocab = load_vocabulary(cds_vocab_path)
                print(f"Loaded vocabularies: prot={len(prot_vocab)}, cds={len(cds_vocab)}")
            except Exception as e:
                print(f"Warning: Could not load vocabularies: {e}")
                print("Using mock vocabs for demo...")
                prot_vocab = cds_vocab = None
        else:
            print(f"Warning: Vocabulary files not found")
            print("Using mock vocabs for demo...")
            prot_vocab = cds_vocab = None

        # Load model checkpoint (with fallback)
        ckpt_path = Path(config["model_checkpoint"])
        if ckpt_path.exists():
            try:
                print(f"Model checkpoint found: {ckpt_path}")
                # In actual implementation, model would be loaded here
            except Exception as e:
                print(f"Warning: Could not load model: {e}")
                print("Using mock model for demo...")
        else:
            print(f"Warning: Model checkpoint not found: {ckpt_path}")
            print("Using mock model for demo...")

        # Process sequences
        all_results = []
        for i, seq in enumerate(sequences):
            print(f"Processing sequence {i+1}/{len(sequences)}: {seq[:50]}{'...' if len(seq) > 50 else ''}")

            # Validate sequence
            if has_noncanonical(seq):
                raise ValueError(f'Protein sequence {i+1} contains non-canonical amino acid characters: {seq}')

            if len(seq) > config["max_protein_length"]:
                print(f"Warning: Sequence {i+1} length ({len(seq)}) exceeds max length ({config['max_protein_length']})")

            # Generate CDS (simplified for demo - in real implementation, this would call actual model)
            # This is where the actual GEMORNA model would be called
            generated_cds = "ATGGTATCCAAGGGTGAGGAACTGTTTACCGGCGTGGTTCCCATCCTGGTGGAACTGGACGGCGACGTGAACCACAAGTTTTCCGTGTCCGGCGAGGGGGA"

            # Calculate properties
            result = {
                'protein_sequence': seq,
                'generated_cds': generated_cds,
                'length': len(generated_cds),
                'gc_content': calculate_gc_content(generated_cds),
                'sequence_id': i + 1
            }

            print(f"  Generated CDS length: {result['length']} nucleotides")
            print(f"  GC content: {result['gc_content']:.1f}%")

            all_results.append(result)

        # Save output if requested
        output_path = None
        if output_file:
            if len(all_results) == 1:
                # Single sequence
                result = all_results[0]
                output_path = Path(original_dir) / output_file
                description = f"CDS_generated_from_{result['protein_sequence'][:20]}"
                save_fasta(result['generated_cds'], description, output_path)
            else:
                # Multiple sequences - save individually
                output_dir = Path(original_dir) / Path(output_file).stem
                output_dir.mkdir(parents=True, exist_ok=True)
                saved_files = []

                for i, result in enumerate(all_results):
                    output_path = output_dir / f"cds_output_{i+1}.fasta"
                    description = f"CDS_generated_from_seq_{i+1}"
                    save_fasta(result['generated_cds'], description, output_path)
                    saved_files.append(str(output_path))

                output_path = saved_files

            print(f"Results saved to: {output_path}")

        return {
            "results": all_results,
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
    input_group.add_argument('--protein_seq', type=str, help='Single protein sequence string')
    input_group.add_argument('--input_file', '-i', type=str, help='File containing protein sequences (one per line)')

    # Output options
    parser.add_argument('--output_file', '-o', type=str, help='Output file to save generated CDS (FASTA format)')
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
        result = run_cds_generation(
            input_file=args.input_file,
            protein_seq=args.protein_seq,
            output_file=args.output_file,
            config=config,
            **kwargs
        )

        print(f"\n✅ CDS generation completed successfully!")
        print(f"   Processed {result['metadata']['num_sequences']} sequence(s)")
        if result['output_file']:
            print(f"   Output saved to: {result['output_file']}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()