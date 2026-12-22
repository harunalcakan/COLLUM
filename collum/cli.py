"""`collum` command."""
import os
import sys
from pathlib import Path


def main():
    # The modules use flat imports (import grs_builder), so expose this folder.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if not sys.platform.startswith("linux"):
        raise SystemExit("COLLUM currently supports Linux and WSL only.")
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise SystemExit("No graphical display. Run COLLUM in WSLg or a Linux desktop session.")
    try:
        import tkinter as tk
    except ImportError:
        raise SystemExit("Tkinter is missing. On Ubuntu/WSL run:\n  sudo apt install python3-tk")
    from studio import Studio

    root = tk.Tk()
    Studio(root, load_default=False)
    root.mainloop()


if __name__ == "__main__":
    main()
