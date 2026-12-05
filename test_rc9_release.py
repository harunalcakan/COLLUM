"""Non-graphical tests for release identity, render record and distribution layout."""
import copy, importlib.util, json, tempfile, unittest
from pathlib import Path
from PIL import Image
from figure_record import read_record, write_record, sidecar, digest, validate_panels
from figure_render import settings
from version_info import APP_VERSION, provenance, GENERAL_ENGINE, GRAPHSENE_ENGINE

def panel():
    return dict(snapshot=dict(data=dict(symbols=["C","N"],positions=[[0,0,0],[1.42,0,0]],segments=[[[0,0,0],[1.42,0,0]]]),mode="b",camera=dict(position=[0,0,10],focal=[0,0,0],up=[0,1,0],scale=2,parallel=True),surface_count=2,extra_edges=[]),options=settings())

class RC9Tests(unittest.TestCase):
    def test_identity(self):
        self.assertEqual(APP_VERSION,"1.0-rc9")
        self.assertEqual(provenance(GENERAL_ENGINE)["geometry_engine_version"],"1.0-rc6")
        import graphsene_workflow as gw
        p=gw.reference(1,1,"rectangular")
        meta=gw.make_model(p)[3]
        self.assertEqual(meta["geometry_engine_version"],GRAPHSENE_ENGINE)
        self.assertEqual(meta["application_version"],APP_VERSION)
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"figure.png";Image.new("RGB",(10,10),"white").save(f)
            p=panel();write_record(f,[p],1800,2,(10,10))
            rec=read_record(sidecar(f))
            self.assertEqual(rec["panels"],[p])
            self.assertEqual(rec["image_sha256"],digest(f))
            self.assertEqual(rec["pixel_size"],[10,10])
            self.assertNotIn("output",rec)
            f.write_bytes(b"changed")
            self.assertNotEqual(rec["image_sha256"],digest(f))
    def test_invalid_records(self):
        for field in ("nan","camera","projection","width","columns"):
            p=panel();w,c=1800,2
            if field=="nan":p["snapshot"]["data"]["positions"][0][0]=float("nan")
            elif field=="camera":p["snapshot"]["camera"]["up"]=[0,0,1]
            elif field=="projection":p["options"]["projection"]="Perspective"
            elif field=="width":w=1
            elif field=="columns":c=4
            with self.assertRaises(ValueError):validate_panels([p],w,c)
    def test_stage_distribution(self):
        path=Path(__file__).parent/"packaging/stage_distribution.py"
        spec=importlib.util.spec_from_file_location("stage_distribution",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);dist=p/"dist";ev=p/"ev";dist.mkdir();ev.mkdir()
            (ev/"build_dependency_inventory.json").write_text("[]")
            (ev/"notices").mkdir();(ev/"notices"/"example.txt").write_text("test")
            identity=p/"identity.json";identity.write_text(json.dumps(provenance()))
            m.stage(dist,ev,identity)
            for filename in ("README_DIST.md","THIRD_PARTY_NOTICES.md","LICENSE_PROPOSED_NOT_APPROVED.txt","BUILD_IDENTITY.json","build_dependency_notices/notices/example.txt"):
                self.assertTrue((dist/filename).is_file())
            self.assertFalse((dist/"LICENSE").exists())

if __name__=="__main__":unittest.main()
