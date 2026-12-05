#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export CARBON_VENV="${CARBON_VENV:-$HOME/Library/Application Support/COLLUM/venv}"
export CARBON_PYTHON="${CARBON_PYTHON:-python3.12}"
exec bash setup_wsl.sh "$@"
