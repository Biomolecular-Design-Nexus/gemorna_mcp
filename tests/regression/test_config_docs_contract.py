import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_utr_length_config_matches_runtime_defaults():
    import sys
    sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
    import utr5_generation
    import utr3_generation
    for script, name in [(utr5_generation, "utr5_generation_config.json"), (utr3_generation, "utr3_generation_config.json")]:
        cfg = json.loads((PROJECT_ROOT / "configs" / name).read_text())
        assert cfg["length_targets"] == script.DEFAULT_CONFIG["length_targets"]


def test_readme_does_not_claim_mock_prediction_fields():
    text = (PROJECT_ROOT / "README.md").read_text()
    assert "Stability score" not in text
    assert "mRNA half-life" not in text


def test_primary_docs_match_current_lengths_and_sample_counts():
    readme = (PROJECT_ROOT / "README.md").read_text()
    clean = (PROJECT_ROOT / "README_CLEAN_SCRIPTS.md").read_text()
    assert '"short" (35nt), "medium" (75nt), "long" (120nt)' in readme
    assert 'long (~75nt)' in clean
    assert '| `sample_5utr_sequences.txt` | 6 sequences' in readme
    assert '| `sample_3utr_sequences.txt` | 6 sequences' in readme


def test_primary_docs_match_current_tool_contract():
    import sys
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from server import mcp
    names = set(mcp._tool_manager._tools)
    readme = (PROJECT_ROOT / "README.md").read_text()
    assert len(names) == 17
    assert all(name in readme for name in names)
    assert "`output_dir`" not in readme
    assert "Either protein_sequences or input_file is required" in (PROJECT_ROOT / "src" / "reports" / "step6_mcp_tools.md").read_text()


def test_primary_docs_use_verified_paths_and_upstream():
    readme = (PROJECT_ROOT / "README.md").read_text()
    clean = (PROJECT_ROOT / "README_CLEAN_SCRIPTS.md").read_text()
    assert "repo/GEMORNA" not in readme
    assert "Kuanhao-Liu/GEMORNA" not in readme
    assert "RainaBio/GEMORNA" in readme
    assert "repo/GEMORNA/" not in clean
    assert "output_dir" not in (PROJECT_ROOT / "src" / "reports" / "step6_mcp_tools.md").read_text()


def test_master_config_reflects_verified_storage_and_readiness():
    config = json.loads((PROJECT_ROOT / "configs" / "master_config.json").read_text())
    output_directory = Path(config["global_settings"]["output_directory"])
    assert output_directory.is_absolute()
    assert output_directory.resolve().is_relative_to(Path("/data1024"))
    assert config["_status"]["verification_pending"] is False
    assert config["_status"]["mcp_ready"] is True
    assert config["_status"]["host_cli_validation"] == "claude:PASS; gemini:PASS"


def test_historical_step6_note_does_not_claim_unbounded_or_mock_success():
    text = (PROJECT_ROOT / "src" / "STEP6_COMPLETION.md").read_text()
    assert "Unlimited parallel" not in text
    assert "Fallback to mock functionality" not in text
    assert "allow_mock=True" in text
    assert "not a production-readiness claim" in text
