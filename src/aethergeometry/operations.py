"""Shared SDK dispatch. Only registered named operations can execute."""
from dataclasses import dataclass
import importlib.metadata as md
from time import perf_counter
from typing import Callable
from uuid import uuid4
import math
import shapely
from shapely.errors import GEOSException
from pydantic import ValidationError
from .contracts import OperationRequest, OperationResult, DomainError, digest
from .project import Project
from . import kernel as k, planar as p, spatial as s, mesh as m

@dataclass(frozen=True)
class Spec:
    inputs: tuple[tuple[str,...],...]
    function: Callable
    quality: str
    backend: str
    parameters: tuple[str,...]=()
    description: str=""

def coords(obj): return obj["coordinates"]
def signop(a,b,c):
    x,y,z=map(coords,(a,b,c)); exact=k.orient2d(x,y,z)
    approx=(y[0]-x[0])*(z[1]-x[1])-(y[1]-x[1])*(z[0]-x[0])
    return {"sign":exact,"classification":("RIGHT","COLLINEAR","LEFT")[exact+1],"approximate_determinant":approx}
def intersect(a,b): return k.intersect_segments(a["a"],a["b"],b["a"],b["b"])
def lines(a,b): return k.intersect_lines(a["point"],a["direction"],b["point"],b["direction"])
def tri(a,b,c): return k.triangle_centers(*map(coords,(a,b,c)))
def relation(a,b,relation): return p.polygon_relation(a,b,relation)
def overlay(a,b,operation="intersection"): return p.polygon_overlay(a,b,operation=operation)
def section(a,origin,normal,tolerance=0.): return m.mesh_section(a,origin,normal,tolerance)
def cloud(a,**kw): return s.convex_hull(a,**kw)
def buffer(a,distance,quad_segs=16,join_style="round"): return p.polygon_overlay(a,operation="buffer",distance=distance,quad_segs=quad_segs,join_style=join_style)
def precision(a,grid): return p.polygon_overlay(a,operation="precision",grid=grid)
def repair(a): return p.polygon_overlay(a,operation="repair")
def circleline(a,b): return k.circle_line(a["center"],a["radius"],b["point"],b["direction"])
def circlecircle(a,b): return k.circle_circle(a["center"],a["radius"],b["center"],b["radius"])
def midpoint(a,b): return {"coordinates":k.midpoint(coords(a),coords(b))}
def bisector(a,b): return k.perpendicular_bisector(coords(a),coords(b))
def projection(a,b): return k.project(coords(a),b["a"],b["b"],True)
def barycentric(a,b,c,d): return k.barycentric(*map(coords,(a,b,c,d)))
def linepoints(a,b): return k.line_from_points(coords(a),coords(b))
def anglebisector(a,b,c): return k.angle_bisector(*map(coords,(a,b,c)))
def circlecenter(a,b): return k.circle_from_center_point(coords(a),coords(b))
def circlethree(a,b,c): return k.circle_through_three(*map(coords,(a,b,c)))
def lineprojection(a,b):
    p=b["point"];d=b["direction"]
    return k.project(coords(a),p,[x+y for x,y in zip(p,d)])
def meshweld(a):
    from .interchange import exact_weld
    before=m.mesh_inspect(a)
    out=exact_weld(a)
    out["before_topology"]=before
    out["after_topology"]=m.mesh_inspect(out["mesh"])
    return out

