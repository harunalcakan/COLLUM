import unittest, tempfile, pathlib, csv, json
import numpy as np
import grs_gui as gui

class GuiLogicTests(unittest.TestCase):
    def test_catalog_and_export(self):
        rows,atoms,info,xy=gui.load_catalog(gui.ROOT/'demo_models')
        self.assertEqual(len(rows),666)
        chosen=next(r for r in rows if r['family']=='BN')
        symbols=gui.symbols_for(chosen,len(xy))
        self.assertEqual((symbols.count('B'),symbols.count('N'),symbols.count('C')),(1,1,118))
        r,bonds,ghosts=gui.geometry_for(xy,np.array(info['cell_A'][:2]),symbols)
        self.assertEqual(len(r),120)
        self.assertEqual(len(bonds)-len(ghosts)//2,180)
        with tempfile.TemporaryDirectory() as tmp:
            dest=pathlib.Path(tmp)/'export'
            self.assertEqual(gui.export_models(gui.ROOT/'demo_models',dest,[chosen['id']]),1)
            model=dest/'models'/chosen['id']
            self.assertEqual(set(p.name for p in model.iterdir()),{'structure.cif','structure.xyz','POSCAR','metadata.json','qe_relax.in'})
            data=json.loads((model/'metadata.json').read_text())
            self.assertEqual(data['indices_1based'],chosen['indices_1based'])
            xyz=(model/'structure.xyz').read_text().splitlines()[2:]
            self.assertEqual([line.split()[0] for line in xyz],symbols)
            with self.assertRaises(FileExistsError): gui.export_models(gui.ROOT/'demo_models',dest,[chosen['id']])
if __name__=='__main__':unittest.main()
