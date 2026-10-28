import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable


def test_setup_script_probes_environment_without_mutating(tmp_path):
    script = PROJECT_ROOT / "quick_setup.sh"
    env = os.environ.copy()
    env["GEMORNA_UPSTREAM_DIR"] = str(tmp_path / "missing-upstream")
    env["GEMORNA_MODEL_DIR"] = str(tmp_path / "missing-models")
    result = subprocess.run(
        ["bash", str(script), "--check"],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode != 0
    assert "missing" in (result.stderr + result.stdout).lower()
