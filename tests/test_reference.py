"""Independent arithmetic and analytic reference fixtures through production SDK."""
from fractions import Fraction as F
import itertools
import math
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from aethergeometry import GeometryEngine, OperationRequest, orient2d, intersect_segments, convex_hull, delaunay, voronoi_clipped, nearest, polygon_overlay, mesh_inspect, mesh_section
from aethergeometry.kernel import triangle_centers, circle_line, circle_circle, barycentric
from aethergeometry.planar import polygon_measure, polygon_relation
from aethergeometry.spatial import polygon_index_query
from aethergeometry.experiments import cube, new_project, request_for, cloud, mesh, poly
from aethergeometry.contracts import DomainError

def cloud_data(xy): return cloud("p",xy)["data"]
def poly_data(xy,holes=()): return poly("p",xy,holes)["data"]
def rect(x,y,w,h): return poly_data([[x,y],[x+w,y],[x+w,y+h],[x,y+h]])
def tetra(): return mesh("t",[[0,0,0],[1,0,0],[0,1,0],[0,0,1]],[[0,2,1],[0,1,3],[0,3,2],[1,2,3]])["data"]
def sgn(x): return (x>0)-(x<0)
def oracle(a,b,c):
    # Independent determinant expansion; exact binary64 represented values.
    a,b,c=[tuple(F(float(x)) for x in p) for p in (a,b,c)]
    return sgn(a[0]*b[1]+b[0]*c[1]+c[0]*a[1]-a[1]*b[0]-b[1]*c[0]-c[1]*a[0])

def test_orientation_reference():
    assert orient2d((0,0),(2,0),(1,3))==1
    assert orient2d((0,0),(134217729,134217728),(134217728,134217727))==-1
    assert orient2d((0,0),(2,2),(4,4))==0
    grid=list(itertools.product(range(-1,2),repeat=2))
    for a,b,c in itertools.product(grid,repeat=3):
        assert orient2d(a,b,c)==oracle(a,b,c)

@given(st.tuples(st.integers(-100000,100000),st.integers(-100000,100000)),
       st.tuples(st.integers(-100000,100000),st.integers(-100000,100000)),
       st.tuples(st.integers(-100000,100000),st.integers(-100000,100000)))
@settings(max_examples=150,derandomize=True,deadline=None)
def test_orientation_properties(a,b,c):
    result=orient2d(a,b,c)
    assert result==oracle(a,b,c)==-orient2d(a,c,b)
    shift=lambda p:(p[0]+1024,p[1]-2048)
    assert result==orient2d(shift(a),shift(b),shift(c))

def test_segments_reference():
    assert intersect_segments((0,0),(2,2),(0,2),(2,0))["coordinates"]==(1,1)
    assert intersect_segments((0,0),(3,0),(1,0),(4,0))["coordinates"]==[[1,0],[3,0]]
    assert intersect_segments((0,0),(0,0),(1,1),(1,1))["kind"]=="none"
    assert intersect_segments((1,1),(1,1),(0,0),(2,2))["kind"]=="point"
    assert intersect_segments((0,0),(1,1),(1,1),(2,0))["kind"]=="point"

def test_segments_exhaustive():
    # Independent parametric solve, plus one-dimensional projections for collinear cases.
    grid=list(itertools.product(range(-1,2),repeat=2))
    def ref(a,b,c,d):
        u=(b[0]-a[0],b[1]-a[1]);v=(d[0]-c[0],d[1]-c[1]);w=(c[0]-a[0],c[1]-a[1])
        det=u[0]*v[1]-u[1]*v[0]
        if det:
            t=F(w[0]*v[1]-w[1]*v[0],det);s=F(w[0]*u[1]-w[1]*u[0],det)
            return "point" if 0<=t<=1 and 0<=s<=1 else "none"
        if a==b==c==d:return "point"
        if oracle(a,b,c) or oracle(a,b,d) or oracle(c,d,a) or oracle(c,d,b):return "none"
        interval=[(max(min(a[i],b[i]),min(c[i],d[i])),min(max(a[i],b[i]),max(c[i],d[i]))) for i in (0,1)]
        if any(lo>hi for lo,hi in interval):return "none"
        return "overlap_segment" if any(lo<hi for lo,hi in interval) else "point"
    for a,b,c,d in itertools.product(grid,repeat=4):
        assert intersect_segments(a,b,c,d)["kind"]==ref(a,b,c,d)

