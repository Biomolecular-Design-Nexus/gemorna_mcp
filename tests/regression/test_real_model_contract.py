import contextlib
import ast
import importlib
import io
import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = PROJECT_ROOT / "scripts"


def make_fake_upstream(tmp_path):
    upstream = tmp_path / "GEMORNA"
    (upstream / "src").mkdir(parents=True)
    (upstream / "checkpoints").mkdir()
    (upstream / "vocab").mkdir()
    (upstream / "src" / "generate.py").write_text("# probe\n")
    (upstream / "src" / "main_pred5UTR.py").write_text("# probe\n")
    (upstream / "src" / "main_pred3UTR.py").write_text("# probe\n")
    for name in ["gemorna_cds.pt", "gemorna_5utr.pt", "gemorna_3utr.pt", "5utr.pt", "3utr.pt"]:
        (upstream / "checkpoints" / name).write_bytes(b"probe")
    return upstream


def test_generation_reports_real_model_execution(monkeypatch, tmp_path):
    upstream = make_fake_upstream(tmp_path)
    monkeypatch.setenv("GEMORNA_UPSTREAM_DIR", str(upstream))
    sys.path.insert(0, str(SCRIPTS))
    module = importlib.import_module("cds_generation")
    capability = getattr(module, "execution_capability", None)
    assert capability is not None, "generation must expose explicit execution capability"
    assert callable(capability)
    result = capability("cds")
    assert result["real_model_available"] is True
    assert result["mode"] == "real"
    assert "mock" not in result["mode"].lower()


def test_generation_stdout_is_protocol_clean(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMORNA_UPSTREAM_DIR", str(tmp_path / "missing"))
    sys.path.insert(0, str(SCRIPTS))
    module = importlib.import_module("utr5_generation")
    fn = getattr(module, "run_utr5_generation", None)
    assert fn is not None
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            fn(utr_length="short", num_variants=1, output_file=None, config={"device": "cpu"})
        except Exception:
            pass
    assert out.getvalue() == "", f"non-protocol stdout: {out.getvalue()!r}"


def test_science_invariants_exist():
    sys.path.insert(0, str(SCRIPTS))
    module = importlib.import_module("cds_generation")
    check = getattr(module, "validate_cds_for_protein", None)
    assert check is not None, "CDS validation must be exposed"
    assert check("ATGGCTGCTTAA", "MAA") is True
    assert check("ATGGCT", "MAA") is False
    assert check("ATGGCTGCTTAA", "AAAA") is False


def test_prediction_parses_real_upstream_stdout():
    sys.path.insert(0, str(SCRIPTS))
    module = importlib.import_module("utr5_prediction")
    parse = getattr(module, "parse_prediction", None)
    assert parse is not None
    assert parse("TACGTTTTGACCTTCGTTCATTTTG 5.91\n") == 5.91
    assert module.execution_capability("pred5")["mode"] == "real"


def test_prediction_returns_without_chdir_bookkeeping(monkeypatch):
    sys.path.insert(0, str(SCRIPTS))
    module = importlib.import_module("utr5_prediction")
    monkeypatch.setattr(module, "execution_capability", lambda mode="pred5": {
        "mode": "real", "real_model_available": True, "missing": []
    })
    monkeypatch.setattr(module, "run_upstream", lambda *a, **k: "UACGUUUUGACCUUCGUUCAUUUUG 5.91\n")
    result = module.run_utr5_prediction(sequence="UACGUUUUGACCUUCGUUCAUUUUG", config={"device": "cpu"})
    assert result["results"][0]["prediction_score"] == 5.91


def test_adapter_generates_distinct_variants_with_explicit_real_mode():
    sys.path.insert(0, str(SCRIPTS))
    module = importlib.import_module("lib.gemorna_adapter")
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(module, "execution_capability", lambda mode: {
        "mode": "real", "real_model_available": True, "missing": []
    })
    seqs = iter([
        "Generated UTR:\nAGGGTCCCTAAAGATCACTCTCATTGCAGCTGATGCGCCACC\n",
        "Generated UTR:\nAGGGTATATGTGAGACTGGTCGTACGTGTGCGGCACGGACTGAGTGTGAATGCCACC\n",
    ])
    monkeypatch.setattr(module, "run_upstream", lambda *a, **k: next(seqs))
    variants = module.generate_variants("5utr", num_variants=2, utr_length="short", device="cpu")
    monkeypatch.undo()
    assert variants[0] != variants[1]


def test_model_scripts_never_print_to_stdout():
    offenders = []
    for path in sorted(SCRIPTS.glob("*.py")):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                keywords = {kw.arg for kw in node.keywords}
                if "file" not in keywords:
                    offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []
