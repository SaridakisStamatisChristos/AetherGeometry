"""Portable immutable project snapshots and atomic workspace transactions."""
from __future__ import annotations
import json
import os
from pathlib import Path
import tempfile
import threading
import zipfile
import hashlib
from pydantic import Field, model_validator
from typing import Any, Literal
from .contracts import Model, ID, CoordinateSpace, GeometryObject, ConstructionNode, finite_json, canonical, digest, DomainError, DATA_TYPES, object_dimension, CONSTRUCTION_SIGNATURES, Scene, Experiment, OperationRequest, OperationResult

MAX_BYTES=64*1024*1024

def strict_json(raw):
    if len(raw)>MAX_BYTES: raise DomainError("input byte budget exceeded","budget_exceeded")
    def pairs(xs):
        result={}
        for k,v in xs:
            if k in result: raise ValueError("duplicate JSON key: "+k)
            result[k]=v
        return result
    obj=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON: "+x)))
    finite_json(obj)
    return obj

def atomic_write(path, data, replace=False):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix="."+path.name+".",suffix=".tmp",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as handle:
            handle.write(data); handle.flush(); os.fsync(handle.fileno())
        if replace:
            os.replace(tmp,path)
        else:
            # Atomic exclusive creation; a concurrent existing target is never overwritten.
            os.link(tmp,path)
            os.unlink(tmp)
        if os.name!="nt":
            d=os.open(path.parent,os.O_RDONLY)
            try: os.fsync(d)
            finally: os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

class ProjectV1(Model):
    schema_version: Literal["1.0"]="1.0"
    project_id: ID
    revision: int=Field(ge=0,strict=True,default=0)
    name: str
    space: CoordinateSpace
    objects: tuple[GeometryObject,...]=()
    constructions: tuple[ConstructionNode,...]=()
    experiments: tuple[dict[str,Any],...]=()
    scenes: tuple[dict[str,Any],...]=()
    metadata: dict[str,Any]=Field(default_factory=dict)
    @model_validator(mode="after")
    def check(self):
        objects={o.id:o for o in self.objects}
        nodes={o.id:o for o in self.constructions}
        if len(objects)!=len(self.objects) or len(nodes)!=len(self.constructions) or objects.keys()&nodes.keys():
            raise ValueError("duplicate object/construction ID")
        for o in objects.values():
            if object_dimension(o)!=self.space.dimension: raise ValueError("geometry dimension mismatch")
        if len(nodes)>2048: raise ValueError("construction budget")
        resolved={i:o.kind for i,o in objects.items()}
        unresolved=dict(nodes)
        if unresolved and self.space.dimension!=2: raise ValueError("constructions require 2D Cartesian space")
        while unresolved:
            ready=[k for k,n in unresolved.items() if set(n.inputs)<=resolved.keys()]
            if not ready: raise ValueError("missing reference or cyclic construction graph")
            for k in ready:
                node=unresolved.pop(k)
                signature,out_kind=CONSTRUCTION_SIGNATURES[node.op]
                if tuple(resolved[i] for i in node.inputs)!=signature: raise ValueError("construction signature mismatch: "+k)
                resolved[k]=out_kind
        for collection,key in ((self.experiments,"id"),(self.scenes,"scene_id")):
            ids=[v.get(key) for v in collection]
            if any(not isinstance(i,str) or not i or len(i)>128 for i in ids) or len(set(ids))!=len(ids):
                raise ValueError("invalid or duplicate "+key)
        experiments=[Experiment.model_validate(x) for x in self.experiments]
        scenes=[Scene.model_validate(x) for x in self.scenes]
        for e in experiments:
            if not set(e.request.input_ids)<=resolved.keys(): raise ValueError("experiment references unknown object")
            if e.request.revision>self.revision: raise ValueError("experiment references future revision")
        exp_ids={e.id for e in experiments}
        for s in scenes:
            if not set(s.object_ids+s.layer_order)<=resolved.keys(): raise ValueError("scene references unknown object")
            if s.experiment_id is not None and s.experiment_id not in exp_ids: raise ValueError("scene references unknown experiment")
            if any(a.object_id is not None and a.object_id not in resolved for a in s.annotations): raise ValueError("unknown annotation anchor")
            if any(len(a.anchor)!=self.space.dimension for a in s.annotations): raise ValueError("annotation dimension mismatch")
        object.__setattr__(self,"experiments",tuple(e.model_dump(mode="json",exclude_none=True) for e in experiments))
        object.__setattr__(self,"scenes",tuple(s.model_dump(mode="json",exclude_none=True) for s in scenes))
        finite_json(self.model_dump(mode="json"))
        return self

