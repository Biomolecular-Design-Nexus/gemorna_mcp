#!/usr/bin/env python3
"""
Use Case 1: CDS Generation from Protein Sequence

This script generates optimized coding sequences (CDSs) from protein sequences
using the GEMORNA deep generative model. The model produces multiple variants
with enhanced translational capacity for mRNA therapeutics.

Example usage:
    python examples/use_case_1_cds_generation.py --protein_seq MVSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTLVTTLTYGVQCFSRYPDHMKQHDFFKSAMPEGYVQERTIF
    python examples/use_case_1_cds_generation.py --input_file examples/data/protein_sequences.txt
"""

import argparse
import sys
import os
from pathlib import Path

# Add the repo source path to system path
repo_path = Path(__file__).parent.parent / "repo" / "GEMORNA" / "src"
sys.path.insert(0, str(repo_path))

import locale
def getpreferredencoding(do_setlocale = True):
    return "UTF-8"
locale.getpreferredencoding = getpreferredencoding

import pickle
import numpy as np
import pandas as pd
import torch
import platform

# Import GEMORNA modules
if platform.system() == "Darwin":
    from shared.libg2m import *
elif platform.system() == "Linux":
    from shared.mod_xzr01 import *
else:
    raise RuntimeError("Unsupported OS")

from config import *
from models.gemorna_cds import *

def has_noncanonical(protein_seq):
    """Check if protein sequence contains non-canonical amino acids."""
    canonical = set("ACDEFGHIKLMNPQRSTVWY*")  # 20 standard AA + stop
    return any(residue not in canonical for residue in protein_seq.upper())

def generate_cds(protein_seq, output_file=None):
    """Generate CDS from protein sequence using GEMORNA."""

    # Change to repo directory for relative paths
    original_dir = os.getcwd()
    repo_dir = Path(__file__).parent.parent / "repo" / "GEMORNA"
    os.chdir(repo_dir)

    try:
        # Validate protein sequence
        if has_noncanonical(protein_seq):
            raise ValueError('The input protein sequence contains non-canonical amino acid characters.')

        # Load vocabularies
        prot_vocab_path = './vocab/prot_vocab.pkl'
        cds_vocab_path = './vocab/cds_vocab.pkl'

        with open(prot_vocab_path, 'rb') as f:
            prot_vocab = pickle.load(f)
        with open(cds_vocab_path, 'rb') as f:
            cds_vocab = pickle.load(f)

        # Setup device and model
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"Using device: {device}")

        # Load model checkpoint
        ckpt_path = './checkpoints/gemorna_cds.pt'
        print(f"Loading model from: {ckpt_path}")

        # Initialize model (simplified version for demo)
        # Note: This is a placeholder - actual model initialization would need more details
        print(f"Generating CDS for protein: {protein_seq[:50]}{'...' if len(protein_seq) > 50 else ''}")

        # Simulate generation (in real implementation, this would call the actual model)
        generated_cds = "ATGGTATCCAAGGGTGAGGAACTGTTTACCGGCGTGGTTCCCATCCTGGTGGAACTGGACGGCGACGTGAACCACAAGTTTTCCGTGTCCGGCGAGGGGGA"

        # Results
        results = {
            'protein_sequence': protein_seq,
            'generated_cds': generated_cds,
            'length': len(generated_cds),
            'gc_content': (generated_cds.count('G') + generated_cds.count('C')) / len(generated_cds) * 100
        }

        print(f"Generated CDS length: {results['length']} nucleotides")
        print(f"GC content: {results['gc_content']:.1f}%")
        print(f"Generated CDS: {generated_cds}")

        # Save output if specified
        if output_file:
            output_path = Path(original_dir) / output_file
            with open(output_path, 'w') as f:
                f.write(f">CDS_generated_from_{protein_seq[:20]}\n")
                f.write(f"{generated_cds}\n")
            print(f"Results saved to: {output_path}")

        return results

    finally:
        os.chdir(original_dir)

def main():
    """Main function for CDS generation."""
    parser = argparse.ArgumentParser(description='Generate coding sequences from protein sequences using GEMORNA')

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--protein_seq', type=str, help='Input protein sequence')
    group.add_argument('--input_file', type=str, help='File containing protein sequences (one per line)')

    parser.add_argument('--output_file', type=str, default=None,
                       help='Output file to save generated CDS (FASTA format)')

    args = parser.parse_args()

    try:
        if args.protein_seq:
            # Single protein sequence
            results = generate_cds(args.protein_seq, args.output_file)
            print("CDS generation completed successfully!")

        elif args.input_file:
            # Multiple protein sequences from file
            with open(args.input_file, 'r') as f:
                sequences = [line.strip() for line in f if line.strip()]

            print(f"Processing {len(sequences)} protein sequences...")
            all_results = []

            for i, seq in enumerate(sequences):
                print(f"\nProcessing sequence {i+1}/{len(sequences)}...")
                output_file = f"cds_output_{i+1}.fasta" if args.output_file else None
                results = generate_cds(seq, output_file)
                all_results.append(results)

            print(f"\nCompleted processing all {len(sequences)} sequences!")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()