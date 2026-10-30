import json
import os
import signal
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC = PROJECT_ROOT / "src"
ROOT = Path("/data1024/macromnex/tmp/gemorna_mcp/cancel-regression")
sys.path.insert(0, str(SRC))
from jobs.manager import JobManager


def wait_for(predicate, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def write_long_script(path: Path, ignore_term: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    term = (
        "import signal\nsignal.signal(signal.SIGTERM, lambda *_: None)\n"
        if ignore_term else ""
    )
    path.write_text(
        "import argparse,json,os,subprocess,sys,time\n"
        + term
        + "p=argparse.ArgumentParser();p.add_argument('--output_file');p.add_argument('--result_json');a=p.parse_args()\n"
        + "child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
        + "open(os.path.join(os.path.dirname(a.result_json),'child.pid'),'w').write(str(child.pid))\n"
        + "time.sleep(2)\n"
        + "open(a.output_file,'w').write('ok')\n"
        + "json.dump({'ok':True},open(a.result_json,'w'))\n"
    )


def test_concurrent_metadata_writes_are_atomic(tmp_path):
    manager = JobManager(jobs_dir=ROOT / "metadata-race")
    barrier = threading.Barrier(8)
    errors = []

    def writer(index):
        try:
            barrier.wait(timeout=5)
            manager._save_metadata("race", {"job_id": "race", "status": f"s{index}"})
        except Exception as exc:
            errors.append(type(exc).__name__ + ": " + str(exc))

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert errors == []
    assert json.loads((manager.jobs_dir / "race" / "metadata.json").read_text())["job_id"] == "race"


def test_cancelled_status_is_not_overwritten_by_worker():
    manager = JobManager(jobs_dir=ROOT / "status")
    script = ROOT / "status" / "scripts" / "long.py"
    write_long_script(script, ignore_term=True)
    job = manager.submit_job(str(script), {}, "cancel-status")
    pid_file = manager.jobs_dir / job["job_id"] / "child.pid"
    assert wait_for(pid_file.exists)
    result = manager.cancel_job(job["job_id"])
    assert result["status"] == "success"
    time.sleep(2.5)
    status = manager.get_job_status(job["job_id"])
    assert status["status"] == "cancelled", status


def test_cancel_terminates_child_process_group():
    manager = JobManager(jobs_dir=ROOT / "process-group")
    script = ROOT / "process-group" / "scripts" / "long.py"
    write_long_script(script, ignore_term=False)
    job = manager.submit_job(str(script), {}, "cancel-group")
    pid_file = manager.jobs_dir / job["job_id"] / "child.pid"
    assert wait_for(pid_file.exists)
    child_pid = int(pid_file.read_text())
    try:
        assert manager.cancel_job(job["job_id"])["status"] == "success"
        assert wait_for(lambda: not Path(f"/proc/{child_pid}").exists(), timeout=5), child_pid
    finally:
        try:
            os.kill(child_pid, signal.SIGTERM)
        except OSError:
            pass


def test_dead_running_job_is_reconciled():
    manager = JobManager(jobs_dir=ROOT / "reconcile")
    job_id = "deadpid-" + uuid.uuid4().hex[:8]
    job_dir = manager.jobs_dir / job_id
    job_dir.mkdir(parents=True)
    (job_dir / "metadata.json").write_text(json.dumps({
        "job_id": job_id,
        "status": "running",
        "pid": 99999999,
        "submitted_at": "2026-10-30T00:00:00",
        "started_at": "2026-10-30T00:00:00",
        "completed_at": None,
    }))
    status = manager.get_job_status(job_id)
    assert status["status"] == "failed"


def test_owner_process_waits_for_active_job_threads():
    root = ROOT / "owner-exit"
    script = root / "script.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(
        "import argparse,json,time\n"
        "p=argparse.ArgumentParser();p.add_argument('--output_file');p.add_argument('--result_json');a=p.parse_args()\n"
        "time.sleep(2);open(a.output_file,'w').write('ok');json.dump({'ok':1},open(a.result_json,'w'))\n"
    )
    owner = root / "owner.py"
    owner.write_text(
        "import json,sys\n"
        f"sys.path.insert(0,{str(SRC)!r})\n"
        "from jobs.manager import JobManager\n"
        f"m=JobManager({str(root / 'jobs')!r})\n"
        f"j=m.submit_job({str(script)!r},{{}}, 'owner-wait')\n"
        "open(%r,'w').write(j['job_id'])\n" % str(root / "job_id")
    )
    import subprocess
    result = subprocess.run([sys.executable, str(owner)], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    job_id = (root / "job_id").read_text()
    manager = JobManager(root / "jobs")
    assert manager.get_job_status(job_id)["status"] == "completed"
