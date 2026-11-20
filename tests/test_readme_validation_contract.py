"""README validation snippet must name functions that exist."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_readme_uses_existing_validation_functions():
    readme = (ROOT / "README.md").read_text()
    assert "validate_sequence(" not in readme
    assert "validate_protein_sequence" in readme
    assert "validate_nucleotide_sequence" in readme
