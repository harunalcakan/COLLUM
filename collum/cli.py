"""`collum` command."""
import os
import sys
from pathlib import Path


def main():
    # The modules use flat imports (import grs_builder), so expose this folder.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if sys.argv[1:] == ["--version"]:
        from version_info import APP_VERSION
        print("COLLUM " + APP_VERSION)
        return
    if not (sys.platform.startswith("linux") or sys.platform == "win32"):
        raise SystemExit("COLLUM targets Windows, Linux and WSL.")
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise SystemExit("No graphical display. Run COLLUM in WSLg or a Linux desktop session.")
    try:
        import tkinter as tk
    except ImportError:
        raise SystemExit("Tkinter is missing. Install Python with Tcl/Tk on Windows, or python3-tk on Ubuntu.")
    from studio import Studio

    root = tk.Tk()
    Studio(root, load_default=False)
    root.mainloop()


if __name__ == "__main__":
    main()
