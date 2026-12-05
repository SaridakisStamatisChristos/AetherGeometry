"""Original synthetic editable gallery. Every template is an actual request."""
import numpy as np
from .project import Project
from .contracts import OperationRequest

SOURCE={"kind":"synthetic","reference":"AetherGeometry analytic example","license":"CC0-1.0"}
def obj(i,kind,data): return {"id":i,"kind":kind,"data":data,"source":SOURCE,"attributes":{}}
def pt(i,x,y): return obj(i,"point",{"coordinates":[x,y]})
def poly(i,xy,holes=()): return obj(i,"polygon",{"exterior":xy,"holes":list(holes)})
def cloud(i,xy): return obj(i,"point_set",{"coordinates":xy,"site_ids":["s"+str(j) for j in range(len(xy))]})
def mesh(i,v,f): return obj(i,"triangle_mesh",{"vertices":v,"faces":f,"vertex_ids":["v"+str(j) for j in range(len(v))],"face_ids":["f"+str(j) for j in range(len(f))]})
def cube(scale=1):
    v=[[scale*x,scale*y,scale*z] for x,y,z in [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]
    f=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]
    return mesh("cube",v,f)
GALLERY={
"orientation":"EX01 · Exact orientation",
"triangle-centers":"EX02 · Triangle centers",
"circle-line":"EX03 · Line and circle",
"polygon-hole":"EX04 · Polygon with hole",
"hole-overlay":"EX05 · Polygon overlay",
"hull":"EX06 · Convex hull trace",
"delaunay":"EX07 · Delaunay",
"voronoi":"EX08 · Clipped Voronoi",
"nearest":"EX09 · Nearest neighbor",
"repair":"EX10 · Explicit repair",
"mesh-inspect":"EX11 · Mesh inspection",
"mesh-section":"EX12 · Plane section"
}
INVARIANTS={
"orientation":["exact determinant sign on represented coordinates"],"triangle-centers":["equal circumradii","incenter equidistant from edges"],
"circle-line":["intersection coordinates satisfy both original equations"],"polygon-hole":["baseline area 12 and centroid (2,2)"],"hole-overlay":["mixed-dimensional geometry retained"],
"hull":["source vertices and exact containment"],"delaunay":["positive faces and empty open circumdisks"],"voronoi":["partition of explicit window"],
"nearest":["stable distance and ID ordering"],"repair":["source retained; explicit topology changes"],"mesh-inspect":["cube area 6 and raw signed volume 1; solid unverified"],
"mesh-section":["baseline midplane area 1; outside empty"]
}
def new_project(template="polygon-hole",project_id="demo",seed=42):
    if template not in GALLERY: raise ValueError("unknown template")
    dim=2; params={}; nodes=[]
    if template in ("orientation","triangle-centers"):
        objects=[pt("a",0,0),pt("b",3,0),pt("c",0,4)]
        op="orient2d" if template=="orientation" else "triangle.centers"; ids=["a","b","c"]
        if template=="triangle-centers":
            nodes=[{"id":"circumcenter","op":"triangle.circumcenter","inputs":ids},{"id":"incenter","op":"triangle.incenter","inputs":ids}]
    elif template=="circle-line":
        objects=[obj("circle","circle",{"center":[0,0],"radius":1}),obj("line","line",{"point":[0,0],"direction":[1,0]})]
        op="circle.line_intersection";ids=["circle","line"]
    elif template in ("polygon-hole","hole-overlay"):
        objects=[poly("p",[[0,0],[4,0],[4,4],[0,4]],[[[1,1],[1,3],[3,3],[3,1]]])]
        op="polygon.measure";ids=["p"]
        if template=="hole-overlay":
            objects.append(poly("q",[[2,0],[5,0],[5,2],[2,2]]));op="polygon.overlay";ids=["p","q"];params={"operation":"intersection"}
    elif template in ("hull","delaunay","voronoi","nearest"):
        rng=np.random.Generator(np.random.PCG64(seed))
        xy=rng.uniform(-.9,.9,(16,2)).tolist()
        if template=="delaunay": xy=[[0,0],[1,0],[1,1],[0,1],[.5,.5]]
        objects=[cloud("sites",xy)];ids=["sites"];op="point_set."+template
        if template=="hull":params={"trace":True}
        if template=="voronoi":params={"window":[-1,-1,1,1]}
        if template=="nearest":params={"q":[0,0],"k":3}
    elif template=="repair":
        objects=[poly("p",[[0,0],[2,2],[0,2],[2,0]])];op="polygon.repair";ids=["p"]
    else:
        dim=3; objects=[cube()];ids=["cube"];op="mesh.inspect" if template=="mesh-inspect" else "mesh.section"
        if template=="mesh-section":params={"origin":[0,0,.5],"normal":[0,0,1]}
    request={"op":op,"input_ids":ids,"parameters":params,"seed":seed,"revision":0}
    return Project({"project_id":project_id,"name":GALLERY[template],"space":{"dimension":dim,"unit":"m","scale_to_si":1},
        "objects":objects,"constructions":nodes,"experiments":[{"id":template,"request":request,"source":"original synthetic","seed":seed,"expected_invariants":INVARIANTS[template]}],
        "scenes":[{"scene_id":"main","object_ids":[o["id"] for o in objects],"experiment_id":template,"theme":"light"}],"metadata":{"template":template}})
