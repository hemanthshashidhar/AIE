#!/usr/bin/env bash
# Run only from a trusted checkout with the test dependencies already installed.
set -euo pipefail
cd "$(dirname "$0")"
unset OPENROUTER_API_KEY
export PYTHONDONTWRITEBYTECODE=1
python_bin="${PYTHON:-python3}"
if [[ -z "${PYTHON:-}" && -x .venv/bin/python ]]; then
    python_bin=.venv/bin/python
fi
"$python_bin" -m unittest -v
"$python_bin" -S doctor.py
"$python_bin" -S structure_eval.py
"$python_bin" -S literal_eval.py
"$python_bin" -S record_eval.py
"$python_bin" -S transfer.py
"$python_bin" -S context_eval.py
"$python_bin" -S context_updates.py
"$python_bin" -S arithmetic_eval.py
"$python_bin" -S hint_design.py
bash run.sh --check --plan hints --request-cap 21
"$python_bin" dashboard_check.py
bash run.sh --check --plan tools --request-cap 12
bash run.sh --offline --ask 'calc: net = total - tax; tax = 10% of total; total = 150'
