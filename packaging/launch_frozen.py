"""Native application launcher; no console on the normal GUI path."""
import sys
from pathlib import Path
import traceback

def main():
    if len(sys.argv)==3 and sys.argv[1]=='--figure-worker':
        from figure_render import worker_main
        return worker_main(sys.argv[2])
    if len(sys.argv)==3 and sys.argv[1]=='--smoke':
        out=Path(sys.argv[2]).resolve()
        out.mkdir(parents=True,exist_ok=True)
        sys.argv=[sys.argv[0],'--out',str(out)]
        try:
            from gui_smoke import main as smoke
            smoke()
        except BaseException:
            (out/'error.txt').write_text(traceback.format_exc(),encoding='utf-8')
            raise
        return
    import tkinter as tk
    from studio import Studio
    root=tk.Tk()
    Studio(root,load_default=False)
    root.mainloop()

if __name__=='__main__':
    main()
