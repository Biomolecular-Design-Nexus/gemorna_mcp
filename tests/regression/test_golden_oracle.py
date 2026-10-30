"""Golden checks against the fixed upstream GEMORNA CLI.

Reference values were produced by RainaBio/GEMORNA@3bba88e on CPU
on 2026-10-30. Prediction is deterministic for the fixed weights.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = PROJECT_ROOT / "scripts"
UPSTREAM = Path(os.environ.get(
    "GEMORNA_UPSTREAM_DIR",
    "/data1024/macromnex/evidence/gemorna_mcp/artifacts/upstream/RainaBio-GEMORNA",
))
PYTHON = sys.executable

GOLDEN = {
    "5utr": [
        ("UACGUUUUGACCUUCGUUCAUUUUG", 5.91),
        ("AGUCAAGCUUGUCAGCUGGAAUUC", 5.88),
        ("GGUACCAAGCUUGUCAGCUGGAAUUC", 6.00),
    ],
    "3utr": [
        ("UGUCCCCGGGUCUUCCGGUCCCCAAAGGGGU", 2.48),
        ("AAUAAAAUGUCCCCGGGUCUUCCAACGGACUGG", 2.40),
    ],
}


def require_upstream():
    if not (UPSTREAM / "src" / "generate.py").is_file():
        pytest.skip("verified upstream checkout is not available")


def upstream_prediction(mode, sequence):
    script = "main_pred5UTR.py" if mode == "5utr" else "main_pred3UTR.py"
    checkpoint = "checkpoints/5utr.pt" if mode == "5utr" else "checkpoints/3utr.pt"
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": ""}
    result = subprocess.run(
        [PYTHON, f"src/{script}", "--ckpt_path", checkpoint, "--sequence", sequence],
        cwd=UPSTREAM,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stderr
    return float(result.stdout.strip().splitlines()[-1].split()[-1])


@pytest.mark.parametrize("mode", ["5utr", "3utr"])
def test_wrapper_prediction_matches_upstream_cli(mode):
    require_upstream()
    sys.path.insert(0, str(SCRIPTS))
    if mode == "5utr":
        from utr5_prediction import run_utr5_prediction as run
    else:
        from utr3_prediction import run_utr3_prediction as run

    for sequence, expected in GOLDEN[mode]:
        assert upstream_prediction(mode, sequence) == expected
        actual = run(sequence=sequence, config={"device": "cpu"})
        assert actual["metadata"]["execution_mode"] == "real"
        assert actual["metadata"]["mock_used"] is False
        assert actual["results"][0]["prediction_score"] == expected


def test_real_cds_translates_back_to_input_protein():
    require_upstream()
    sys.path.insert(0, str(SCRIPTS))
    from cds_generation import run_cds_generation, validate_cds_for_protein

    for protein in ["MVSKGEEL", "MALWMRLL"]:
        result = run_cds_generation(protein_seq=protein, config={"device": "cpu"})
        assert result["metadata"]["execution_mode"] == "real"
        sequence = result["results"][0]["generated_cds"]
        assert validate_cds_for_protein(sequence, protein), sequence
