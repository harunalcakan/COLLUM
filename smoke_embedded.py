import time,tkinter as tk
from PIL import ImageGrab
from grs_gui import App
root=tk.Tk();root.geometry('1420x850');app=App(root)
def pump(t=.4):
 end=time.monotonic()+t
 while time.monotonic()<end:root.update();time.sleep(.02)
end=time.monotonic()+15
while not app.rows and time.monotonic()<end:pump(.1)
assert len(app.rows)==666
app.filt.set('BN');app.filter_rows();pump(1.2)
if not (app.embedded and app.embedded.winfo_manager()):app.toggle_embedded();pump(1.2)
assert app.embedded.photo is not None
assert app.embedded.scene.sy.count('B')==1
app.embedded.act('fit','2');pump();app.embedded.toggle_theme();pump();app.embedded.toggle_theme();pump();
ImageGrab.grab(bbox=(root.winfo_rootx(),root.winfo_rooty(),root.winfo_rootx()+root.winfo_width(),root.winfo_rooty()+root.winfo_height())).save('gui_v06_embedded.png')
app.toggle_embedded();pump();app.open_editor();pump();app.close();print('Embedded GUI: catalog, BN, VTK render, theme, switch and editor PASS')
