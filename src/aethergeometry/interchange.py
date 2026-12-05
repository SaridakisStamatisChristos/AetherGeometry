"""Bounded local geometry import; no implicit mesh welding."""
from pathlib import Path
import hashlib
import csv
import io
import struct
import numpy as np
from .project import Project, MAX_BYTES, strict_json
from .contracts import DomainError, GeometryObject, canonical
from .mesh import arrays

SCALES={"unitless":None,"m":1.,"cm":.01,"mm":.001,"um":.000001}
def read_bytes(path):
    with Path(path).open("rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise DomainError("file too large","budget_exceeded")
    return raw

def mesh_data(raw,format):
    vertices=[];faces=[]
    if format=="obj":
        for lineno,line in enumerate(raw.decode("utf-8").splitlines(),1):
            parts=line.split("#",1)[0].split()
            if not parts: continue
            if parts[0]=="v" and len(parts)==4: vertices.append([float(x) for x in parts[1:]])
            elif parts[0]=="f" and len(parts)==4 and all("/" not in p for p in parts[1:]):
                face=[int(p) for p in parts[1:]]
                if any(i<=0 for i in face): raise ValueError("only positive OBJ indices supported")
                faces.append([i-1 for i in face])
            else: raise ValueError("unsupported OBJ record at line "+str(lineno))
            if max(len(vertices),len(faces))>100000: raise DomainError("mesh budget","budget_exceeded")
    elif format=="stl":
        binary=len(raw)>=84 and len(raw)==84+50*struct.unpack_from("<I",raw,80)[0]
        if binary:
            count=struct.unpack_from("<I",raw,80)[0]
            if count>33333: raise DomainError("STL vertex budget","budget_exceeded")
            for i in range(count):
                vals=struct.unpack_from("<12fH",raw,84+50*i)
                vertices.extend([list(vals[j:j+3]) for j in (3,6,9)])
                faces.append([3*i,3*i+1,3*i+2])
        else:
            # Require facet/loop structure rather than extract arbitrary vertex lines.
            lines=[s.strip().split() for s in raw.decode("ascii").splitlines() if s.strip()]
            if not lines or lines[0][0]!="solid" or lines[-1][0]!="endsolid": raise ValueError("invalid STL")
            i=1
            while i<len(lines)-1:
                if i+6>=len(lines)-1 or lines[i][:2]!=["facet","normal"] or len(lines[i])!=5 or lines[i+1]!=["outer","loop"] or lines[i+5]!=["endloop"] or lines[i+6]!=["endfacet"]: raise ValueError("malformed STL facet")
                if any(len(x)!=4 or x[0]!="vertex" for x in lines[i+2:i+5]): raise ValueError("invalid STL vertices")
                face=[]
                for x in lines[i+2:i+5]: face.append(len(vertices)); vertices.append([float(y) for y in x[1:]])
                faces.append(face);i+=7
                if len(vertices)>100000: raise DomainError("STL vertex budget","budget_exceeded")
    else: raise ValueError("unsupported mesh format")
    data={"vertices":vertices,"faces":faces,"vertex_ids":["v"+str(i) for i in range(len(vertices))],"face_ids":["f"+str(i) for i in range(len(faces))]}
    arrays(data)
    return data

def exact_weld(data):
    m,v,f=arrays(data)
    index={};vertices=[];ids=[];aliases={};mapping={}
    for i,xy in enumerate(m.vertices):
        if xy not in index: index[xy]=len(vertices);vertices.append(xy);ids.append(m.vertex_ids[i]);aliases[m.vertex_ids[i]]=[]
        j=index[xy];mapping[i]=j;aliases[ids[j]].append(m.vertex_ids[i])
    result={"vertices":vertices,"faces":[[mapping[i] for i in face] for face in m.faces],"vertex_ids":ids,"face_ids":list(m.face_ids)}
    arrays(result)
    return {"mesh":result,"vertex_aliases":aliases,"before_vertices":len(v),"after_vertices":len(vertices)}

def import_data(raw,format,unit,source_name="local import"):
    if unit not in SCALES: raise ValueError("explicit supported unit required")
    if len(raw)>MAX_BYTES: raise DomainError("file too large","budget_exceeded")
    source={"kind":"imported","reference":source_name,"license":"user supplied; redistribution rights unknown","sha256":hashlib.sha256(raw).hexdigest()}
    dim=2
    if format in ("obj","stl"):
        dim=3;kind="triangle_mesh";data=mesh_data(raw,format)
    elif format=="csv":
        rows=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
        if rows.fieldnames not in (["id","x","y"],["x","y"]): raise ValueError("CSV headers must be id,x,y or x,y")
        ids=[];xy=[]
        for i,r in enumerate(rows,2):
            try:
                if None in r or any(v is None for v in r.values()): raise ValueError("wrong column count")
                ids.append(r.get("id","s"+str(i-2)));xy.append([float(r["x"]),float(r["y"])])
            except (TypeError,ValueError) as e: raise ValueError("invalid CSV row "+str(i)) from e
            if len(xy)>100000: raise DomainError("CSV point budget","budget_exceeded")
        kind="point_set";data={"site_ids":ids,"coordinates":xy}
    elif format=="wkt":
        from shapely import from_wkt
        g=from_wkt(raw.decode("utf-8"))
        if g.geom_type!="Polygon" or g.has_z or g.is_empty: raise ValueError("only nonempty planar polygon WKT supported")
        kind="polygon";data={"exterior":list(g.exterior.coords)[:-1],"holes":[list(h.coords)[:-1] for h in g.interiors]}
    elif format=="json":
        p=Project(strict_json(raw))
        if p.model.space.unit!=unit: raise ValueError("native JSON unit differs from explicit import unit")
        return p
    else: raise ValueError("unsupported input format")
    attrs={"import_format":format}
    if format=="stl":attrs.update({"loss_report":["facet normals and binary attribute fields are not imported as authoritative geometry"],"topology":"raw facet vertices; no welding"})
    if format=="obj":attrs.update({"topology":"strict positive indexed triangles; no materials or texture loads"})
    o=GeometryObject(id="imported",kind=kind,data=data,source=source,attributes=attrs)
    return Project({"project_id":"imported","name":source_name,"space":{"dimension":dim,"unit":unit,"scale_to_si":SCALES[unit]},"objects":[o.model_dump(mode="json")]})

def export_npz(project,path,replace=False):
    from .project import atomic_write
    buf=io.BytesIO(); arrays_out={}
    for i,o in enumerate(project.model.objects):
        if o.kind=="triangle_mesh":
            m,v,f=arrays(o.data);arrays_out["vertices_"+str(i)]=v;arrays_out["faces_"+str(i)]=f
        elif o.kind in ("point","point_set","polyline"):
            arrays_out["coordinates_"+str(i)]=np.asarray(o.data["coordinates"],dtype=np.float64)
    arrays_out["manifest_utf8"]=np.frombuffer(canonical(project.to_dict()),dtype=np.uint8)
    np.savez_compressed(buf,**arrays_out);atomic_write(path,buf.getvalue(),replace)

def preserve_source(raw,root):
    from .project import atomic_write
    sha=hashlib.sha256(raw).hexdigest();path=Path(root)/"sources"/sha
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError("source integrity failure")
    else:atomic_write(path,raw)
    return sha

def export_geometry(project,path,format,object_id=None,replace=False):
    """Loss-aware geometry exchange. Native project retains all semantic IDs."""
    from .project import atomic_write
    objects=project.model.objects
    if object_id is None:
        if len(objects)!=1:raise ValueError("select --object for multi-object export")
        o=objects[0]
    else:
        o=next((x for x in objects if x.id==object_id),None)
        if o is None:raise ValueError("unknown object ID")
    d=o.data;loss=[]
    if format=="csv":
        if o.kind!="point_set":raise ValueError("CSV requires a point set")
        buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n");w.writerow(["id","x","y"])
        w.writerows([[i,*p] for i,p in zip(d["site_ids"],d["coordinates"])])
        raw=buf.getvalue().encode("utf-8")
    elif format=="obj":
        if o.kind!="triangle_mesh":raise ValueError("OBJ requires a triangle mesh")
        arrays(d)
        raw=("\n".join(["v "+" ".join(map(str,p)) for p in d["vertices"]]+["f "+" ".join(str(i+1) for i in f) for f in d["faces"]])+"\n").encode()
        loss.append("OBJ does not carry semantic IDs or units; mapping retained in sidecar")
    elif format=="stl":
        if o.kind!="triangle_mesh":raise ValueError("STL requires a triangle mesh")
        m,v,f=arrays(d)
        # ASCII uses sufficient binary64 digits, avoiding binary STL float32 rounding.
        lines=["solid aethergeometry"]
        for face in f:
            a,b,c=v[face];n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
            lines.extend(["  facet normal "+" ".join(map(str,n)),"    outer loop",
                          *["      vertex "+" ".join(map(str,p)) for p in (a,b,c)],"    endloop","  endfacet"])
        lines.append("endsolid aethergeometry")
        raw=("\n".join(lines)+"\n").encode()
        loss.append("STL stores independent facets, not indexed shared topology; no units or stable IDs")
    elif format=="wkt":
        from .planar import polygon
        if o.kind!="polygon":raise ValueError("WKT export currently requires a polygon")
        raw=polygon(d).wkt.encode("utf-8")
        loss.append("WKT omits units and semantic IDs; preserved in sidecar")
    else:raise ValueError("unsupported geometry export")
    if len(raw)>MAX_BYTES:raise DomainError("export byte budget","budget_exceeded")
    manifest={"schema_version":"1.0","kind":"geometry_exchange","format":format,"object_id":o.id,
              "space":project.model.space.model_dump(mode="json"),"source":o.source.model_dump(mode="json"),
              "project_hash":project.sha256,"revision":project.revision,"sha256":hashlib.sha256(raw).hexdigest(),
              "loss_report":loss,"stable_ids":{k:d[k] for k in ("site_ids","vertex_ids","face_ids") if k in d}}
    path=Path(path);side=path.with_suffix(path.suffix+".manifest.json")
    if not replace and (path.exists() or side.exists()):raise FileExistsError(path)
    atomic_write(path,raw,replace);atomic_write(side,canonical(manifest),replace)
    return manifest

def neutral_packet(project,results=()):
    from .contracts import digest
    payload={"schema_version":"1.0","kind":"cartesian_geometry_packet","project":project.to_dict(),
             "runs":[r.model_dump(mode="json") if hasattr(r,"model_dump") else r for r in results]}
    return {"payload":payload,"semantic_sha256":digest(payload)}

def read_neutral(packet):
    from .contracts import digest,OperationResult
    if set(packet)!={"payload","semantic_sha256"} or digest(packet["payload"])!=packet["semantic_sha256"]:raise ValueError("neutral packet integrity")
    data=packet["payload"]
    if set(data)!={"schema_version","kind","project","runs"} or data["schema_version"]!="1.0" or data["kind"]!="cartesian_geometry_packet":raise ValueError("unsupported packet")
    p=Project(data["project"]);runs=[OperationResult.model_validate(r) for r in data["runs"]]
    return p,runs

def export_result_npz(result,path,replace=False):
    from .project import atomic_write
    buf=io.BytesIO();data={"manifest_utf8":np.frombuffer(canonical(result.model_dump(mode="json")),dtype=np.uint8)}
    out=result.output
    for key in ("coordinates","vertices","faces","weights","circumcenter","incenter"):
        if key in out:
            try:arr=np.asarray(out[key])
            except ValueError:continue
            if arr.dtype.kind in "iuf" and np.isfinite(arr).all():data[key]=arr
            elif arr.dtype.kind=="U":data[key]=arr
    if "cells" in out:
        xy=[];offsets=[0];ids=[]
        for c in out["cells"]:
            xy.extend(c["vertices"]);offsets.append(len(xy));ids.append(c["site_id"])
        data.update(cell_vertices=np.asarray(xy,dtype=float),cell_offsets=np.asarray(offsets,dtype=np.int64),cell_site_ids=np.asarray(ids,dtype=str))
    np.savez_compressed(buf,**data);atomic_write(path,buf.getvalue(),replace)
