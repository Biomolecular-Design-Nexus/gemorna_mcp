#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_ROOT="${GEMORNA_DATA_ROOT:-/data1024/macromnex}"
RUNTIME_DIR="${GEMORNA_RUNTIME_DIR:-$DATA_ROOT/runtime/gemorna_mcp}"
UPSTREAM_DIR="${GEMORNA_UPSTREAM_DIR:-$DATA_ROOT/evidence/gemorna_mcp/artifacts/upstream/RainaBio-GEMORNA}"
MODEL_DIR="${GEMORNA_MODEL_DIR:-$DATA_ROOT/evidence/gemorna_mcp/artifacts/models}"
CHECK_ONLY=false

if [[ "${1:-}" == "--check" ]]; then
  CHECK_ONLY=true
fi

required=(
  "$UPSTREAM_DIR/src/generate.py"
  "$UPSTREAM_DIR/src/main_pred5UTR.py"
  "$UPSTREAM_DIR/src/main_pred3UTR.py"
  "$MODEL_DIR/5utr.pt"
  "$MODEL_DIR/3utr.pt"
  "$MODEL_DIR/gemorna_cds.pt"
  "$MODEL_DIR/gemorna_5utr.pt"
  "$MODEL_DIR/gemorna_3utr.pt"
)

fail() {
  echo "GEMORNA setup check failed: $*" >&2
  exit 1
}

case "$(realpath -m "$DATA_ROOT")" in
  /data1024/*) ;;
  *) fail "data root must be under /data1024: $DATA_ROOT" ;;
esac

missing=()
for path in "${required[@]}"; do
  [[ -f "$path" ]] || missing+=("$path")
done
if ((${#missing[@]})); then
  fail "missing assets: ${missing[*]}"
fi

if $CHECK_ONLY; then
  command -v python3 >/dev/null || fail "python3 is required"
  python3 - <<'PY'
import sys
if sys.version_info[:2] != (3, 10):
    raise SystemExit(f"Python 3.10 is required, got {sys.version.split()[0]}")
PY
  echo "GEMORNA setup check passed."
  echo "  upstream: $UPSTREAM_DIR"
  echo "  models:   $MODEL_DIR"
  echo "  runtime:  $RUNTIME_DIR"
  exit 0
fi

if [[ ! -x "$RUNTIME_DIR/venv/bin/python" ]]; then
  mkdir -p "$RUNTIME_DIR"
  python3 -m venv "$RUNTIME_DIR/venv"
fi
PYTHON="$RUNTIME_DIR/venv/bin/python"
"$PYTHON" -m pip install --upgrade pip
"$PYTHON" -m pip install \
  "numpy==1.26.4" "pandas==2.0.2" "tqdm==4.66.5" "biopython==1.72" \
  "scikit-learn==1.5.2" "fastmcp==2.14.1" "mcp==1.24.0" "loguru==0.7.3"

echo "GEMORNA runtime environment ready: $RUNTIME_DIR/venv"
echo "Set GEMORNA_UPSTREAM_DIR=$UPSTREAM_DIR and GEMORNA_MODEL_DIR=$MODEL_DIR"