P=("point",); S=("segment",); L=("line",); C=("circle",); G=("polygon",); Q=("point_set",); M=("triangle_mesh",)
REGISTRY={
    "orient2d":Spec((P,P,P),signop,"exact_predicate","fractions"),
    "segment.intersection":Spec((S,S),intersect,"analytic_constructed","fractions"),
    "line.intersection":Spec((L,L),lines,"analytic_constructed","fractions"),
    "segment.projection":Spec((P,S),projection,"approximate","numpy"),
    "point.midpoint":Spec((P,P),midpoint,"analytic_constructed","python"),
    "line.perpendicular_bisector":Spec((P,P),bisector,"analytic_constructed","python"),
    "line.from_points":Spec((P,P),linepoints,"analytic_constructed","python"),
    "line.angle_bisector":Spec((P,P,P),anglebisector,"approximate","python"),
    "line.projection":Spec((P,L),lineprojection,"approximate","numpy"),
    "point.distance":Spec((P,P),lambda a,b:{"distance":math.dist(coords(a),coords(b))},"analytic_constructed","python"),
    "circle.from_center_point":Spec((P,P),circlecenter,"analytic_constructed","python"),
    "circle.through_three":Spec((P,P,P),circlethree,"validated_numeric","numpy"),
    "triangle.centers":Spec((P,P,P),tri,"validated_numeric","numpy"),
    "triangle.barycentric":Spec((P,P,P,P),barycentric,"analytic_constructed","fractions"),
    "circle.line_intersection":Spec((C,L),circleline,"analytic_constructed","fractions"),
    "circle.intersection":Spec((C,C),circlecircle,"analytic_constructed","fractions"),
    "polygon.measure":Spec((G,),p.polygon_measure,"validated_numeric","shapely"),
    "polygon.relation":Spec((G,("polygon","point")),relation,"approximate","shapely",("relation",)),
    "polygon.overlay":Spec((G,G),overlay,"approximate","shapely",("operation",)),
    "polygon.buffer":Spec((G,),buffer,"approximate","shapely",("distance","quad_segs","join_style")),
    "polygon.precision":Spec((G,),precision,"approximate","shapely",("grid",)),
    "polygon.repair":Spec((G,),repair,"approximate","shapely"),
    "point_set.hull":Spec((Q,),cloud,"analytic_constructed","fractions",("trace",)),
    "point_set.delaunay":Spec((Q,),s.delaunay,"validated_numeric","scipy"),
    "point_set.voronoi":Spec((Q,),s.voronoi_clipped,"validated_numeric","fractions",("window",)),
    "point_set.nearest":Spec((Q,),lambda a,**kw:{"neighbors":s.nearest(a,**kw)},"validated_numeric","scipy",("q","k","radius")),
    "point_set.radius":Spec((Q,),lambda a,**kw:{"neighbors":s.radius_query(a,**kw)},"validated_numeric","scipy",("q","radius")),
    "mesh.inspect":Spec((M,),m.mesh_inspect,"unverified","numpy"),
    "mesh.exact_weld":Spec((M,),meshweld,"analytic_constructed","python"),
    "mesh.section":Spec((M,),section,"approximate","numpy",("origin","normal","tolerance")),
}

def versions():
    result={}
    for name in ("numpy","scipy","shapely","trimesh","matplotlib","fastapi","uvicorn"):
        try: result[name]=md.version(name)
        except md.PackageNotFoundError: result[name]="unavailable"
    result["geos"]=shapely.geos_version_string
    return result

def capabilities():
    import shutil
    return {"backends":versions(),"cpu":True,"gpu_required":False,"network_required":False,
            "ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe"),
            "operations":[{"op":name,"version":1,"inputs":x.inputs,"parameters":x.parameters,"quality":x.quality,"backend":x.backend} for name,x in REGISTRY.items()]}

