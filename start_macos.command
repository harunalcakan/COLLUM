#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export CARBON_VENV="${CARBON_VENV:-$HOME/Library/Application Support/COLLUM/venv}"
if [[ ! -x "$CARBON_VENV/bin/python" && -x .venv-macos/bin/python ]]; then export CARBON_VENV="$PWD/.venv-macos"; fi
if [[ ! -x "$CARBON_VENV/bin/python" ]]; then echo 'Run bash setup_macos.sh once.'; exit 1; fi
exec "$CARBON_VENV/bin/python" studio.py "$@"
