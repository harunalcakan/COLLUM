"""Native smoke for source and frozen Figure Studio, using an actual Graphsene project."""
import json, time
from pathlib import Path
from PIL import Image, ImageChops

def run(app,root,out):
    from figure_studio import worker_command
    out=Path(out).resolve()
    before=app.snapshot()
    cam_before=tuple(app.scene.ren.GetActiveCamera().GetPosition())
    panels_before=list(getattr(app,"_figure_panels",[]))
    w=app.png();root.update()
    controls=w.figure_controls
    assert controls["options"]()["projection"]=="Orthographic"
    controls["add_panel"]()
    assert len(app._figure_panels)==len(panels_before)+1
    # Run the same asynchronous UI preview path used by the researcher.
    controls["launch"](False,False)
    start=time.monotonic()
    while time.monotonic()-start<120:
        root.update()
        if getattr(w,"figure_result",None) is not None:break
        time.sleep(.05)
    assert w.figure_result=="PASS",getattr(w,"figure_result",None)
    selected=app._figure_panels[-1]
    controls["close"]();root.update()
    app._figure_panels[:]=panels_before
    # Real multipanel export through the source/frozen worker.
    import subprocess
    from figure_studio import worker_kwargs
    p2=dict(selected,options=dict(selected["options"],projection="Perspective",view="Isometric",scale_bar=False,atom_scale=1.25,bond_scale=.75,colors={"N":"#663399"}))
    target=out/"figure_rc8_panels.tiff";req=out/"figure_rc8_request.json"
    req.write_text(json.dumps(dict(panels=[selected,p2],width=1800,columns=2,preview=False,output=str(target))),encoding="utf-8")
    subprocess.run(worker_command(req),check=True,timeout=100,**worker_kwargs())
    with Image.open(target) as im:
        assert im.width>3600 and im.height>=1350 and im.info["dpi"]==(600,600)
        im=im.convert("RGB")
        for panel in (im.crop((0,0,1800,1350)),im.crop((im.width-1800,0,im.width,1350))):
            assert ImageChops.difference(panel,Image.new("RGB",panel.size,"white")).getbbox()
            assert max(hi-lo for lo,hi in panel.getextrema())>50
    from figure_record import read_record, sidecar, digest
    rec=read_record(sidecar(target))
    assert rec["image_sha256"]==digest(target) and rec["application_version"]==__import__("version_info").APP_VERSION
    assert rec["panels"][0]["snapshot"]["data"]["positions"]==selected["snapshot"]["data"]["positions"]
    assert rec["panels"][1]["options"]["projection"]=="Perspective" and rec["width"]==1800
    # Test that the saved record can be restored into the actual figure panel list.
    w=app.png();root.update();w.figure_controls["apply_record"](rec)
    assert app._figure_panels==rec["panels"]
    w.figure_controls["close"]();root.update();app._figure_panels[:]=panels_before
    assert app.snapshot()==before and tuple(app.scene.ren.GetActiveCamera().GetPosition())==cam_before
    return {"status":"PASS","seconds":round(time.monotonic()-start,2),"figure_record":"PASS","scope":"actual asynchronous preview and multipanel TIFF export with verified render record; no timing threshold"}
