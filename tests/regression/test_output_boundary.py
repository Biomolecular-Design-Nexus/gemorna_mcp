import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
import cds_generation
import utr5_generation

ROOT = Path("/data1024/macromnex/evidence/gemorna_mcp/artifacts/testing/boundary")


def test_rejects_absolute_path_outside_output_root(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMORNA_OUTPUT_ROOT", str(ROOT))
    with pytest.raises(ValueError, match="outside output root"):
        cds_generation.run_cds_generation(
            protein_seq="MVSKGEEL",
            output_file="/tmp/gemorna-should-not-write.fasta",
            config={"device": "cpu", "allow_mock": True},
        )


def test_rejects_relative_traversal(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMORNA_OUTPUT_ROOT", str(ROOT))
    with pytest.raises(ValueError, match="outside output root"):
        utr5_generation.run_utr5_generation(
            utr_length="short",
            output_file="../../escape.fasta",
            config={"device": "cpu", "allow_mock": True},
        )


def test_allows_path_inside_output_root(monkeypatch):
    monkeypatch.setenv("GEMORNA_OUTPUT_ROOT", str(ROOT))
    result = cds_generation.run_cds_generation(
        protein_seq="MVSKGEEL",
        output_file=str(ROOT / "nested" / "ok.fasta"),
        config={"device": "cpu", "allow_mock": True},
    )
    assert Path(result["output_file"]).is_file()
    assert Path(result["output_file"]).resolve().is_relative_to(ROOT.resolve())
