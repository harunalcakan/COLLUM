"""Headless regression: figure settings, scientific snapshot isolation and output layout."""
import json, tempfile, unittest
from pathlib import Path
from PIL import Image
from figure_render import settings, snapshot_scene, nice_length, decorate, compose, save_image
from vtk_viewer import StructureScene

class FigureTests(unittest.TestCase):
    def test_settings(self):
        a=settings();a["colors"]["C"]="#123456"
        self.assertEqual(settings()["colors"],{})
        for bad in ({"atom_scale":float("nan")},{"bond_scale":2.1},{"colors":{"C":"red"}},{"projection":"Perspective"},{"view":"unknown"},{"legend":"true"}):
            with self.assertRaises(ValueError):settings(bad)
        self.assertEqual(settings({"projection":"Perspective","scale_bar":False})["projection"],"Perspective")
    def test_snapshot(self):
        data={"positions":[[0,0,0],[1.42,0,0]],"symbols":["C","N"],"segments":[[[0,0,0],[1.42,0,0]]]}
        scene=StructureScene(data)
        snap=snapshot_scene(scene,2)
        json.dumps(snap)
        snap["data"]["positions"][0][0]=50
        self.assertEqual(scene.r[0,0],0)
        self.assertEqual(data["positions"][0][0],0)
    def test_graphsene_snapshot(self):
        import graphsene_workflow as gw
        from figure_render import graphsene_snapshot
        for kind in ("rectangular","primitive"):
            parent=gw.reference(1,1,kind);model=gw.make_model(parent)
            snap=graphsene_snapshot(parent,model)
            self.assertEqual(snap["data"]["positions"],model[1].tolist())
            self.assertEqual(snap["data"]["symbols"],model[0])
            self.assertTrue(snap["data"]["segments"])
    def test_scale(self):
        for avail,expected in ((.0011,.001),(.99,.5),(1.01,1),(2.3,2),(4.9,2),(9.9,5),(10,10)):
            self.assertAlmostEqual(nice_length(avail),expected)
        im=Image.new("RGB",(900,675),"white")
        out=decorate(im,["C","N"],settings(),40)
        # For 216 px maximum at 40 px/Å, bar is 5 Å = 200 px.
        y=675+round(900*.035)+max(16,round(900*.025))//2
        dark=[x for x in range(32,233) if out.getpixel((x,y))[:3]!=(255,255,255)]
        self.assertEqual(len(dark),201)
    def test_composition(self):
        a=Image.new("RGB",(900,675),"red");b=Image.new("RGB",(900,750),"blue")
        im=compose([a,b],2)
        self.assertEqual(im.size,(1822,750))
        self.assertEqual(im.getpixel((0,0)),(255,0,0,255))
        with tempfile.TemporaryDirectory() as tmp:
            for ext in (".png",".tiff"):
                p=Path(tmp)/("figure"+ext);save_image(im,p)
                with Image.open(p) as read:
                    self.assertEqual(read.size,im.size)
                    self.assertAlmostEqual(read.info["dpi"][0],600,places=0)
    def test_worker(self):
        from figure_studio import worker_command
        self.assertEqual(worker_command("test.json")[-1],"test.json")

if __name__=="__main__":unittest.main()
