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
        return Project(strict_json(raw))
    else: raise ValueError("unsupported input format")
    o=GeometryObject(id="imported",kind=kind,data=data,source=source)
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
