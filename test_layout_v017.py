import tkinter as tk,time,json,sys
from pathlib import Path
from PIL import ImageGrab
sys.path.insert(0,'.')
from studio import Studio
from studio_extensions import from_smiles
r=tk.Tk();a=Studio(r);out=Path('ui_v017');out.mkdir(exist_ok=True);results=[]
def pump():
 for _ in range(3):r.update();time.sleep(.04)
try:
 a.navigate(1);a.accept_mol(from_smiles("O"));a.output["gaussian"].set(True)
 for size in ['1240x800','1050x650','1000x620']:
  r.geometry(size)
  for lang in ['tr','en']:
   for dark in [True,False]:
    a.lang=lang;a.dark=dark
    for pg in range(3):
     a.navigate(pg);pump();vw,vh=a.canvas.winfo_width(),a.canvas.winfo_height();rec=dict(size=size,lang=lang,dark=dark,page=pg,viewer=[vw,vh],style=a.style_choice.winfo_ismapped(),grid=a.grid_choice.winfo_ismapped(),pointer=a.pointer_choice.winfo_ismapped(),footer=a.left_footer.winfo_height());results.append(rec)
     if size in ['1050x650','1240x800'] and ((lang=='tr' and dark) or (lang=='en' and not dark)):
      x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(out/f'{size}_{lang}_{pg}.png')
     assert vh>=270 and vw>=500,rec
     assert all(rec[k] for k in ('style','grid','pointer')),rec
     for w in (a.style_choice,a.grid_choice,a.pointer_choice,*a.selection_buttons.values()):
      assert w.winfo_ismapped() and w.winfo_width()>=w.winfo_reqwidth()-3 and w.winfo_rootx()+w.winfo_width()<=a.right.winfo_rootx()+a.right.winfo_width(),(rec,w,w.winfo_width(),w.winfo_reqwidth())
 print('PASS layout',len(results),'cases; min viewer',min(x['viewer'][0] for x in results),min(x['viewer'][1] for x in results))
finally:
 (out/'layout.json').write_text(json.dumps(results,indent=2));a.close(force=True)
