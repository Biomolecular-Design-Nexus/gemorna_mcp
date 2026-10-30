import json
import sys
import time
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC = PROJECT_ROOT / "src"
TEST_ROOT = Path("/data1024/macromnex/tmp/gemorna_mcp/regression")
sys.path.insert(0, str(SRC))
from jobs.manager import JobManager


def wait_terminal(manager, job_id, timeout=10):
    deadline = time.time() + timeout
    seen = []
    while time.time() < deadline:
        status = manager.get_job_status(job_id)
        seen.append(status)
        if status.get("status") in {"completed", "failed", "cancelled"}:
            return status, seen
        time.sleep(0.05)
    raise AssertionError(f"job did not terminate: {seen}")


def test_job_uses_current_interpreter_and_data_root(tmp_path):
    manager = JobManager(jobs_dir=TEST_ROOT / "default")
    assert manager.python_executable == sys.executable
    assert manager.jobs_dir == (TEST_ROOT / "default").resolve()


def test_batch_sequences_are_written_to_supported_input_file(tmp_path):
    manager = JobManager(jobs_dir=TEST_ROOT / "batch")
    script = tmp_path / "scripts" / "cds_generation.py"
    script.parent.mkdir()
    script.write_text("")
    job = manager.submit_job(
        script_path=str(script),
        args={"protein_sequences": ["MVSKGEEL", "MALWMRLL"], "device": "cpu"},
        job_name="batch",
    )
    wait_terminal(manager, job["job_id"], timeout=10)
    metadata = manager._load_metadata(job["job_id"])
    command = manager._build_command(metadata, manager.jobs_dir / job["job_id"])
    assert "--protein_sequences" not in command
    input_arg = command[command.index("--input_file") + 1]
    assert Path(input_arg).read_text().splitlines() == ["MVSKGEEL", "MALWMRLL"]
    assert not any(arg == "--output_dir" for arg in command)


def test_unsupported_script_arguments_are_rejected_before_spawn(tmp_path):
    manager = JobManager(jobs_dir=TEST_ROOT / "reject")
    with pytest.raises(ValueError, match="unsupported job argument"):
        manager.submit_job(
            script_path=str(PROJECT_ROOT / "scripts" / "utr5_generation.py"),
            args={"output_dir": "results/x"},
            job_name="bad-args",
        )


def test_script_result_json_is_returned_and_status_records_artifacts(tmp_path):
    manager = JobManager(jobs_dir=TEST_ROOT / "result")
    script = tmp_path / "scripts" / "fake.py"
    script.parent.mkdir()
    script.write_text(
        "import argparse,json\n"
        "p=argparse.ArgumentParser(); p.add_argument('--output_file'); p.add_argument('--result_json'); a=p.parse_args()\n"
        "open(a.output_file,'w').write('artifact')\n"
        "json.dump({'ok': True, 'artifact': a.output_file}, open(a.result_json,'w'))\n"
    )
    job = manager.submit_job(str(script), {}, "result-contract")
    status, _ = wait_terminal(manager, job["job_id"])
    assert status["status"] == "completed"
    result = manager.get_job_result(job["job_id"])
    assert result["status"] == "success"
    assert result["result"]["ok"] is True


def test_concurrent_jobs_always_reach_terminal_state(tmp_path):
    manager = JobManager(jobs_dir=TEST_ROOT / "concurrent")
    script = tmp_path / "scripts" / "sleepy.py"
    script.parent.mkdir()
    script.write_text("import argparse,time\np=argparse.ArgumentParser();p.add_argument('--output_file');p.add_argument('--result_json');a=p.parse_args()\ntime.sleep(.2)\nopen(a.output_file,'w').write('ok')\nimport json;json.dump({'ok':1},open(a.result_json,'w'))\n")
    jobs = [manager.submit_job(str(script), {}, f"job-{i}") for i in range(4)]
    statuses = [wait_terminal(manager, j["job_id"], timeout=15)[0]["status"] for j in jobs]
    assert statuses == ["completed"] * 4


