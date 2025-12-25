"""
Shared utility functions for GEMORNA MCP scripts.

These are extracted and simplified from repo code to minimize dependencies.
"""

import os
import sys
import platform
from pathlib import Path
from typing import List, Set, Dict, Any


def get_repo_path() -> Path:
    """Get the repo path relative to any script."""
    # Assumes scripts are in scripts/ directory
    return Path(__file__).parent.parent.parent / "repo" / "GEMORNA"


def calculate_gc_content(sequence: str) -> float:
    """Calculate GC content percentage."""
    if not sequence:
        return 0.0
    sequence = sequence.upper()
    gc_count = sequence.count('G') + sequence.count('C')
    return (gc_count / len(sequence)) * 100


def calculate_au_content(sequence: str) -> float:
    """Calculate AU content percentage."""
    if not sequence:
        return 0.0
    sequence = sequence.upper().replace('T', 'U')
    au_count = sequence.count('A') + sequence.count('U')
    return (au_count / len(sequence)) * 100


def normalize_sequence(sequence: str, rna: bool = True) -> str:
    """Normalize nucleotide sequence to uppercase and consistent format.

    Args:
        sequence: Input nucleotide sequence
        rna: If True, convert T to U; if False, convert U to T

    Returns:
        Normalized sequence
    """
    sequence = sequence.upper().strip()
    if rna:
        return sequence.replace('T', 'U')
    else:
        return sequence.replace('U', 'T')


def validate_protein_sequence(sequence: str) -> bool:
    """Validate protein sequence contains only canonical amino acids.

    Args:
        sequence: Protein sequence to validate

    Returns:
        True if valid, False otherwise
    """
    canonical_aa = set("ACDEFGHIKLMNPQRSTVWY*")
    return all(residue in canonical_aa for residue in sequence.upper())


def validate_nucleotide_sequence(sequence: str, allow_ambiguous: bool = True) -> bool:
    """Validate nucleotide sequence.

    Args:
        sequence: Nucleotide sequence to validate
        allow_ambiguous: If True, allow ambiguous nucleotides (N, R, Y, etc.)

    Returns:
        True if valid, False otherwise
    """
    sequence = sequence.upper().replace('T', 'U')

    if allow_ambiguous:
        valid_nucleotides = set('ACGUNRYKMSWBDHV')
    else:
        valid_nucleotides = set('ACGUN')

    return all(base in valid_nucleotides for base in sequence)


def has_noncanonical_amino_acids(protein_seq: str) -> bool:
    """Check if protein sequence contains non-canonical amino acids.

    This is extracted from the original use case validation logic.
    """
    canonical = set("ACDEFGHIKLMNPQRSTVWY*")  # 20 standard AA + stop
    return any(residue not in canonical for residue in protein_seq.upper())


def count_pattern_occurrences(sequence: str, pattern: str) -> int:
    """Count occurrences of a pattern in sequence."""
    sequence = sequence.upper()
    pattern = pattern.upper()
    count = 0
    start = 0
    while True:
        pos = sequence.find(pattern, start)
        if pos == -1:
            break
        count += 1
        start = pos + 1
    return count


def find_polya_signals(sequence: str) -> List[str]:
    """Find polyadenylation signals in 3' UTR sequence."""
    sequence = sequence.upper().replace('T', 'U')
    polya_signals = ['AAUAAA', 'AUUAAA', 'AGUAAA', 'AAUAAC', 'AAUACA']
    found = []
    for signal in polya_signals:
        if signal in sequence:
            found.append(signal)
    return found


def count_au_rich_elements(sequence: str) -> int:
    """Count AU-rich elements in 3' UTR sequence."""
    sequence = sequence.upper().replace('T', 'U')
    au_patterns = ['AUUUA', 'UAUUUAU', 'AUUUAUUUA']
    total_count = 0
    for pattern in au_patterns:
        total_count += count_pattern_occurrences(sequence, pattern)
    return total_count