class Project:
    """Canonical bytes are the sole stored state. Returned model/data are detached."""
    __slots__=("_raw",)
    def __init__(self,data):
        model=ProjectV1.model_validate(data)
        self._raw=canonical(model.model_dump(mode="json"))
        if len(self._raw)>MAX_BYTES: raise DomainError("project exceeds byte budget","budget_exceeded")
    @property
    def model(self): return ProjectV1.model_validate_json(self._raw)
    @property
    def revision(self): return self.model.revision
    @property
    def project_id(self): return self.model.project_id
    @property
    def sha256(self): return hashlib.sha256(self._raw).hexdigest()
    def to_dict(self): return strict_json(self._raw)
    @classmethod
    def load(cls,path):
        with Path(path).open("rb") as f: return cls(strict_json(f.read(MAX_BYTES+1)))
    def save(self,path,replace=False):
        atomic_write(path,self._raw+b"\n",replace)
    def apply_edit(self,expected_revision,edit):
        data=self.to_dict()
        if type(expected_revision) is not int or expected_revision!=data["revision"]:
            raise Conflict("stale project revision")
        allowed={"objects","constructions","experiments","scenes","name","metadata"}
        if not isinstance(edit,dict) or not set(edit)<=allowed: raise ValueError("unsupported edit")
        # No implicit coordinate-space conversion or identity replacement.
        if "objects" in edit:
            old={o["id"]:o for o in data["objects"]}
            for o in edit["objects"]:
                if o["id"] in old and o["kind"]!=old[o["id"]]["kind"]:
                    raise ValueError("existing object kind is immutable")
        data.update(edit); data["revision"]+=1
        return Project(data)

class Conflict(RuntimeError): pass

class Workspace:
    """Single process owns commits. Thread-serialized optimistic revision checks."""
    def __init__(self,root,project):
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
        self.path=self.root/"project.geom.json"
        self.lock=threading.RLock()
        self.current=Project.load(self.path) if self.path.exists() else project
        if not self.path.exists(): self.current.save(self.path)
        self.undo_stack=[]; self.redo_stack=[]
    def snapshot(self):
        with self.lock: return self.current
    def edit(self,revision,edit):
        with self.lock:
            before=self.current; after=before.apply_edit(revision,edit)
            after.save(self.path,replace=True); self.current=after
            self.undo_stack.append(before); self.redo_stack.clear()
            return after
    def history(self,revision,redo=False):
        with self.lock:
            if revision!=self.current.revision: raise Conflict("stale revision")
            source,dest=(self.redo_stack,self.undo_stack) if redo else (self.undo_stack,self.redo_stack)
            if not source: raise ValueError("no history")
            before=self.current; data=source[-1].to_dict(); data["revision"]=before.revision+1
            after=Project(data); after.save(self.path,replace=True)
            source.pop(); dest.append(before); self.current=after
            return after

def export_bundle(project,path,replace=False):
    import io
    buf=io.BytesIO()
    raw=project._raw
    manifest={"schema_version":"1.0","files":{"project.geom.json":{"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}}
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json",canonical(manifest)); z.writestr("project.geom.json",raw)
    atomic_write(path,buf.getvalue(),replace)

def import_bundle(path):
    if Path(path).stat().st_size>MAX_BYTES: raise DomainError("bundle too large","budget_exceeded")
    with zipfile.ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)!=2 or {e.filename for e in entries}!={"manifest.json","project.geom.json"}: raise ValueError("unsupported bundle entries")
        for e in entries:
            if e.file_size>MAX_BYTES or (e.external_attr>>16)&0o170000==0o120000: raise ValueError("unsafe archive entry")
        manifest=strict_json(z.read("manifest.json")); raw=z.read("project.geom.json")
        if manifest!={"schema_version":"1.0","files":{"project.geom.json":{"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}}: raise ValueError("bundle integrity failure")
        return Project(strict_json(raw))

def schema(kind="project"):
    models={"project":ProjectV1,"request":OperationRequest,"result":OperationResult,"scene":Scene,"experiment":Experiment}
    if kind not in models: raise ValueError("unknown schema kind")
    result=models[kind].model_json_schema()
    result["$schema"]="https://json-schema.org/draft/2020-12/schema"
    result["$id"]="https://aethergeometry.local/schemas/"+kind+"-v1.json"
    if kind=="project":
        defs=result.setdefault("$defs",{})
        for name,cls in DATA_TYPES.items():
            sub=cls.model_json_schema(ref_template="#/$defs/{model}")
            for key,value in sub.pop("$defs",{}).items(): defs.setdefault(key,value)
            defs[cls.__name__]=sub
        defs["GeometryObject"]["allOf"]=[
            {"if":{"properties":{"kind":{"const":name}},"required":["kind"]},
             "then":{"properties":{"data":{"$ref":"#/$defs/"+cls.__name__}}}}
            for name,cls in DATA_TYPES.items()]
    return result
