"""Stable IDs and bounded original-coordinate spatial algorithms."""
from fractions import Fraction as F
import math
import numpy as np
from scipy.spatial import Delaunay, QhullError, cKDTree
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
from .contracts import PointSet, DomainError
from .kernel import orient2d, incircle, point
from .planar import ring_area

def unique(data):
    p=PointSet.model_validate(data); groups={}
    for i,xy in zip(p.site_ids,p.coordinates): groups.setdefault(xy,[]).append(i)
    pts=sorted(groups); ids=[min(groups[x]) for x in pts]
    aliases={min(groups[x]):sorted(groups[x]) for x in pts}
    return pts,ids,aliases

def convex_hull(data, trace=False):
    p,ids,aliases=unique(data)
    if trace and len(p)>512: raise DomainError("trace exceeds 512-site cap","budget_exceeded")
    events=[]
    def chain(order,name):
        h=[]
        for i in order:
            while len(h)>=2 and orient2d(p[h[-2]],p[h[-1]],p[i])<=0:
                x=h.pop()
                if trace: events.append({"chain":name,"event":"pop","site_id":ids[x],"stack":[ids[j] for j in h]})
            h.append(i)
            if trace: events.append({"chain":name,"event":"push","site_id":ids[i],"stack":[ids[j] for j in h]})
        return h
    if len(p)<2: idx=list(range(len(p)))
    else: idx=chain(range(len(p)),"lower")[:-1]+chain(range(len(p)-1,-1,-1),"upper")[:-1]
    xy=[p[i] for i in idx]; dimension=-1 if not xy else min(len(xy)-1,2)
    if dimension==2:
        if any(orient2d(xy[i-2],xy[i-1],xy[i])<=0 for i in range(len(xy))):
            raise DomainError("hull convexity failure","numerical_failure")
        # Binary fan search: exact tests, O(log h) per original unique point.
        def covers(q):
            a=xy[0]
            if orient2d(a,xy[1],q)<0 or orient2d(a,xy[-1],q)>0: return False
            lo,hi=1,len(xy)-1
            while hi-lo>1:
                mid=(lo+hi)//2
                if orient2d(a,xy[mid],q)>=0: lo=mid
                else: hi=mid
            return orient2d(xy[lo],xy[hi],q)>=0
        if not all(covers(q) for q in p): raise DomainError("hull containment failure","numerical_failure")
    elif dimension==1:
        if not all(orient2d(xy[0],xy[1],q)==0 and all(min(a,b)<=c<=max(a,b) for a,b,c in zip(xy[0],xy[1],q)) for q in p):
            raise DomainError("segment hull containment failure","numerical_failure")
    return {"dimension":dimension,"vertices":xy,"vertex_ids":[ids[i] for i in idx],"aliases":aliases,
            "area":abs(ring_area(xy)) if dimension==2 else 0.,
            "perimeter":sum(math.dist(x,y) for x,y in zip(xy,xy[1:]+xy[:1])) if dimension==2 else (math.dist(*xy) if dimension==1 else 0.),
            "trace":events}

def delaunay(data):
    p,ids,aliases=unique(data)
    h=convex_hull(data)
    if h["dimension"]!=2: raise DomainError("Delaunay requires rank two","degenerate")
    xy=np.array(p)
    try: d=Delaunay(xy,qhull_options="Qbb Qc Qz Q12")
    except QhullError as e: raise DomainError(str(e),"numerical_failure") from e
    if len(d.coplanar) or set(d.simplices.ravel())!=set(range(len(p))): raise DomainError("omitted sites","numerical_failure")
    faces=[]; incidence={}
    for raw in d.simplices:
        a,b,c=map(int,raw); s=orient2d(p[a],p[b],p[c])
        if not s: raise DomainError("zero simplex","numerical_failure")
        if s<0: b,c=c,b
        f=(a,b,c); j=f.index(min(f)); f=f[j:]+f[:j]; faces.append(f)
    faces.sort()
    area=math.fsum(abs(ring_area([p[i] for i in f])) for f in faces)
    tol=1e-9*max(h["area"],1e-300)
    if abs(area-h["area"])>tol: raise DomainError("triangulation area mismatch","numerical_failure")
    for idx,f in enumerate(faces):
        for a,b in zip(f,f[1:]+f[:1]): incidence.setdefault(tuple(sorted((a,b))),[]).append(idx)
    if any(len(v)>2 for v in incidence.values()): raise DomainError("edge incidence","numerical_failure")
    exhaustive=len(p)<=64
    if exhaustive:
        for f in faces:
            for j in range(len(p)):
                if j not in f and incircle(*(p[i] for i in f),p[j])>0: raise DomainError("nonempty circumdisk","numerical_failure")
        polys=[Polygon([p[i] for i in f]) for f in faces]; tree=STRtree(polys)
        for i,g in enumerate(polys):
            for j in tree.query(g):
                if j>i and g.intersection(polys[j]).area>tol: raise DomainError("overlapping faces","numerical_failure")
    else:
        for edge,fs in incidence.items():
            if len(fs)==2:
                f=faces[fs[0]]; j=next(i for i in faces[fs[1]] if i not in edge)
                if incircle(*(p[i] for i in f),p[j])>0: raise DomainError("local empty-circle check failed","numerical_failure")
    return {"coordinates":p,"site_ids":ids,"faces":[[ids[i] for i in f] for f in faces],"aliases":aliases,
            "edges":[{"sites":[ids[i] for i in e],"incident_faces":fs} for e,fs in sorted(incidence.items())],
            "area":area,"hull_area":h["area"],"area_residual":abs(area-h["area"]),
            "coverage":"exhaustive" if exhaustive else "local_incidence","qhull_options":"Qbb Qc Qz Q12"}