def set_locale_encoding():
    """Set locale encoding to UTF-8.

    This is required by the original GEMORNA repo and extracted from all use cases.
    """
    import locale

    def getpreferredencoding(do_setlocale=True):
        return "UTF-8"

    locale.getpreferredencoding = getpreferredencoding


def setup_repo_path():
    """Add repo path to system path for importing GEMORNA modules.

    Returns:
        Path: The repo source path that was added
    """
    repo_path = get_repo_path() / "src"
    if str(repo_path) not in sys.path:
        sys.path.insert(0, str(repo_path))
    return repo_path


def get_platform_module():
    """Import platform-specific shared module from GEMORNA.

    This function handles the platform-specific import logic that's
    common across all use cases. Lazy loading to minimize startup time.

    Returns:
        Module: Platform-specific module or None if import fails
    """
    setup_repo_path()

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


def create_temp_workdir(original_dir: str, repo_dir: Path):
    """Context manager for temporarily changing to repo directory.

    This is a common pattern in the original use cases where scripts
    need to change to the repo directory for relative paths to work.
    """

    class WorkdirContext:
        def __enter__(self):
            os.chdir(repo_dir)
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            os.chdir(original_dir)

    return WorkdirContext()


# Inlined vocabularies and constants from config.py and helper.py
VOCAB = {'[PAD]': 0, 'A': 5, 'U': 6, 'G': 7, 'C': 8, 'N': 9}
KERNEL_SIZES_5UTR = [5, 10, 30, 50]
KERNEL_SIZES_3UTR = [2, 4, 6, 8, 10]


def tokenize_sequence(seq: str) -> List[int]:
    """Tokenize nucleotide sequence using GEMORNA vocabulary.

    Args:
        seq: Nucleotide sequence to tokenize

    Returns:
        List of token IDs
    """
    seq = normalize_sequence(seq, rna=True)
    return [VOCAB.get(c, VOCAB['N']) for c in seq]


def calculate_sequence_stats(sequence: str) -> Dict[str, Any]:
    """Calculate comprehensive sequence statistics.

    Args:
        sequence: Nucleotide sequence

    Returns:
        Dictionary with sequence statistics
    """
    sequence = normalize_sequence(sequence, rna=True)

    stats = {
        'length': len(sequence),
        'gc_content': calculate_gc_content(sequence),
        'au_content': calculate_au_content(sequence),
        'composition': {
            'A': sequence.count('A'),
            'U': sequence.count('U'),
            'G': sequence.count('G'),
            'C': sequence.count('C'),
            'N': sequence.count('N')
        }
    }

    # Add percentage composition
    if stats['length'] > 0:
        stats['composition_percent'] = {
            base: (count / stats['length']) * 100
            for base, count in stats['composition'].items()
        }
    else:
        stats['composition_percent'] = {base: 0.0 for base in 'AUGCN'}

    return stats


def estimate_translation_efficiency(utr5_sequence: str, prediction_score: float) -> str:
    """Estimate translation efficiency from 5' UTR properties.

    Args:
        utr5_sequence: 5' UTR sequence
        prediction_score: Model prediction score (0-1)

    Returns:
        Translation efficiency category: 'High', 'Medium', or 'Low'
    """
    if prediction_score > 0.7:
        return 'High'
    elif prediction_score > 0.4:
        return 'Medium'
    else:
        return 'Low'


def estimate_mrna_stability(utr3_sequence: str, stability_score: float, au_rich_count: int = 0) -> str:
    """Estimate mRNA half-life from 3' UTR properties.

    Args:
        utr3_sequence: 3' UTR sequence
        stability_score: Stability score (0-1)
        au_rich_count: Number of AU-rich elements

    Returns:
        Half-life category: 'Long', 'Medium', or 'Short'
    """
    if stability_score > 0.7 and au_rich_count == 0:
        return 'Long'
    elif au_rich_count <= 1:
        return 'Medium'
    else:
        return 'Short'