def test_triangle_and_circles():
    r=triangle_centers((0,0),(3,0),(0,4))
    assert r["circumcenter"]==pytest.approx([1.5,2])
    assert r["circumradius"]==pytest.approx(2.5)
    assert r["incenter"]==pytest.approx([1,1])
    assert barycentric((.5,.5),(0,0),(2,0),(0,2))["weights"]==[.5,.25,.25]
    assert circle_line((0,0),1,(0,0),(1,0))["points"]==[[-1,0],[1,0]]
    assert circle_line((0,0),1,(0,1),(1,0))["kind"]=="tangent"
    assert circle_line((0,0),1,(0,2),(1,0))["kind"]=="none"
    assert circle_circle((0,0),1,(0,0),1)["kind"]=="infinite"
    assert circle_circle((0,0),0,(0,0),0)["kind"]=="tangent"
    with pytest.raises(DomainError):triangle_centers((0,0),(1,1),(2,2))

def test_polygon_hole():
    p=rect(0,0,4,4);p["holes"]=[[[1,1],[1,3],[3,3],[3,1]]]
    r=polygon_measure(p)
    assert r["area"]==12 and r["centroid"]==pytest.approx([2,2]) and r["perimeter"]==24
    assert polygon_relation(p,{"coordinates":[0,0]},"covers")["value"]
    assert not polygon_relation(p,{"coordinates":[0,0]},"contains")["value"]
    assert not polygon_relation(p,{"coordinates":[2,2]},"covers")["value"]

def test_overlay():
    a,b=rect(0,0,2,2),rect(1,0,2,2)
    assert [polygon_overlay(a,b,operation=o)["after"]["area"] for o in ("union","intersection","difference","symmetric_difference")]==[6,2,2,4]
    assert polygon_overlay(a,rect(2,0,1,2))["geometry"]["type"]=="LineString"
    assert polygon_overlay(a,rect(2,2,1,1))["geometry"]["type"]=="Point"
    bow=poly_data([[0,0],[2,2],[0,2],[2,0]])
    with pytest.raises(DomainError):polygon_measure(bow)
    assert polygon_overlay(bow,operation="repair")["backend_valid"]
    assert polygon_overlay(rect(0,0,.1,2),operation="precision",grid=1)["after"]["empty"]
    assert polygon_overlay(a,rect(9,9,1,1))["after"]["empty"]

@given(st.integers(-100,100),st.integers(-100,100),st.integers(1,20),st.integers(1,20),st.integers(-20,20))
@settings(max_examples=100,derandomize=True,deadline=None)
def test_overlay_area_identity(x,y,w,h,dx):
    a=rect(x,y,w,h);b=rect(x+dx,y,w,h)
    u=polygon_overlay(a,b,operation="union")["after"]["area"]
    i=polygon_overlay(a,b,operation="intersection")["after"]["area"]
    assert i==max(0,w-abs(dx))*h
    assert u+i==2*w*h

def test_hull_exhaustive():
    grid=list(itertools.product(range(-1,2),repeat=2))
    for mask in range(1<<len(grid)):
        pts=[p for j,p in enumerate(grid) if mask>>j&1]
        h=convex_hull(cloud_data(pts))
        v=h["vertices"]
        assert set(v)<=set(pts)
        if h["dimension"]==2:
            for a,b in zip(v,v[1:]+v[:1]):
                assert all(oracle(a,b,p)>=0 for p in pts)
        elif h["dimension"]==1:
            assert all(oracle(v[0],v[1],p)==0 for p in pts)
    h=convex_hull(cloud_data([[0,0],[1,0],[1,1],[0,1],[.5,.5]]),trace=True)
    assert h["area"]==1 and h["perimeter"]==4 and h["trace"]

