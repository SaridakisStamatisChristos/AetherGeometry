import json
import threading
import zipfile
import math
from pathlib import Path
import numpy as np
import pytest
from pydantic import ValidationError
from aethergeometry import Project, GeometryEngine, OperationRequest
from aethergeometry.contracts import TriangleMesh, CoordinateSpace, Point, PointSet
from aethergeometry.project import Workspace, Conflict, export_bundle, import_bundle
from aethergeometry.experiments import new_project,request_for,cube
from aethergeometry.constructions import evaluate
from aethergeometry.interchange import import_data, exact_weld
from aethergeometry.jobs import Jobs

@pytest.mark.parametrize("bad",[float("nan"),float("inf"),True,1e10,"1"])
def test_invalid_coordinate(bad):
    with pytest.raises(ValidationError):Point(coordinates=[bad,0])
def test_index_and_units():
    d=cube()["data"];d["faces"][0][0]=True
    with pytest.raises(ValidationError):TriangleMesh.model_validate(d)
    d=cube()["data"];d["faces"][0][0]=2**63
    with pytest.raises(ValidationError):TriangleMesh.model_validate(d)
    with pytest.raises(ValidationError):CoordinateSpace(dimension=2,unit="mm",scale_to_si=1)
    with pytest.raises(ValidationError):PointSet(site_ids=["a","a"],coordinates=[[0,0],[1,1]])

def test_snapshot_alias_and_recovery(tmp_path,monkeypatch):
    p=new_project("orientation");raw=p.to_dict();clone=Project(raw)
    raw["objects"][0]["data"]["coordinates"][0]=20
    assert clone.sha256==p.sha256
    exposed=clone.to_dict();exposed["objects"].clear()
    assert len(clone.model.objects)==3
    path=tmp_path/"project.json";p.save(path)
    original=path.read_bytes()
    import aethergeometry.project as mod
    def failure(*args):raise OSError("injected replace failure")
    monkeypatch.setattr(mod.os,"replace",failure)
    with pytest.raises(OSError):p.apply_edit(0,{"name":"new"}).save(path,replace=True)
    assert path.read_bytes()==original

def test_workspace_conflict_and_history(tmp_path):
    p=new_project("orientation");ws=Workspace(tmp_path,p)
    results=[];barrier=threading.Barrier(2)
    def change(n):
        barrier.wait()
        try:ws.edit(0,{"name":n});results.append("ok")
        except Conflict:results.append("conflict")
    a=threading.Thread(target=change,args=("a",));b=threading.Thread(target=change,args=("b",));a.start();b.start();a.join();b.join()
    assert sorted(results)==["conflict","ok"]
    assert ws.history(1).model.name==p.model.name
    assert ws.current.revision==2
    assert ws.history(2,True).model.name in ("a","b")
    assert Project.load(ws.path).sha256==ws.current.sha256

def test_construction_degeneracy_and_recovery():
    p=new_project("triangle-centers");a=evaluate(p)
    assert a["nodes"]["circumcenter"]["status"]=="ok"
    data=p.to_dict()["objects"];data[2]["data"]["coordinates"]=[6,0]
    q=p.apply_edit(0,{"objects":data});b=evaluate(q,a["nodes"])
    assert b["nodes"]["circumcenter"]["status"]=="degenerate"
    data[2]["data"]["coordinates"]=[0,4]
    q=q.apply_edit(1,{"objects":data})
    assert evaluate(q,b["nodes"])["nodes"]["circumcenter"]["status"]=="ok"
    with pytest.raises(ValidationError):p.apply_edit(0,{"constructions":[{"id":"cycle","op":"point.midpoint","inputs":["cycle","a"]}]})

def test_bundle(tmp_path):
    p=new_project();path=tmp_path/"project.zip";export_bundle(p,path)
    assert import_bundle(path).sha256==p.sha256
    attack=tmp_path/"bad.zip"
    with zipfile.ZipFile(attack,"w") as z:z.writestr("../bad","bad")
    with pytest.raises(ValueError):import_bundle(attack)

def test_import_mesh_and_weld():
    obj=b"v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n"
    p=import_data(obj,"obj","mm")
    assert p.model.objects[0].data["faces"]==[[0,1,2]]
    with pytest.raises(ValueError):import_data(obj+b"f 0 1 2\n","obj","mm")
    facet="facet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\n"
    raw=("solid test\n"+facet+facet+"endsolid test\n").encode()
    m=import_data(raw,"stl","m").model.objects[0].data
    assert len(m["vertices"])==6
    welded=exact_weld(m)
    assert welded["before_vertices"]==6 and welded["after_vertices"]==3

def test_job_spawn_stale_and_cancel(tmp_path):
    import time
    p=new_project("orientation");ws=Workspace(tmp_path,p);jobs=Jobs(ws)
    try:
        job=jobs.submit(request_for(p))
        ws.edit(0,{"name":"changed"})
        deadline=time.monotonic()+25
        while jobs.get(job)["state"]=="running" and time.monotonic()<deadline:time.sleep(.03)
        assert jobs.get(job)["state"]=="stale"
        job=jobs.submit(request_for(ws.current))
        assert jobs.cancel(job)["state"]=="cancelled"
        assert not jobs.active
    finally:jobs.close()

def test_request_version():
    p=new_project()
    assert GeometryEngine().run(p,OperationRequest(op="unknown",input_ids=[],revision=0)).status=="unsupported"
    with pytest.raises(ValueError):GeometryEngine().run(p,OperationRequest(op="polygon.measure",input_ids=["p"],revision=1))