class GeometryEngine:
    def run(self,project:Project,request:OperationRequest):
        request=OperationRequest.model_validate(request)
        model=project.model
        if request.revision!=model.revision: raise ValueError("request revision mismatch")
        input_hash=digest({"project":project.sha256,"request":request.model_dump(mode="json")})
        base={"run_id":str(uuid4()),"input_hash":input_hash,"revision":model.revision}
        start=perf_counter()
        def result(status,quality="not_applicable",**kw):
            return OperationResult(**base,status=status,quality=quality,timings={"wall_seconds":perf_counter()-start},**kw)
        spec=REGISTRY.get(request.op)
        if spec is None or request.op_version!=1: return result("unsupported",diagnostics=("unknown operation/version",))
        if len(request.input_ids)!=len(spec.inputs): return result("invalid_input",diagnostics=("input arity mismatch",))
        objects={o.id:o for o in model.objects}
        try:
            missing=set(request.input_ids)-objects.keys()
            if missing:
                from .constructions import evaluate
                from .contracts import GeometryObject
                states=evaluate(project)["nodes"]
                for i in missing:
                    if i not in states: raise KeyError(i)
                    n=states[i]
                    if n["status"]!="ok": raise DomainError("construction "+i+" unavailable: "+n["status"],"degenerate")
                    objects[i]=GeometryObject(id=i,kind=n["kind"],data=n["data"],source={"kind":"derived","reference":n["fingerprint"],"license":"input provenance"})
            rows=[objects[i] for i in request.input_ids]
            if any(o.kind not in kinds for o,kinds in zip(rows,spec.inputs)): raise DomainError("input kind mismatch")
            if set(request.parameters)-set(spec.parameters): raise DomainError("unknown parameters")
            count=sum(len(o.data.get("coordinates",[]))+len(o.data.get("vertices",[]))+len(o.data.get("faces",[]))+len(o.data.get("exterior",[]))+sum(map(len,o.data.get("holes",[]))) for o in rows)
            if count>request.budget: raise DomainError("input budget","budget_exceeded")
            if count*128>request.memory_budget_bytes: raise DomainError("estimated input exceeds memory budget","budget_exceeded")
            out=spec.function(*(o.data for o in rows),**request.parameters)
            if perf_counter()-start>request.wall_budget_seconds: raise DomainError("wall budget exceeded","budget_exceeded")
            validation={"coverage":"not_run","checks":[]}
            if isinstance(out,dict):
                out["project_hash"]=project.sha256
                out["input_ids"]=list(request.input_ids)
                out["source_hashes"]=[digest(o.model_dump(mode="json")) for o in rows]
                out["coordinate_space"]=model.space.model_dump(mode="json")
            if request.op=="orient2d":
                validation={"coverage":"exhaustive","checks":["exact rational determinant of original binary64 coordinates"]}
                scale=max(math.dist(a.data["coordinates"],b.data["coordinates"]) for a in rows for b in rows)
                out["near_degenerate"]=abs(out["approximate_determinant"])<=request.numeric_policy.tolerance(scale,2)
            elif request.op=="polygon.measure":
                ring=rows[0].data["exterior"]
                scale=math.hypot(*(max(p[j] for p in ring)-min(p[j] for p in ring) for j in (0,1)))
                tol=request.numeric_policy.tolerance(scale,2)
                if out["area_residual"]>tol: raise DomainError("shoelace area disagrees","numerical_failure")
                validation={"coverage":"exhaustive","checks":["GEOS validity","independent shoelace area"],"area_tolerance":tol,"area_residual":out["area_residual"]}
            elif request.op in ("triangle.centers","circle.through_three"):
                validation={"coverage":"exhaustive","checks":["circumradius residual"],"residual":out["radius_residual"]}
            elif request.op=="point_set.delaunay":
                validation={"coverage":"exhaustive" if out["coverage"]=="exhaustive" else "sampled","method":out["coverage"],"checks":["positive orientation","site inclusion","area","incidence","empty circumdisk"],"area_residual":out["area_residual"]}
            elif request.op=="point_set.voronoi":
                validation={"coverage":"exhaustive","checks":["area","site coverage","overlap","original-coordinate vertex inequalities"],"area_residual":out["area_residual"],"max_vertex_violation":out["max_vertex_violation"]}
            elif request.op=="mesh.inspect":
                validation={"coverage":"exhaustive","checks":["index topology","edge incidence","vertex links"],"solid_verification":"not_run"}
            elif request.op in ("point_set.nearest","point_set.radius"):
                validation={"coverage":"exhaustive","scope":"KD-tree candidate set","checks":["exact squared-distance candidate ordering and inclusion"]}
            elif request.op=="point_set.hull":
                validation={"coverage":"exhaustive","checks":["exact convexity","original point containment","source vertices"]}
            elif request.op=="mesh.section":
                validation={"coverage":"exhaustive","checks":["indexed intersection graph","plane residual"],"max_plane_residual":out["max_plane_residual"],"area_status":out["area_status"]}
            elif request.op.startswith("polygon.") and "backend_valid" in out:
                validation={"coverage":"sampled" if out.get("membership_samples",0) else "not_run","checks":["output validity","source preservation"],"membership_samples":out.get("membership_samples",0)}
            return result("ok",spec.quality,output=out,validation=validation,
                          backend={"name":spec.backend,**versions()})
        except KeyError as e: return result("invalid_input",diagnostics=("unknown input: "+str(e),))
        except DomainError as e: return result(e.status,diagnostics=(str(e),))
        except (ValidationError,ValueError,TypeError) as e: return result("invalid_input",diagnostics=(str(e),))
        except (GEOSException,ArithmeticError) as e: return result("numerical_failure",diagnostics=(str(e),))

    def render(self,project,**kwargs):
        from .render import render
        return render(project,**kwargs)

def export_run(result,path,replace=False):
    from .project import atomic_write
    from .contracts import canonical
    atomic_write(path,canonical(result.model_dump(mode="json"))+b"\n",replace)