def test_delaunay_reference():
    data=cloud_data([[0,0],[1,0],[1,1],[0,1],[.5,.5]])
    d=delaunay(data)
    assert len(d["faces"])==4 and d["area"]==pytest.approx(1)
    assert len(delaunay(cloud_data([[0,0],[1,0],[1,1],[0,1]]))["faces"])==2
    with pytest.raises(DomainError):delaunay(cloud_data([[0,0],[1,1],[2,2]]))
    d=delaunay(cloud_data([[0,0],[1,0],[0,1],[0,0]]))
    assert len(d["faces"])==1 and len(d["aliases"]["s0"])==2

def test_voronoi_reference():
    r=voronoi_clipped(cloud_data([[-.5,0],[.5,0]]),[-1,-1,1,1])
    assert [c["area"] for c in r["cells"]]==pytest.approx([2,2])
    r=voronoi_clipped(cloud_data([[0,0]]),[-1,-1,1,1])
    assert r["cells"][0]["area"]==4
    with pytest.raises(DomainError):voronoi_clipped(cloud_data([[2,0]]),[-1,-1,1,1])

def test_nearest_brute_force():
    rng=np.random.Generator(np.random.PCG64(42))
    for _ in range(100):
        p=rng.normal(size=(30,2)).tolist();q=rng.normal(size=2).tolist()
        expected=sorted(range(len(p)),key=lambda i:(math.dist(p[i],q),"s"+str(i)))[:5]
        actual=nearest(cloud_data(p),q,5)
        assert [x["site_id"] for x in actual]==["s"+str(i) for i in expected]
    data=cloud_data([[0,0],[0,0],[1,0],[-1,0]])
    assert [x["site_id"] for x in nearest(data,[0,0],10,0)]==["s0","s1"]
    assert nearest(cloud_data([]),[0,0])==[]
    assert [x["site_id"] for x in nearest(data,[0,0],10)]==["s0","s1","s2","s3"]

def test_strtree():
    l=poly_data([[0,0],[2,0],[2,.5],[.5,.5],[.5,2],[0,2]])
    r=polygon_index_query({"l":l},{"type":"Point","coordinates":[1,1]})
    assert r=={"candidates":["l"],"intersects":[]}

def test_mesh_analytic():
    t=tetra();r=mesh_inspect(t)
    assert [r[k] for k in ("vertices","edges","faces","euler_characteristic")]==[4,6,4,2]
    assert r["surface_area"]==pytest.approx((3+math.sqrt(3))/2)
    assert r["raw_signed_volume"]==pytest.approx(1/6)
    assert r["physical_volume"] is None
    t["faces"]=t["faces"][:-1];t["face_ids"]=t["face_ids"][:-1]
    assert not mesh_inspect(t)["watertight_topology"]
    c=cube()["data"];r=mesh_inspect(c)
    assert r["surface_area"]==pytest.approx(6) and r["raw_signed_volume"]==pytest.approx(1)
    section=mesh_section(c,[0,0,.5],[0,0,1])
    assert section["area"]==pytest.approx(1)
    assert not mesh_section(c,[0,0,2],[0,0,1])["segments"]
    assert mesh_section(c,[0,0,0],[0,0,1])["coplanar_faces"]

@pytest.mark.parametrize("name",["orientation","triangle-centers","circle-line","polygon-hole","hole-overlay","hull","delaunay","voronoi","nearest","repair","mesh-inspect","mesh-section"])
def test_gallery_real_engine(name):
    p=new_project(name);r=GeometryEngine().run(p,request_for(p))
    assert r.status=="ok",r.diagnostics
    assert r.input_hash and r.revision==p.revision
