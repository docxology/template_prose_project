#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
uv sync --locked --extra dev
.venv/bin/python -m pytest tests/ --cov=src --cov-fail-under=90
