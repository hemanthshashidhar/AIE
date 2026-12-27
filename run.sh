#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${1:-}" == "--check" ]]; then
    shift
    exec python3 -S doctor.py "$@"
fi
if [[ "${1:-}" == "--offline" ]]; then
    shift
    exec python3 -S offline.py "$@"
fi
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
if ! cmp -s requirements.txt .venv/aie-requirements.txt; then
    .venv/bin/python -m pip install -r requirements.txt
    cp requirements.txt .venv/aie-requirements.txt
fi
exec .venv/bin/python start.py "$@"
