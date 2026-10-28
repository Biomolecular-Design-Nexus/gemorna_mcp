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