def request_for(project,experiment=None):
    rows=project.model.experiments
    match=next((x for x in rows if experiment is None or x["id"]==experiment),None)
    if match is None: raise ValueError("unknown experiment")
    return OperationRequest.model_validate({**match["request"],"revision":project.revision})

def blank_project(dimension=2,unit="m",project_id="demo"):
    from .interchange import SCALES
    if unit not in SCALES:raise ValueError("unsupported coordinate unit")
    return Project({"project_id":project_id,"name":"Untitled geometry laboratory","space":{"dimension":dimension,"unit":unit,"scale_to_si":SCALES[unit]},
        "objects":[],"constructions":[],"experiments":[],"scenes":[{"scene_id":"main","object_ids":[],"theme":"light"}],"metadata":{}})

def frozen_sweep(project,experiment,parameter,values):
    from .contracts import digest
    from .operations import GeometryEngine
    req=request_for(project,experiment)
    if len(values)>256:raise ValueError("sweep cap")
    engine=GeometryEngine();rows=[]
    for i,value in enumerate(values):
        r=OperationRequest.model_validate({**req.model_dump(mode="json"),"parameters":{**req.parameters,parameter:value}})
        outcome=engine.run(project,r)
        rows.append({"item_id":digest({"project":project.sha256,"experiment":experiment,"parameter":parameter,"index":i,"value":value}),
                     "index":i,"value":value,"result":outcome.model_dump(mode="json")})
    return {"schema_version":"1.0","project_hash":project.sha256,"revision":project.revision,"experiment":experiment,"parameter":parameter,"runs":rows}

def request_for_frame(project,scene,frame,frames):
    from .contracts import Scene
    sc=Scene.model_validate(scene)
    req=request_for(project,sc.experiment_id)
    if sc.timeline is None or not sc.timeline.parameter_tracks:return req
    if frames!=sc.timeline.frames:raise ValueError("frame count must match the saved parameter timeline")
    parameters=dict(req.parameters)
    for track in sc.timeline.parameter_tracks:
        keys=track.keyframes
        before=next((k for k in reversed(keys) if k.frame<=frame),keys[0])
        after=next((k for k in keys if k.frame>=frame),keys[-1])
        if track.interpolation=="step" or after.frame==before.frame: value=before.value
        else:value=before.value+(after.value-before.value)*(frame-before.frame)/(after.frame-before.frame)
        parameters[track.parameter]=value
    return OperationRequest.model_validate({**req.model_dump(mode="json"),"parameters":parameters})

def generate_cloud(count,seed,window=(-1.,-1.,1.,1.),object_id="sites"):
    if type(count) is not int or not 1<=count<=100000 or type(seed) is not int or not 0<=seed<=2**64-1:raise ValueError("invalid point count or seed")
    if len(window)!=4 or not (window[0]<window[2] and window[1]<window[3]):raise ValueError("invalid generator window")
    rng=np.random.Generator(np.random.PCG64(seed))
    o=cloud(object_id,rng.uniform(window[:2],window[2:],(count,2)).tolist())
    o["source"]={**SOURCE,"reference":"PCG64 synthetic point cloud"}
    o["attributes"]={"generator":"PCG64 uniform","seed":seed,"window":list(window)}
    return o
