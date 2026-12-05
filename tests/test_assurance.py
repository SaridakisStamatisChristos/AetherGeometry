import json,math,random,struct
from pathlib import Path
import numpy as np
import pytest
from jsonschema import Draft202012Validator
from aethergeometry import Project,GeometryEngine
from aethergeometry.contracts import DomainError
from aethergeometry.experiments import new_project,request_for,cube,cloud,GALLERY
from aethergeometry.kernel import circle_line,barycentric,orient2d
from aethergeometry.mesh import mesh_section,mesh_inspect
from aethergeometry.spatial import delaunay,voronoi_clipped
from aethergeometry.interchange import import_data,exact_weld
from aethergeometry.project import Workspace,schema
from aethergeometry.transforms import transform_object

def test_100_constructive_adversaries():
    r=random.Random(1024)
    for i in range(100):
        a,b=r.randint(1,1000),r.randint(1,1000);x,y=r.randint(-1000,1000),r.randint(-1000,1000)
        weights=barycentric((x+a/4,y+b/4),(x,y),(x+a,y),(x,y+b))["weights"]
        assert weights==[.5,.25,.25]
        radius=r.randint(1,1000)
        for h,kind in ((radius,"tangent"),(radius+1,"none"),(radius/2,"two")):
            out=circle_line((x,y),radius,(x,y+h),(1,0))
            assert out["kind"]==kind
            for point in out["points"]:assert math.dist(point,(x,y))==pytest.approx(radius)

def test_100_spatial_adversaries():
    rng=np.random.default_rng(991)
    for i in range(100):
        # Distinct bounded rational grid sites with noncollinear anchors.
        pts=[[0.,0.],[1.,0.],[0.,1.],*rng.uniform(.1,.8,(3,2)).tolist()]
        d=cloud("p",pts)["data"]
        out=delaunay(d)
        expected=0.
        for a in pts:
            for b in pts:
                if a!=b and all((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])>=0 for c in pts):
                    expected+=(a[0]*b[1]-a[1]*b[0])/2
        assert out["area"]==pytest.approx(expected,rel=1e-10)
        lookup=dict(zip(out["site_ids"],out["coordinates"]))
        for face in out["faces"]:
            v=np.array([lookup[k] for k in face])
            cc=np.linalg.solve(2*(v[1:]-v[0]),np.sum(v[1:]**2,axis=1)-np.sum(v[0]**2))
            radius=np.sum((v[0]-cc)**2)
            for p in pts:assert np.sum((np.array(p)-cc)**2)>=radius-1e-10
        out=voronoi_clipped(d,[-1,-1,2,2])
        assert sum(c["area"] for c in out["cells"])==pytest.approx(9)
        for c in out["cells"]:
            site=pts[int(c["site_id"][1:])]
            for v in c["vertices"]:
                assert math.dist(v,site)<=min(math.dist(v,p) for p in pts)+1e-8

def test_100_mesh_adversaries():
    rng=random.Random(104)
    for i in range(100):
        scale=rng.randint(1,30);shift=np.array([rng.randint(-100,100) for _ in range(3)])
        d=cube(scale)["data"];d["vertices"]=(np.array(d["vertices"])+shift).tolist()
        out=mesh_inspect(d);assert out["raw_signed_volume"]==pytest.approx(scale**3)
        assert out["surface_area"]==pytest.approx(6*scale**2)
        section=mesh_section(d,(shift+[0,0,scale/2]).tolist(),[0,0,1])
        assert section["area"]==pytest.approx(scale**2)
        assert section["basis_orthogonality_residual"]<1e-12
        assert section["max_reconstruction_residual"]<1e-10
        d["faces"][0].reverse()
        assert mesh_inspect(d)["winding_conflicts"]

def test_binary_stl_and_transform():
    facet=struct.pack("<12fH",0,0,1,0,0,0,1,0,0,0,1,0,0)
    raw=b"x"*80+struct.pack("<I",2)+facet*2
    p=import_data(raw,"stl","mm")
    d=p.model.objects[0].data
    assert len(d["vertices"])==6 and exact_weld(d)["after_vertices"]==3
    a=new_project("orientation")
    src=a.model.space.model_dump(mode="json")
    target={"dimension":2,"unit":"mm","scale_to_si":.001}
    mapped=[transform_object(o,[[ -1,0],[0,1]],[0,0],src,target) for o in a.model.objects]
    assert all(x["determinant_sign"]==-1 for x in mapped)
    assert orient2d(*(x["object"]["data"]["coordinates"] for x in mapped))==-1
    with pytest.raises(DomainError):transform_object(a.model.objects[0],[[0,0],[0,1]],[0,0],src,target)

def test_persistent_history_recovery(tmp_path):
    p=new_project();ws=Workspace(tmp_path,p)
    ws.edit(0,{"name":"new"})
    ws=Workspace(tmp_path,p);assert ws.current.revision==1
    assert ws.history(1).model.name==p.model.name
    ws.path.write_text("corrupt")
    recovered=Workspace(tmp_path,p)
    assert recovered.current.revision==2 and recovered.recovery_notice
    assert list(tmp_path.glob("recovered-*.json"))

@pytest.mark.parametrize("name",list(GALLERY))
def test_schema_gallery_and_edit(name):
    p=new_project(name);v=Draft202012Validator(schema("project"));v.validate(p.to_dict())
    r=GeometryEngine().run(p,request_for(p));assert r.status=="ok"
    Draft202012Validator(schema("result")).validate(r.model_dump(mode="json"))
    rows=p.to_dict()["objects"];o=rows[0];d=o["data"]
    if o["kind"]=="point":d["coordinates"]=[.125,.125]
    elif o["kind"]=="circle":d["radius"]*=1.1
    elif o["kind"]=="polygon":d["exterior"][0][0]-=.125
    elif o["kind"]=="point_set":d["coordinates"][0]=[x*.9 for x in d["coordinates"][0]] if any(d["coordinates"][0]) else [.05,.05]
    elif o["kind"]=="triangle_mesh":d["vertices"]=[[1.125*x for x in v] for v in d["vertices"]]
    q=p.apply_edit(0,{"objects":rows});assert q.sha256!=p.sha256
    v.validate(q.to_dict());actual=GeometryEngine().run(q,request_for(q))
    assert actual.input_hash!=r.input_hash and actual.status=="ok",actual.diagnostics
