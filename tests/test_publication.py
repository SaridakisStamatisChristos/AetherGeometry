import json
import xml.etree.ElementTree as ET
import hashlib
import shutil
import pytest
from aethergeometry.experiments import new_project,GALLERY
from aethergeometry.render import render,animate,video
from aethergeometry.cli import main
from aethergeometry.studio.server import create_app
from fastapi.testclient import TestClient

@pytest.mark.parametrize("name",list(GALLERY))
def test_publication_gallery(name,tmp_path):
    p=new_project(name)
    svg=tmp_path/"figure.svg";png=tmp_path/"figure.png"
    r=render(p,format="svg",out=svg)
    assert hashlib.sha256(svg.read_bytes()).hexdigest()==r["sha256"]
    root=ET.fromstring(svg.read_bytes())
    for tag in root.iter():
        assert not tag.tag.endswith("script")
        for key,val in tag.attrib.items():
            if key.endswith("href"):assert not val.startswith(("http:","https:","javascript:"))
    render(p,format="png",out=png)
    assert png.read_bytes().startswith(b"\x89PNG")

def test_animation_manifest(tmp_path):
    p=new_project("hull");m=animate(p,tmp_path/"frames",frames=3,width=320,height=240)
    assert m["semantics"]=="actual monotone-chain trace" and m["frames"]==3
    for a in m["artifacts"]:assert hashlib.sha256((tmp_path/"frames"/a["path"]).read_bytes()).hexdigest()==a["sha256"]
    p=new_project("voronoi");m=animate(p,tmp_path/"cells",frames=3,width=320,height=240)
    assert m["semantics"]=="presentation-only result reveal"

def test_cli_parity(tmp_path,capsys):
    path=tmp_path/"demo"
    assert main(["new",str(path),"--template","polygon-hole"])==0
    capsys.readouterr()
    assert main(["run",str(path/"project.geom.json"),"--op","polygon.measure","--input","p","--out",str(tmp_path/"r.json")])==0
    r=json.loads(capsys.readouterr().out)
    assert r["output"]["area"]==12
    assert main(["render",str(path/"project.geom.json"),"--out",str(tmp_path/"f.svg")])==0

def test_api_security_and_parity(tmp_path):
    app=create_app(tmp_path,("testserver",))
    with TestClient(app) as c:
        assert c.get("/api/v1/health").json()=={"alive":True}
        assert c.get("/api/v1/health",headers={"Host":"foreign"}).status_code==403
        assert c.get("/api/v1/session",headers={"Origin":"http://foreign"}).status_code==403
        token=c.get("/api/v1/session").json()["token"]
        h={"X-Aether-Token":token}
        assert c.patch("/api/v1/projects/demo",json={"revision":0,"edit":{"name":"x"}}).status_code==403
        assert c.patch("/api/v1/projects/demo",json={"revision":8,"edit":{"name":"x"}},headers=h).status_code==409
        r=c.post("/api/v1/projects/demo/renders",json={"revision":0,"format":"json"},headers=h)
        assert r.status_code==200,r.text
        result=c.get(r.json()["url"]).json()
        assert result["output"]["area"]==12
        assert c.get("/api/v1/artifacts/not-a-file").status_code==404
