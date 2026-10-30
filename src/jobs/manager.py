"""Job management for long-running MCP tools."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from loguru import logger

from .store import JobStatus


DATA_ROOT = Path(os.environ.get("GEMORNA_DATA_ROOT", "/data1024/macromnex"))
DEFAULT_JOBS_DIR = DATA_ROOT / "evidence" / "gemorna_mcp" / "jobs"

# Arguments accepted by the project CLI entry points. Batch-only arguments are
# translated to --input_file before a process is spawned.
SUPPORTED_ARGUMENTS = {
    "protein_seq",
    "protein_sequences",
    "sequences",
    "input_file",
    "sequence",
    "utr_length",
    "num_variants",
    "device",
    "config",
}
BATCH_ARGUMENTS = {"protein_sequences", "sequences"}


class JobManager:
    """Manages persistent asynchronous jobs with a stable result contract."""

    def __init__(self, jobs_dir: Path | None = None):
        self.jobs_dir = Path(jobs_dir or DEFAULT_JOBS_DIR).resolve()
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.python_executable = sys.executable
        self._running_jobs: Dict[str, subprocess.Popen] = {}
        self._lock = threading.RLock()

    def submit_job(
        self,
        script_path: str,
        args: Dict[str, Any],
        job_name: str = None,
    ) -> Dict[str, Any]:
        """Validate, persist, and start a job."""
        script = Path(script_path).resolve()
        if not script.is_file():
            raise FileNotFoundError(f"Job script not found: {script}")
        unsupported = sorted(set(args) - SUPPORTED_ARGUMENTS)
        if unsupported:
            raise ValueError(f"unsupported job argument: {', '.join(unsupported)}")

        job_id = uuid.uuid4().hex[:8]
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=False)
        metadata = {
            "job_id": job_id,
            "job_name": job_name or f"job_{job_id}",
            "script": str(script),
            "args": args,
            "status": JobStatus.PENDING.value,
            "submitted_at": datetime.now().isoformat(),
            "started_at": None,
            "completed_at": None,
            "error": None,
            "pid": None,
            "output_file": None,
            "result_file": None,
        }
        self._save_metadata(job_id, metadata)
        self._start_job(job_id, script, args, job_dir)
        return {
            "status": "submitted",
            "job_id": job_id,
            "message": f"Job submitted. Use get_job_status('{job_id}') to check progress.",
        }

    def _build_command(self, metadata: Dict[str, Any], job_dir: Path) -> list[str]:
        args = dict(metadata.get("args") or {})
        command = [self.python_executable, metadata["script"]]
        batch = next((args.pop(key) for key in BATCH_ARGUMENTS if key in args), None)
        if batch is not None:
            values = batch if isinstance(batch, list) else str(batch).splitlines()
            input_file = job_dir / "input.txt"
            self._atomic_write_text(
                input_file, "\n".join(str(value) for value in values) + "\n"
            )
            args["input_file"] = str(input_file)
        for key, value in args.items():
            if value is not None:
                command.extend([f"--{key}", str(value)])
        output_file = job_dir / "output.json"
        command.extend(
            [
                "--output_file",
                str(output_file),
                "--result_json",
                str(job_dir / "result.json"),
            ]
        )
        return command

    def _start_job(self, job_id: str, script_path: Path, args: Dict, job_dir: Path):
        def run_job():
            metadata = self._load_metadata(job_id)
            metadata.update(
                {
                    "status": JobStatus.RUNNING.value,
                    "started_at": datetime.now().isoformat(),
                }
            )
            self._save_metadata(job_id, metadata)
            process = None
            try:
                command = self._build_command(metadata, job_dir)
                metadata["output_file"] = str(job_dir / "output.json")
                metadata["result_file"] = str(job_dir / "result.json")
                self._save_metadata(job_id, metadata)
                with (job_dir / "job.log").open("w") as log:
                    env = os.environ.copy()
                    env["GEMORNA_OUTPUT_ROOT"] = str(self.jobs_dir)
                    process = subprocess.Popen(
                        command,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(script_path.parent.parent),
                        env=env,
                        start_new_session=True,
                    )
                    with self._lock:
                        self._running_jobs[job_id] = process
                        metadata["pid"] = process.pid
                        metadata["process_group"] = True
                        self._save_metadata(job_id, metadata)
                    process.wait()
                if process.returncode == 0:
                    metadata["status"] = JobStatus.COMPLETED.value
                else:
                    metadata["status"] = JobStatus.FAILED.value
                    metadata["error"] = f"Process exited with code {process.returncode}"
            except Exception as exc:
                metadata["status"] = JobStatus.FAILED.value
                metadata["error"] = str(exc)
                logger.error(f"Job {job_id} failed: {exc}")
            finally:
                with self._lock:
                    current = self._load_metadata(job_id)
                    if current and current.get("status") != JobStatus.CANCELLED.value:
                        current.update(metadata)
                        current["completed_at"] = datetime.now().isoformat()
                        self._save_metadata(job_id, current)
                    self._running_jobs.pop(job_id, None)

        threading.Thread(target=run_job, daemon=False).start()

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        with self._lock:
            metadata = self._load_metadata(job_id)
            if (
                metadata
                and metadata.get("status") == JobStatus.RUNNING.value
                and metadata.get("pid")
                and not self._pid_alive(metadata["pid"])
            ):
                result_file = Path(
                    metadata.get("result_file")
                    or self.jobs_dir / job_id / "result.json"
                )
                metadata["status"] = (
                    JobStatus.COMPLETED.value
                    if result_file.is_file()
                    else JobStatus.FAILED.value
                )
                if metadata["status"] == JobStatus.FAILED.value:
                    metadata["error"] = "Worker process exited without a result file"
                metadata["completed_at"] = datetime.now().isoformat()
                self._save_metadata(job_id, metadata)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}
        result = {
            "job_id": job_id,
            "job_name": metadata.get("job_name"),
            "status": metadata["status"],
            "submitted_at": metadata.get("submitted_at"),
            "started_at": metadata.get("started_at"),
            "completed_at": metadata.get("completed_at"),
        }
        if metadata["status"] in {JobStatus.FAILED.value, JobStatus.CANCELLED.value}:
            result["error"] = metadata.get("error")
        return result

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        status = self.get_job_status(job_id)
        if status.get("status") == "error":
            return status
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}
        if metadata["status"] != JobStatus.COMPLETED.value:
            return {
                "status": "error",
                "error": f"Job not completed. Current status: {metadata['status']}",
            }
        result_file = Path(
            metadata.get("result_file") or self.jobs_dir / job_id / "result.json"
        )
        if not result_file.is_file():
            return {"status": "error", "error": "Result file not found"}
        try:
            return {"status": "success", "result": json.loads(result_file.read_text())}
        except (OSError, json.JSONDecodeError) as exc:
            return {"status": "error", "error": f"Invalid result file: {exc}"}

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        log_file = self.jobs_dir / job_id / "job.log"
        if not log_file.is_file():
            return {"status": "error", "error": f"Log not found for job {job_id}"}
        lines = log_file.read_text(errors="replace").splitlines(keepends=True)
        return {
            "status": "success",
            "job_id": job_id,
            "log_lines": lines[-tail:] if tail else lines,
            "total_lines": len(lines),
        }

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        with self._lock:
            process = self._running_jobs.get(job_id)
            metadata = self._load_metadata(job_id)
            if not metadata:
                return {"status": "error", "error": f"Job {job_id} not found"}
            if metadata.get("status") == JobStatus.CANCELLED.value:
                return {"status": "success", "message": f"Job {job_id} already cancelled"}
            if metadata.get("status") in {
                JobStatus.COMPLETED.value,
                JobStatus.FAILED.value,
            }:
                return {"status": "error", "error": f"Job {job_id} not running"}
            pid = process.pid if process else metadata.get("pid")
            if not pid:
                return {"status": "error", "error": f"Job {job_id} has no running process"}

        self._terminate_job_process(pid, metadata, process)
        metadata["status"] = JobStatus.CANCELLED.value
        metadata["completed_at"] = datetime.now().isoformat()
        with self._lock:
            current = self._load_metadata(job_id)
            if current:
                current.update(
                    {
                        "status": JobStatus.CANCELLED.value,
                        "completed_at": metadata["completed_at"],
                        "error": None,
                    }
                )
                self._save_metadata(job_id, current)
            self._running_jobs.pop(job_id, None)
        return {"status": "success", "message": f"Job {job_id} cancelled"}

    def list_jobs(self, status: Optional[str] = None) -> Dict[str, Any]:
        jobs = []
        for job_dir in sorted(self.jobs_dir.iterdir()):
            if not job_dir.is_dir():
                continue
            metadata = self._load_metadata(job_dir.name)
            if metadata and (status is None or metadata["status"] == status):
                jobs.append(
                    {
                        "job_id": metadata["job_id"],
                        "job_name": metadata.get("job_name"),
                        "status": metadata["status"],
                        "submitted_at": metadata.get("submitted_at"),
                    }
                )
        return {"status": "success", "jobs": jobs, "total": len(jobs)}

    def _save_metadata(self, job_id: str, metadata: Dict):
        target = self.jobs_dir / job_id / "metadata.json"
        with self._lock:
            target.parent.mkdir(parents=True, exist_ok=True)
            self._atomic_write_text(target, json.dumps(metadata, indent=2))

    def _load_metadata(self, job_id: str) -> Optional[Dict]:
        target = self.jobs_dir / job_id / "metadata.json"
        if not target.is_file():
            return None
        try:
            return json.loads(target.read_text())
        except (OSError, json.JSONDecodeError):
            return None

    @staticmethod
    def _atomic_write_text(target: Path, content: str) -> None:
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        temporary.write_text(content)
        temporary.replace(target)

    @staticmethod
    def _pid_alive(pid: int) -> bool:
        try:
            stat = Path(f"/proc/{pid}/stat").read_text().split()
            if len(stat) > 2 and stat[2] == "Z":
                return False
            os.kill(pid, 0)
            return True
        except (OSError, ValueError):
            return False

    @staticmethod
    def _terminate_job_process(pid: int, metadata: Dict, process=None) -> None:
        try:
            pgid = os.getpgid(pid)
        except OSError:
            pgid = None
        if pgid == pid:
            os.killpg(pid, signal.SIGTERM)
        else:
            os.kill(pid, signal.SIGTERM)
        if process is not None:
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                if pgid == pid:
                    os.killpg(pid, signal.SIGKILL)
                else:
                    os.kill(pid, signal.SIGKILL)
                process.wait(timeout=5)


job_manager = JobManager()