def voronoi_clipped(data,window):
    p,ids,aliases=unique(data)
    if not p: raise DomainError("no sites","degenerate")
    if len(p)>256: raise DomainError("Voronoi cap 256 sites","budget_exceeded")
    if len(window)!=4: raise DomainError("window must be xmin,ymin,xmax,ymax")
    x0,y0=point(window[:2]); x1,y1=point(window[2:])
    if not (x0<x1 and y0<y1): raise DomainError("invalid window")
    if any(not (x0<=x<=x1 and y0<=y<=y1) for x,y in p): raise DomainError("outside window")
    # Exact rational half-plane clipping for original represented coordinates.
    box=[(F(x),F(y)) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
    sites=[tuple(map(F,v)) for v in p]; cells=[]
    for i,s in enumerate(sites):
        ring=box[:]
        for j,q in enumerate(sites):
            if i==j: continue
            d=(q[0]-s[0],q[1]-s[1]); n=d[0]**2+d[1]**2
            def side(v): return n-2*(d[0]*(v[0]-s[0])+d[1]*(v[1]-s[1]))
            new=[]
            for a,b in zip(ring,ring[1:]+ring[:1]):
                fa,fb=side(a),side(b)
                if fa>=0: new.append(a)
                if (fa<0<fb) or (fb<0<fa):
                    t=fa/(fa-fb); new.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
            ring=new
            if not ring: break
            if any(max(v.numerator.bit_length(),v.denominator.bit_length())>4096 for xy in ring for v in xy):
                raise DomainError("rational construction cap","budget_exceeded")
        xy=[tuple(map(float,v)) for v in ring]; g=Polygon(xy)
        if not g.is_valid or g.is_empty: raise DomainError("rounded Voronoi cell invalid","numerical_failure")
        cells.append({"site_id":ids[i],"vertices":xy,"area":g.area,
                      "window_edges":[k for k,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])) if any(a[j]==b[j]==v for j,v in ((0,F(x0)),(0,F(x1)),(1,F(y0)),(1,F(y1))))]})
    area=math.fsum(c["area"] for c in cells); target=(x1-x0)*(y1-y0); tol=1e-9*target
    if abs(area-target)>tol: raise DomainError("partition area residual","numerical_failure")
    geoms=[Polygon(c["vertices"]) for c in cells]; tree=STRtree(geoms)
    max_violation=0.
    scale=max(x1-x0,y1-y0); vertex_tol=1e-9*scale**2
    for i,g in enumerate(geoms):
        for x,y in cells[i]["vertices"]:
            sx,sy=p[i]
            for qx,qy in p:
                dx,dy=qx-sx,qy-sy
                violation=2*(dx*(x-sx)+dy*(y-sy))-(dx*dx+dy*dy)
                max_violation=max(max_violation,violation)
                if violation>vertex_tol: raise DomainError("Voronoi vertex violates nearest-site inequality","numerical_failure")
        if g.distance(Point(p[i]))>1e-9*max(x1-x0,y1-y0): raise DomainError("site outside cell","numerical_failure")
        for j in tree.query(g):
            if j>i and g.intersection(geoms[j]).area>tol: raise DomainError("overlapping Voronoi cells","numerical_failure")
    return {"cells":cells,"aliases":aliases,"window":window,"area":area,"area_residual":abs(area-target),"coverage":"partition","max_vertex_violation":max_violation,"vertex_tolerance":vertex_tol,"construction":"exact rational clipping; rounded binary64 vertices"}

class SpatialIndex:
    def __init__(self,data):
        p=PointSet.model_validate(data)
        self.ids=p.site_ids
        self.xy=np.array(p.coordinates,dtype=float).reshape(-1,2)
        self.xy.flags.writeable=False
        self.tree=cKDTree(self.xy,copy_data=True)
        self.extent=float(np.max(np.abs(self.xy),initial=0))
    def query(self,q,k=1,radius=None):
        q=point(q)
        if type(k) is not int or k<0: raise DomainError("invalid k")
        if radius is not None and (not math.isfinite(radius) or radius<0): raise DomainError("invalid radius")
        k=min(k,len(self.ids))
        if not k: return []
        distances,_=self.tree.query(q,k=k)
        cutoff=float(np.max(distances))
        if radius is not None: cutoff=min(cutoff,radius)
        # Conservative outward candidate radius; exact squared distances decide ties and inclusion.
        pad=8*np.finfo(float).eps*max(cutoff,abs(q[0]),abs(q[1]),self.extent,1.)
        candidates=self.tree.query_ball_point(q,cutoff+pad)
        fq=tuple(map(F,q)); fr=F(radius)**2 if radius is not None else None
        values=[]
        for j in candidates:
            d2=sum((F(float(v))-w)**2 for v,w in zip(self.xy[j],fq))
            if fr is None or d2<=fr: values.append((d2,self.ids[j],j))
        values.sort()
        return [{"site_id":i,"distance":math.sqrt(float(d)),"coordinates":self.xy[j].tolist()} for d,i,j in values[:k]]

def nearest(data,q,k=1,radius=None):
    return SpatialIndex(data).query(q,k,radius)

def radius_query(data,q,radius):
    idx=SpatialIndex(data)
    return idx.query(q,len(idx.ids),radius)

def polygon_index_query(polygons,query):
    from .planar import polygon
    from shapely.geometry import shape
    ids=sorted(polygons); geoms=[polygon(polygons[i]) for i in ids]; tree=STRtree(geoms)
    q=shape(query)
    return {"candidates":sorted(ids[i] for i in tree.query(q)),
            "intersects":sorted(ids[i] for i in tree.query(q,predicate="intersects"))}
