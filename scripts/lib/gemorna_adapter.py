"""Adapter for the verified upstream GEMORNA command-line entry points."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_UPSTREAM = (
    Path("/data1024/macromnex/evidence/gemorna_mcp/artifacts/upstream/RainaBio-GEMORNA")
)
DEFAULT_MODELS = Path("/data1024/macromnex/evidence/gemorna_mcp/artifacts/models")
DATA_ROOT = Path("/data1024")
DEFAULT_OUTPUT_ROOT = DATA_ROOT / "macromnex"
CODON_TABLE = {
    "TTT": "F", "TTC": "F", "TTA": "L", "TTG": "L", "TCT": "S", "TCC": "S", "TCA": "S", "TCG": "S",
    "TAT": "Y", "TAC": "Y", "TAA": "*", "TAG": "*", "TGT": "C", "TGC": "C", "TGA": "*", "TGG": "W",
    "CTT": "L", "CTC": "L", "CTA": "L", "CTG": "L", "CCT": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "CAT": "H", "CAC": "H", "CAA": "Q", "CAG": "Q", "CGT": "R", "CGC": "R", "CGA": "R", "CGG": "R",
    "ATT": "I", "ATC": "I", "ATA": "I", "ATG": "M", "ACT": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "AAT": "N", "AAC": "N", "AAA": "K", "AAG": "K", "AGT": "S", "AGC": "S", "AGA": "R", "AGG": "R",
    "GTT": "V", "GTC": "V", "GTA": "V", "GTG": "V", "GCT": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "GAT": "D", "GAC": "D", "GAA": "E", "GAG": "E", "GGT": "G", "GGC": "G", "GGA": "G", "GGG": "G",
}


def upstream_dir() -> Path:
    return Path(os.environ.get("GEMORNA_UPSTREAM_DIR", DEFAULT_UPSTREAM)).resolve()


def model_dir() -> Path:
    return Path(os.environ.get("GEMORNA_MODEL_DIR", DEFAULT_MODELS)).resolve()


def output_root() -> Path:
    root = Path(os.environ.get("GEMORNA_OUTPUT_ROOT", DEFAULT_OUTPUT_ROOT)).resolve()
    if not root.is_relative_to(DATA_ROOT.resolve()):
        raise ValueError(f"GEMORNA_OUTPUT_ROOT must be under {DATA_ROOT}: {root}")
    return root


def resolve_output_path(path: str | Path, *, root: str | Path | None = None) -> Path:
    """Resolve an output path and confine it to the approved output root."""
    allowed = Path(root).resolve() if root is not None else output_root()
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = allowed / candidate
    resolved = candidate.resolve()
    if not resolved.is_relative_to(allowed):
        raise ValueError(f"output path is outside output root {allowed}: {resolved}")
    return resolved


def _upstream_command(mode: str) -> tuple[Path, Path]:
    root = upstream_dir()
    if mode == "cds":
        return root / "src" / "generate.py", root / "checkpoints" / "gemorna_cds.pt"
    if mode == "5utr":
        return root / "src" / "generate.py", root / "checkpoints" / "gemorna_5utr.pt"
    if mode == "3utr":
        return root / "src" / "generate.py", root / "checkpoints" / "gemorna_3utr.pt"
    if mode == "pred5":
        return root / "src" / "main_pred5UTR.py", root / "checkpoints" / "5utr.pt"
    if mode == "pred3":
        return root / "src" / "main_pred3UTR.py", root / "checkpoints" / "3utr.pt"
    raise ValueError(f"unknown GEMORNA mode: {mode}")


def execution_capability(mode: str) -> dict[str, Any]:
    script, checkpoint = _upstream_command(mode)
    missing = [str(p) for p in (script, checkpoint) if not p.is_file()]
    return {
        "mode": "real" if not missing else "unavailable",
        "real_model_available": not missing,
        "missing": missing,
        "upstream_dir": str(upstream_dir()),
        "checkpoint": str(checkpoint),
    }


def require_real_model(mode: str) -> None:
    cap = execution_capability(mode)
    if not cap["real_model_available"]:
        raise FileNotFoundError(
            "GEMORNA real model unavailable; set GEMORNA_UPSTREAM_DIR to a verified "
            f"upstream checkout (missing: {', '.join(cap['missing'])})"
        )


def run_upstream(
    mode: str,
    *,
    protein_seq: str | None = None,
    utr_length: str | None = None,
    sequence: str | None = None,
    device: str = "cpu",
    timeout: int = 900,
) -> str:
    require_real_model(mode)
    script, checkpoint = _upstream_command(mode)
    command = [sys.executable, str(script)]
    if mode in {"pred5", "pred3"}:
        command += ["--ckpt_path", str(checkpoint), "--sequence", sequence or ""]
    else:
        command += ["--mode", mode, "--ckpt_path", str(checkpoint)]
        if mode == "cds":
            command += ["--protein_seq", protein_seq or ""]
        else:
            command += ["--utr_length", utr_length or "medium"]
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = "0" if device == "cuda" else ""
    result = subprocess.run(
        command,
        cwd=upstream_dir(),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"GEMORNA upstream {mode} failed with exit code {result.returncode}: "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )
    return result.stdout


def parse_generated_sequence(mode: str, stdout: str) -> str:
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if mode == "cds":
        for line in lines:
            match = re.fullmatch(r"([ACGTU]+)\s+[0-9.eE+-]+", line)
            if match:
                return match.group(1)
    else:
        for index, line in enumerate(lines):
            if line in {"Generated UTR:", "Generated UTR"} and index + 1 < len(lines):
                candidate = lines[index + 1]
                if re.fullmatch(r"[ACGTU]+", candidate):
                    return candidate
    raise RuntimeError(f"could not parse upstream {mode} output: {stdout!r}")


def parse_prediction(stdout: str) -> float:
    match = re.search(r"\b([0-9]+(?:\.[0-9]+)?)\s*$", stdout.strip())
    if not match:
        raise RuntimeError(f"could not parse upstream prediction: {stdout!r}")
    return float(match.group(1))


def validate_cds_for_protein(cds: str, protein: str) -> bool:
    cds = cds.upper().replace("U", "T")
    protein = protein.upper().replace("*", "")
    if not cds or len(cds) % 3 != 0:
        return False
    if not cds.startswith("ATG"):
        return False
    coding = cds[:-3] if len(cds) >= 3 and cds[-3:] in {"TAA", "TAG", "TGA"} else cds
    translated = "".join(CODON_TABLE.get(coding[i:i + 3], "X") for i in range(0, len(coding), 3))
    return translated == protein


def read_sequences(path: str | Path) -> list[str]:
    """Read plain text or FASTA; plain text uses one sequence per line."""
    sequences: list[str] = []
    lines = [line.strip() for line in Path(path).read_text().splitlines() if line.strip()]
    if not any(line.startswith(">") for line in lines):
        return lines
    current: list[str] = []
    for line in lines:
        if line.startswith(">"):
            if current:
                sequences.append("".join(current))
                current.clear()
        else:
            current.append(line)
    if current:
        sequences.append("".join(current))
    return sequences


def generate_variants(
    mode: str,
    *,
    num_variants: int,
    protein_seq: str | None = None,
    utr_length: str | None = None,
    device: str = "cpu",
) -> list[str]:
    sequences: list[str] = []
    for _ in range(num_variants):
        stdout = run_upstream(
            mode,
            protein_seq=protein_seq,
            utr_length=utr_length,
            device=device,
        )
        sequences.append(parse_generated_sequence(mode, stdout))
    return sequences


def describe_mode(capability: dict[str, Any], allow_mock: bool) -> str:
    if capability["real_model_available"]:
        return "real"
    if allow_mock:
        return "mock_explicit"
    raise FileNotFoundError(
        "GEMORNA real model unavailable; set GEMORNA_UPSTREAM_DIR and "
        "GEMORNA_MODEL_DIR, or explicitly set allow_mock=True"
    )
