#!/usr/bin/env bash
# Launch only. No package installation, upgrade, or network access.
set -euo pipefail
cd -- "$(dirname -- "$0")"
unset TCL_LIBRARY TK_LIBRARY PYTHONHOME PYTHONPATH
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then echo 'No graphical display. Start WSLg or a Linux desktop.' >&2; exit 1; fi
root="${XDG_DATA_HOME:-$HOME/.local/share}/collum"
if [[ -n "${CARBON_VENV:-}" ]]; then
  candidates=("$CARBON_VENV")
else
  candidates=("$root/venv" "$PWD/.venv-wsl-fontfix" "$PWD/.venv-wsl" "$PWD/.venv-linux" "$HOME/Carbon_Studio_v1.0_rc3/.venv-wsl-fontfix" "$HOME/Carbon_Studio_v1.0_rc3/.venv-wsl" "$HOME/Carbon_Studio_v1.0_rc2/.venv-wsl-fontfix" "$HOME/Carbon_Studio_v1.0_rc2/.venv-wsl" "$HOME/Carbon_Studio_v1.0_rc1/.venv-wsl-fontfix" "$HOME/Carbon_Studio_v1.0_rc1/.venv-wsl" "$HOME/Carbon_Studio_v0.18/.venv-wsl-fontfix" "$HOME/Carbon_Studio_v0.18/.venv-wsl")
fi
for v in "${candidates[@]}"; do
  if [[ -x "$v/bin/python" ]]; then
    exec "$v/bin/python" studio.py "$@"
  fi
done
echo 'No COLLUM environment. Run bash setup_wsl.sh once, then bash start_wsl.sh.' >&2
exit 1
