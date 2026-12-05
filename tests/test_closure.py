"""Independent closure cases for persistence, geometry and publishing."""
import hashlib,math,zipfile
import pytest
from aethergeometry import Project,GeometryEngine
from aethergeometry.experiments import new_project,request_for,cloud,cube,frozen_sweep
from aethergeometry.project import export_bundle,import_bundle
from aethergeometry.interchange import import_data,preserve_source
from aethergeometry.kernel import intersect_lines,circle_line
from aethergeometry.spatial import convex_hull,voronoi_clipped,SpatialIndex
from aethergeometry.mesh import mesh_inspect,mesh_section
from aethergeometry.planar import polygon_measure,polygon_relation
from aethergeometry.render import render,animate

def test_bundle_source_integrity(tmp_path):
    raw=b"id,x,y\np,0,0\nq,1,1\n";p=import_data(raw,"csv","mm")
    preserve_source(raw,tmp_path)
    path=tmp_path/"portable.zip";export_bundle(p,path,source_root=tmp_path)
    restored=tmp_path/"restore";q=import_bundle(path,source_root=restored)
    assert q.sha256==p.sha256
    assert (restored/"sources"/hashlib.sha256(raw).hexdigest()).read_bytes()==raw
    with pytest.raises(ValueError):export_bundle(p,tmp_path/"bad.zip")
    with zipfile.ZipFile(path) as z:entries={n:z.read(n) for n in z.namelist()}
    entries["sources/"+hashlib.sha256(raw).hexdigest()]=b"modified"
    with zipfile.ZipFile(tmp_path/"tampered.zip","w") as z:
        for n,v in entries.items():z.writestr(n,v)
    with pytest.raises(ValueError):import_bundle(tmp_path/"tampered.zip",source_root=restored)

def test_line_reference_and_tangent():
    assert intersect_lines([0,0],[1,1],[0,1],[1,-2])["coordinates"]==[1/3,1/3]
    assert intersect_lines([0,0],[1,1],[1,1],[2,2])["kind"]=="infinite"
    assert intersect_lines([0,0],[1,1],[0,1],[1,1])["kind"]=="none"
    assert circle_line([0,0],1,[0,math.nextafter(1.,math.inf)],[1,0])["kind"]=="none"
    assert circle_line([0,0],1,[0,math.nextafter(1.,0.)],[1,0])["kind"]=="two"

def test_spatial_alias_trace_and_snapshot():
    d=cloud("p",[[0,0],[0,0],[1,0],[2,0]])["data"]
    h=convex_hull(d,trace=True);assert h["dimension"]==1 and h["aliases"]["s0"]==["s0","s1"]
    v=voronoi_clipped(d,[0,-1,2,1]);assert sum(x["area"] for x in v["cells"])==pytest.approx(4)
    idx=SpatialIndex(d);d["coordinates"][0]=[99,99]
    assert idx.query([0,0],2)[0]["site_id"]=="s0"
    p=new_project("nearest");a=frozen_sweep(p,"nearest","k",[1,2,-1]);b=frozen_sweep(p,"nearest","k",[1,2,-1])
    assert [r["item_id"] for r in a["runs"]]==[r["item_id"] for r in b["runs"]]
    assert a["runs"][-1]["result"]["status"]=="invalid_input"

def test_mesh_vertex_links_and_open_section():
    data=cube()["data"];data["faces"]=data["faces"][:-2];data["face_ids"]=data["face_ids"][:-2]
    section=mesh_section(data,[0,0,.5],[0,0,1]);assert section["area"] is None and section["open_or_branched_components"]
    d={"vertices":[[0,0,0],[1,0,0],[0,1,0],[-1,0,0],[0,-1,0]],
       "faces":[[0,1,2],[0,3,4]],"vertex_ids":["v0","v1","v2","v3","v4"],"face_ids":["f0","f1"]}
    assert "v0" in mesh_inspect(d)["nonmanifold_vertices"]
    assert mesh_section(cube()["data"],[0,0,0],[1,1,1])["isolated_points"]

def test_render_foreign_run_and_missing_encoder(tmp_path,monkeypatch):
    p=new_project("polygon-hole");r=GeometryEngine().run(p,request_for(p))
    with pytest.raises(ValueError):render(new_project("hole-overlay"),result=r)
    import aethergeometry.render as mod
    monkeypatch.setattr(mod.shutil,"which",lambda _:None)
    with pytest.raises(ValueError,match="numbered frames retained"):mod.video(p,tmp_path/"x.mp4",frames=2,width=320,height=240)
    assert not (tmp_path/"x.mp4").exists() and (tmp_path/"x.frames"/"manifest.json").is_file()
