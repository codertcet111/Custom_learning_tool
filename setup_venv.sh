#!/usr/bin/env bash
set -euo pipefail
cd /home/shubham/work/Custom_learning_tool
echo "=== cwd ==="
pwd
echo "=== python3 -m venv venv ==="
python3 -m venv venv
echo "=== activate ==="
# shellcheck disable=SC1091
source venv/bin/activate
echo "=== pip install -U pip ==="
pip install -U pip
echo "=== pip install -U -r requirements.txt ==="
pip install -U -r requirements.txt
echo "=== import check ==="
python -c "import fastapi, dotenv; print('OK', fastapi.__version__)"
echo "=== ls -la ==="
ls -la
echo "=== DONE ==="
