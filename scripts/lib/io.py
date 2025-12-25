"""
Shared I/O functions for GEMORNA MCP scripts.

These are extracted and simplified from repo code to minimize dependencies.
"""

from pathlib import Path
from typing import Union, Any, List, Dict
import json
import pickle


def load_json(file_path: Union[str, Path]) -> dict:
    """Load JSON file."""
    with open(file_path) as f:
        return json.load(f)


def save_json(data: dict, file_path: Union[str, Path]) -> None:
    """Save data to JSON file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)


def load_pickle(file_path: Union[str, Path]) -> Any:
    """Load pickle file."""
    with open(file_path, 'rb') as f:
        return pickle.load(f)


def save_pickle(data: Any, file_path: Union[str, Path]) -> None:
    """Save data to pickle file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'wb') as f:
        pickle.dump(data, f)


def load_sequences(file_path: Union[str, Path]) -> List[str]:
    """Load sequences from text file (one per line)."""
    with open(file_path, 'r') as f:
        return [line.strip() for line in f if line.strip()]


def save_sequences(sequences: List[str], file_path: Union[str, Path]) -> None:
    """Save sequences to text file (one per line)."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        for seq in sequences:
            f.write(f"{seq}\n")


def save_fasta(sequence: str, description: str, output_path: Union[str, Path]) -> None:
    """Save single sequence to FASTA format."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        f.write(f">{description}\n")
        f.write(f"{sequence}\n")


def save_fasta_multiple(sequences: List[str], descriptions: List[str], output_path: Union[str, Path]) -> None:
    """Save multiple sequences to FASTA format."""
    if len(sequences) != len(descriptions):
        raise ValueError("Number of sequences and descriptions must match")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        for seq, desc in zip(sequences, descriptions):
            f.write(f">{desc}\n")
            f.write(f"{seq}\n")


def load_fasta(file_path: Union[str, Path]) -> Dict[str, str]:
    """Load FASTA file into dictionary {description: sequence}."""
    sequences = {}
    current_desc = None
    current_seq = []

    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('>'):
                if current_desc is not None:
                    sequences[current_desc] = ''.join(current_seq)
                current_desc = line[1:]  # Remove '>'
                current_seq = []
            elif line:
                current_seq.append(line)

        # Don't forget the last sequence
        if current_desc is not None:
            sequences[current_desc] = ''.join(current_seq)

    return sequences


def save_analysis_text(analysis: Dict[str, Any], output_path: Union[str, Path], title: str = "Analysis Results") -> None:
    """Save analysis results to formatted text file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        f.write(f"{title}\n")
        f.write("=" * len(title) + "\n")
        for key, value in analysis.items():
            f.write(f"{key}: {value}\n")