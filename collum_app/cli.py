"""`collum` command. The application modules are copied into this package unchanged."""
import os
import sys
import traceback
from pathlib import Path

APT_HINT = "sudo apt install python3-tk libgl1 fonts-dejavu-core"


def main():
    # The modules use flat imports (import grs_builder), so expose this folder.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if not sys.platform.startswith("linux"):
        raise SystemExit("COLLUM currently supports Linux and WSL only.")
    if not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    ):
        raise SystemExit("No graphical display. Run COLLUM in WSLg or a Linux desktop session.")
    try:
        import tkinter as tk
    except ImportError:
        raise SystemExit("Tkinter is missing. On Ubuntu/WSL run:\n  " + APT_HINT)

    if sys.argv[1:2] == ["--smoke"]:
        if len(sys.argv) != 3:
            raise SystemExit("Usage: collum --smoke OUTPUT_DIRECTORY")
        out = Path(sys.argv[2]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        sys.argv = [sys.argv[0], "--out", str(out)]
        try:
            from validation.native_smoke import main as smoke
            smoke()
        except BaseException:
            (out / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
            raise
        return

    from studio import Studio

    root = tk.Tk()
    Studio(root, load_default=False)
    root.mainloop()