def test_real_project_script_job_returns_structured_result(tmp_path):
    manager = JobManager(jobs_dir=TEST_ROOT / "real")
    job = manager.submit_job(
        str(PROJECT_ROOT / "scripts" / "utr5_generation.py"),
        {"utr_length": "short", "num_variants": 1, "device": "cpu"},
        "real-script-result",
    )
    status, _ = wait_terminal(manager, job["job_id"], timeout=30)
    assert status["status"] == "completed", manager.get_job_log(job["job_id"])
    result = manager.get_job_result(job["job_id"])
    assert result["status"] == "success"
    assert result["result"]["results"]
    output_file = result["result"]["output_file"]
    assert isinstance(output_file, str)
    assert Path(output_file).is_file()


@pytest.mark.parametrize("script,sequences", [
    ("utr5_prediction.py", ["UACGUUUUGACCUUCGUUCAUUUUG", "GGGAAACCCUUUGCCCAAAG"]),
    ("utr3_prediction.py", ["UGUCCCCGGGUCUUCCGGUCCCCAAAGGGGU", "AAAUUUGGGUCCCAAUAAA"]),
])
def test_real_prediction_batch_returns_structured_result(tmp_path, script, sequences):
    manager = JobManager(jobs_dir=TEST_ROOT / f"batch-{script}")
    job = manager.submit_job(
        str(PROJECT_ROOT / "scripts" / script),
        {"sequences": sequences, "device": "cpu"},
        f"batch-{script}",
    )
    status, _ = wait_terminal(manager, job["job_id"], timeout=60)
    assert status["status"] == "completed", manager.get_job_log(job["job_id"])
    result = manager.get_job_result(job["job_id"])
    assert result["status"] == "success"
    assert len(result["result"]["results"]) == 2


def test_same_named_batch_jobs_have_isolated_output_directories():
    manager = JobManager(jobs_dir=TEST_ROOT / "isolation")
    script = PROJECT_ROOT / "scripts" / "cds_generation.py"
    args = {"protein_sequences": ["MVSK", "MALW"], "device": "cpu"}
    first = manager.submit_job(str(script), args, "first")
    second = manager.submit_job(str(script), args, "second")
    first_status, _ = wait_terminal(manager, first["job_id"], timeout=60)
    second_status, _ = wait_terminal(manager, second["job_id"], timeout=60)
    assert first_status["status"] == "completed"
    assert second_status["status"] == "completed"
    first_result = manager.get_job_result(first["job_id"])["result"]
    second_result = manager.get_job_result(second["job_id"])["result"]
    first_dir = manager.jobs_dir / first["job_id"]
    second_dir = manager.jobs_dir / second["job_id"]
    for path in first_result["output_file"]:
        assert Path(path).resolve().is_relative_to(first_dir)
        assert Path(path).is_file()
    for path in second_result["output_file"]:
        assert Path(path).resolve().is_relative_to(second_dir)
        assert Path(path).is_file()


def test_server_submit_tools_do_not_forward_output_dir(monkeypatch, tmp_path):
    sys.path.insert(0, str(SRC))
    import server
    captured = {}

    def fake_submit(script_path, args, job_name=None):
        captured.update({"args": args, "job_name": job_name})
        return {"status": "submitted", "job_id": "test"}

    monkeypatch.setattr(server.job_manager, "submit_job", fake_submit)
    server.mcp._tool_manager._tools["submit_utr5_generation"].fn()
    assert "output_dir" not in captured["args"]


def test_server_preserves_batch_sequence_lists(monkeypatch):
    sys.path.insert(0, str(SRC))
    import server
    captured = {}

    def fake_submit(script_path, args, job_name=None):
        captured.update(args)
        return {"status": "submitted", "job_id": "test"}

    monkeypatch.setattr(server.job_manager, "submit_job", fake_submit)
    server.mcp._tool_manager._tools["submit_cds_generation"].fn(
        protein_sequences=["MVSKGEEL", "MALWMRLL"]
    )
    assert captured["protein_sequences"] == ["MVSKGEEL", "MALWMRLL"]


@pytest.mark.parametrize("tool_name,file_key,arg_key", [
    ("submit_cds_generation", "protein_file", "protein_sequences"),
    ("submit_utr5_prediction", "utr5_file", "sequences"),
    ("submit_utr3_prediction", "utr3_file", "sequences"),
])
def test_submit_file_input_is_callable_without_list_argument(tool_name, file_key, arg_key):
    sys.path.insert(0, str(SRC))
    import server
    tool = server.mcp._tool_manager._tools[tool_name]
    schema = tool.parameters
    assert arg_key not in schema.get("required", [])
    assert "input_file" in schema["properties"]
