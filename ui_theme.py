"""Platform-aware font selection and diagnostics."""
import tkinter as tk
from tkinter import font
FAMILIES={'win32':('Segoe UI','Arial','Tahoma'),'aqua':('Helvetica Neue','Helvetica','Arial'),'x11':('Noto Sans','DejaVu Sans','Liberation Sans','Arial','Ubuntu','Cantarell')}
def font_report(root):
    system=str(root.tk.call('tk','windowingsystem'));available={x.casefold():x for x in font.families(root)}
    for name in FAMILIES.get(system,FAMILIES['x11']):
        if name.casefold() not in available:continue
        probe=font.Font(root=root,family=available[name.casefold()],size=11);actual=probe.actual()
        if str(actual['family']).casefold()==name.casefold() and probe.measure('WWWW')>probe.measure('iiii')*1.35:
            return {'system':system,'family':actual['family'],'scalable':True,'tk':str(root.tk.call('info','patchlevel'))}
    return {'system':system,'family':font.nametofont('TkDefaultFont',root=root).actual()['family'],'scalable':False,'tk':str(root.tk.call('info','patchlevel'))}
if __name__=='__main__':
    import json,sys
    root=tk.Tk();root.withdraw();report=font_report(root);print(json.dumps(report,ensure_ascii=False));root.destroy();sys.exit(0 if report['scalable'] else 2)
