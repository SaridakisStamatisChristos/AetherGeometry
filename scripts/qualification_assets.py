"""Create original scientific figures from actual SDK computations."""
import sys,json
from pathlib import Path
from aethergeometry.experiments import GALLERY,new_project,request_for
from aethergeometry import GeometryEngine
from aethergeometry.render import render
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
manifest=[]
for name in GALLERY:
    p=new_project(name);r=GeometryEngine().run(p,request_for(p))
    assert r.status=="ok",r.diagnostics
    for fmt in ("svg","png"):
        path=out/(name+"."+fmt)
        metadata=render(p,format=fmt,out=path,result=r)
        manifest.append({"path":path.name,**metadata,"source":"original synthetic","license":"CC0-1.0"})
(out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
