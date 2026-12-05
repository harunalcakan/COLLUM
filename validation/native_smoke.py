"""Small platform-native Tk/VTK functional test without OS-specific mouse events."""
import argparse,json,platform,sys,tempfile,tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio import Studio
from release_tools import catalog_zip
from studio_extensions import from_smiles
import zipfile

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);args=p.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    root=tk.Tk();a=Studio(root);root.geometry('1240x800');root.update()
    try:
        a.material_choice.set('Graphsene');a.nx.set('2');a.ny.set('3');a.family.set('BN');a.generate();root.update()
        assert len(a.models)==301 and len(a.editor.sy)==120 and 'COLLUM' in root.title()
        a.selected=[0];a.edit('N');a.undo();root.update()
        a.navigate(1);a.accept_mol(from_smiles('O'));root.update();assert a.mol is not None
        # Independent output test with non-ASCII and whitespace in path.
        with tempfile.TemporaryDirectory(prefix='COLLUM test ü ') as tmp:
            import grs_builder as g,material_library as ml
            x,L,labels,src,_,_,models=ml.build_catalog(ml.reference('Graphsene'),'Graphsene',2,3,'BN')
            path=catalog_zip(Path(tmp)/'BN example.zip',(x,L,labels,20,src),models,'Graphsene','BN',indices=[0],symmetry_tolerance_A=.06)
            with zipfile.ZipFile(path) as z:
                meta=json.loads(z.read('catalog.json'));assert meta['count']==1 and z.testzip() is None
        from graphsene_dialog import open_graphsene
        w=open_graphsene(a);root.update();gc=w.workflow_controls
        assert len(gc['tree'].get_children())==872
        gc['mode'].set('S1b literature');gc['generate']();root.update();assert len(gc['tree'].get_children())==14
        gc['tree'].selection_set('13');assert gc['current']()[1]['literature']['N4_catalog_match']
        gc['representation'].set('primitive');gc['nx'].set('1');gc['ny'].set('1');gc['mode'].set('pristine');gc['generate']();root.update();assert len(gc['current']()[0][0])==10
        fw=gc['figure']();root.update();assert fw.figure_controls['options']()['projection']=='Orthographic';fw.figure_controls['close']()
        w.destroy()
        from validation.figure_rc8_smoke import run as figure_smoke
        figure_report=figure_smoke(a,root,out)
        report={'status':'PASS','platform':platform.platform(),'python':sys.version,'tk':root.tk.call('info','patchlevel'),'window_system':root.tk.call('tk','windowingsystem'),'graphsene_rc7_workflow':'PASS','figure_rc8_workflow':figure_report,'catalog_members':301,'surface_sites':120,'scope':'automated graphical smoke, not independent human usability'}
        (out/'native_smoke.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    finally:a.close(force=True)
if __name__=='__main__':main()
