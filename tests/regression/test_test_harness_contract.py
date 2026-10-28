import importlib.util
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "tests"))


def load(name):
    path = PROJECT_ROOT / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"audit_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_submit_api_failure_is_not_reported_as_pass(monkeypatch):
    module = load("submit_api_test")
    tools = module.mcp._tool_manager._tools
    monkeypatch.setattr(tools["submit_cds_generation"], "fn", lambda **kwargs: {"status": "submitted", "job_id": "failed-job"})
    monkeypatch.setattr(tools["get_job_status"], "fn", lambda job_id: {"status": "failed", "error": "boom"})
    monkeypatch.setattr(tools["get_job_result"], "fn", lambda job_id: {"status": "error"})
    monkeypatch.setattr(module.time, "sleep", lambda _: None)
    ok, detail = module.test_submit_cds_generation()
    assert ok is False, detail
    assert "failed" in str(detail).lower() or "boom" in str(detail).lower()


def test_cancel_failure_is_not_reported_as_pass(monkeypatch):
    module = load("submit_api_test")
    tools = module.mcp._tool_manager._tools
    monkeypatch.setattr(tools["submit_cds_generation"], "fn", lambda **kwargs: {"status": "submitted", "job_id": "running-job"})
    monkeypatch.setattr(tools["cancel_job"], "fn", lambda job_id: {"status": "error", "error": "not running"})
    monkeypatch.setattr(tools["get_job_status"], "fn", lambda job_id: {"status": "running"})
    ok, detail = module.test_cancel_job()
    assert ok is False, detail
    assert "error" in str(detail).lower()


def test_submission_only_is_not_reported_as_full_pass(monkeypatch):
    module = load("submit_api_test")
    tools = module.mcp._tool_manager._tools
    monkeypatch.setattr(tools["submit_utr5_generation"], "fn", lambda **kwargs: {"status": "submitted", "job_id": "failed-later"})
    monkeypatch.setattr(tools["get_job_status"], "fn", lambda job_id: {"job_id": job_id, "status": "failed"})
    monkeypatch.setattr(tools["get_job_result"], "fn", lambda job_id: {"status": "error"})
    monkeypatch.setattr(module.time, "sleep", lambda _: None)
    ok, detail = module.test_submit_utr5_generation()
    assert ok is False, detail
