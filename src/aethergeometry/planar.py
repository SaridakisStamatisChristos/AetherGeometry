"""GEOS double-precision topology; explicit source-preserving changes."""
import math
from shapely.ops import nearest_points
import shapely
from shapely.geometry import Polygon, Point, shape, mapping
from shapely.geometry.polygon import orient
from .contracts import PolygonData, DomainError

def polygon(data, allow_invalid=False):
    p=PolygonData.model_validate(data)
    g=Polygon(p.exterior,p.holes)
    if not allow_invalid and not g.is_valid: raise DomainError(shapely.is_valid_reason(g))
    return orient(g,sign=1) if g.is_valid else g

def geometry(data):
    g=shape(data)
    if not g.is_valid: raise DomainError(shapely.is_valid_reason(g))
    return g

def ring_area(ring):
    a=ring[0]
    xy=[(x-a[0],y-a[1]) for x,y in ring]
    return math.fsum(x*v-y*u for (x,y),(u,v) in zip(xy,xy[1:]+xy[:1]))/2

def polygon_measure(data):
    g=polygon(data)
    area=abs(ring_area(data["exterior"]))-sum(abs(ring_area(h)) for h in data.get("holes",[]))
    return {"area":g.area,"perimeter":g.length,"centroid":list(g.centroid.coords[0]) if not g.is_empty else None,
            "shoelace_area":area,"area_residual":abs(area-g.area),"valid":g.is_valid,"point_on_surface":list(g.representative_point().coords[0])}

def polygon_relation(a,b,relation):
    a=polygon(a)
    b=polygon(b) if "exterior" in b else Point(b["coordinates"])
    if relation=="distance": return {"distance":None if a.is_empty or b.is_empty else a.distance(b)}
    if relation=="nearest_points":
        if a.is_empty or b.is_empty:return {"distance":None,"points":[],"tie_policy":"undefined for empty input"}
        x,y=nearest_points(a,b)
        return {"distance":a.distance(b),"points":[list(x.coords[0]),list(y.coords[0])],"tie_policy":"one GEOS minimizer; uniqueness not asserted"}
    if relation not in {"contains","covers","touches","intersects","within"}: raise DomainError("unknown relation","unsupported")
    return {"value":bool(getattr(a,relation)(b)),"de9im":a.relate(b)}

def topology(g):
    if g.is_empty: return {"kind":g.geom_type,"empty":True,"area":0.,"components":0,"holes":0}
    children=list(g.geoms) if hasattr(g,"geoms") else [g]
    return {"kind":g.geom_type,"empty":False,"area":g.area,"components":len(children),
            "holes":sum(len(c.interiors) for c in children if c.geom_type=="Polygon")}

def polygon_overlay(a,b=None,operation="intersection",**params):
    g=polygon(a,allow_invalid=operation=="repair")
    before=topology(g); other=None
    if operation in ("union","intersection","difference","symmetric_difference"):
        other=polygon(b)
        out=getattr(g,operation)(other)
    elif operation=="buffer":
        distance=params.get("distance",0); resolution=params.get("quad_segs",16)
        if type(resolution) is not int or not 1<=resolution<=128 or not math.isfinite(distance): raise DomainError("invalid buffer parameters")
        out=g.buffer(distance,quad_segs=resolution,join_style=params.get("join_style","round"))
    elif operation=="precision":
        grid=params.get("grid")
        if grid is None or not math.isfinite(grid) or grid<0: raise DomainError("explicit nonnegative grid required")
        out=shapely.set_precision(g,grid)
    elif operation=="repair": out=shapely.make_valid(g)
    else: raise DomainError("unknown overlay","unsupported")
    if not out.is_valid: raise DomainError(shapely.is_valid_reason(out),"numerical_failure")
    samples=0
    if other is not None:
        x0=min(g.bounds[0],other.bounds[0]);y0=min(g.bounds[1],other.bounds[1])
        x1=max(g.bounds[2],other.bounds[2]);y1=max(g.bounds[3],other.bounds[3])
        tol=1e-10*max(x1-x0,y1-y0)
        for i in range(7):
            for j in range(7):
                q=Point(x0+(i+.5)*(x1-x0)/7,y0+(j+.5)*(y1-y0)/7)
                if min(g.boundary.distance(q),other.boundary.distance(q))<=tol: continue
                a,b=g.contains(q),other.contains(q)
                expected={"union":a or b,"intersection":a and b,"difference":a and not b,"symmetric_difference":a!=b}[operation]
                if out.contains(q)!=expected: raise DomainError("overlay sampled membership mismatch","numerical_failure")
                samples+=1
    return {"geometry":mapping(out),"source_geometry":mapping(g),"before":before,"after":topology(out),
            "area_delta":out.area-g.area,"operation":operation,"parameters":params,
            "backend_valid":True,"membership_samples":samples,"other_geometry":mapping(other) if other is not None else None}
