#!/usr/bin/env bash
# Explicit install/repair only; never runs from the launch script.
set -euo pipefail
cd -- "$(dirname -- "$0")"
unset TCL_LIBRARY TK_LIBRARY PYTHONHOME PYTHONPATH
root="${XDG_DATA_HOME:-$HOME/.local/share}/collum"
VENV="${CARBON_VENV:-$root/venv}"
if [[ ! -x "$VENV/bin/python" ]]; then
  PYBASE="${CARBON_PYTHON:-/usr/bin/python3}"
  "$PYBASE" -c 'import sys,tkinter,venv; assert sys.version_info >= (3,10)' || { echo 'Install Tk-enabled Python and venv first (Ubuntu: sudo apt install python3-tk python3-venv fonts-dejavu-core fonts-noto-core fontconfig)'; exit 1; }
  "$PYBASE" ui_theme.py || { echo 'Tk font preflight failed; use a Tk-enabled system Python with scalable fonts.'; exit 1; }
  mkdir -p "$(dirname "$VENV")"
  "$PYBASE" -m venv "$VENV"
fi
"$VENV/bin/python" -m pip install -r requirements.txt
"$VENV/bin/python" -c 'import numpy, scipy, matplotlib, ase, tkinter, vtk, PIL, rdkit'
"$VENV/bin/python" ui_theme.py
echo 'Setup complete. Run bash start_wsl.sh (no installation on launch).'
