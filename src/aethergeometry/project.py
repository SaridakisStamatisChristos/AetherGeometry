"""Portable immutable project snapshots and atomic workspace transactions."""
from __future__ import annotations
import json
import os
from pathlib import Path
import tempfile
import threading
import zipfile
import hashlib
from contextlib import contextmanager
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

@contextmanager
def file_lock(path):
    """Serialize writers across processes on Windows and POSIX."""
    with Path(path).open("a+b") as f:
        f.seek(0,os.SEEK_END)
        if f.tell()==0: f.write(b"\0");f.flush()
        f.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX)
        try: yield
        finally:
            f.seek(0)
            if os.name=="nt": msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else: fcntl.flock(f.fileno(),fcntl.LOCK_UN)

class Workspace:
    """Immutable revisions plus a single atomic authoritative state manifest.

    project.geom.json is a user-readable mirror. A corrupt/mismatched mirror is
    preserved before reconstruction from a verified snapshot; no stale state is
    silently accepted. The manifest is committed last among authoritative data.
    """
    HISTORY_CAP=256
    def __init__(self,root,project):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.path=self.root/"project.geom.json"
        self.state_path=self.root/".workspace-state.json"
        self.revisions=self.root/".revisions";self.revisions.mkdir(exist_ok=True)
        self.lock_path=self.root/".workspace.lock"
        self.lock=threading.RLock();self.recovery_notice=None
        with self.lock,file_lock(self.lock_path):
            if self.state_path.exists():
                self._load_state()
                self._repair_mirror()
            else:
                self.current=Project.load(self.path) if self.path.exists() else project
                self.undo_stack=[];self.redo_stack=[]
                self._store(self.current);self._write_state(self.current,[],[])
                if not self.path.exists(): self.current.save(self.path)
    def _store(self,p):
        path=self.revisions/(p.sha256+".json")
        if path.exists():
            if Project.load(path).sha256!=p.sha256: raise ValueError("revision integrity failure")
        else: p.save(path)
    def _read_revision(self,sha):
        if not isinstance(sha,str) or len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
            raise ValueError("invalid revision hash")
        p=Project.load(self.revisions/(sha+".json"))
        if p.sha256!=sha: raise ValueError("revision integrity failure")
        return p
    def _write_state(self,p,undo,redo):
        state={"schema_version":"1.0","current":p.sha256,"undo":[x.sha256 for x in undo],"redo":[x.sha256 for x in redo]}
        atomic_write(self.state_path,canonical(state),replace=self.state_path.exists())
    def _load_state(self):
        state=strict_json(self.state_path.read_bytes())
        if set(state)!={"schema_version","current","undo","redo"} or state["schema_version"]!="1.0":
            raise ValueError("invalid workspace state")
        if len(state["undo"])+len(state["redo"])>self.HISTORY_CAP: raise ValueError("history cap")
        hashes=[state["current"],*state["undo"],*state["redo"]]
        if any(not isinstance(h,str) or len(h)!=64 or any(c not in "0123456789abcdef" for c in h) for h in hashes):raise ValueError("invalid revision hash")
        if sum((self.revisions/(h+".json")).stat().st_size for h in hashes)>512*1024*1024:raise DomainError("workspace history exceeds memory budget","budget_exceeded")
        self.current=self._read_revision(state["current"])
        self.undo_stack=[self._read_revision(x) for x in state["undo"]]
        self.redo_stack=[self._read_revision(x) for x in state["redo"]]
    def _repair_mirror(self):
        if self.path.exists():
            try:
                if Project.load(self.path).sha256==self.current.sha256: return
            except (ValueError,OSError): pass
            with self.path.open("rb") as f: raw=f.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES: raise ValueError("mismatched project mirror exceeds recovery budget")
            backup=self.root/("recovered-"+hashlib.sha256(raw).hexdigest()+".json")
            if not backup.exists(): atomic_write(backup,raw)
            self.recovery_notice="Project mirror differed from verified workspace state; original preserved as "+backup.name
        else: self.recovery_notice="Missing project mirror reconstructed from verified workspace state"
        self.current.save(self.path,replace=self.path.exists())
    def _check_current(self,revision):
        state=strict_json(self.state_path.read_bytes())
        if state["current"]!=self.current.sha256:
            self._load_state()
            raise Conflict("workspace changed in another process; reload current revision")
        if type(revision) is not int or revision!=self.current.revision: raise Conflict("stale revision")
    def _commit(self,after,undo,redo):
        if len(undo)+len(redo)>self.HISTORY_CAP or sum(len(x._raw) for x in [after,*undo,*redo])>512*1024*1024:
            raise DomainError("undo history budget; export project to a fresh workspace","budget_exceeded")
        self._store(after)
        self._write_state(after,undo,redo)
        self.current=after;self.undo_stack=undo;self.redo_stack=redo
        # The authoritative state has committed. A mirror I/O error is explicit
        # and recoverable; never report the committed transaction as rolled back.
        try: after.save(self.path,replace=self.path.exists())
        except OSError as e: self.recovery_notice="Committed to immutable state; project mirror requires recovery: "+str(e)
        return after
    def snapshot(self):
        with self.lock: return self.current
    def edit(self,revision,edit):
        with self.lock,file_lock(self.lock_path):
            self._check_current(revision)
            before=self.current;after=before.apply_edit(revision,edit)
            return self._commit(after,[*self.undo_stack,before],[])
    def replace_project(self,revision,project):
        with self.lock,file_lock(self.lock_path):
            self._check_current(revision)
            before=self.current;data=project.to_dict()
            data["project_id"]=before.project_id;data["revision"]=before.revision+1
            for exp in data["experiments"]:exp["request"]["revision"]=data["revision"]
            return self._commit(Project(data),[*self.undo_stack,before],[])
    def history(self,revision,redo=False):
        with self.lock,file_lock(self.lock_path):
            self._check_current(revision)
            source,dest=(self.redo_stack,self.undo_stack) if redo else (self.undo_stack,self.redo_stack)
            if not source: raise ValueError("no history")
            before=self.current;data=source[-1].to_dict();data["revision"]=before.revision+1
            after=Project(data)
            return self._commit(after,[*dest,before] if redo else source[:-1],source[:-1] if redo else [*dest,before])
    def recover(self):
        with self.lock,file_lock(self.lock_path):
            self._load_state();self._repair_mirror()
            return self.current

def _source_hashes(project):
    def visit(objects):
        for o in objects:
            if o["source"]["kind"]=="imported" and o["source"].get("sha256"):
                yield o["source"]["sha256"]
            if o["kind"]=="collection":yield from visit(o["data"]["members"])
    return set(visit(project.to_dict()["objects"]))

def export_bundle(project,path,replace=False,source_root=None):
    """Include original imported bytes by content hash, never arbitrary paths."""
    import io
    buf=io.BytesIO();files={"project.geom.json":project._raw}
    for sha in sorted(_source_hashes(project)):
        if source_root is None:raise ValueError("imported source bytes required for portable bundle")
        p=Path(source_root)/"sources"/sha
        if not p.is_file() or p.is_symlink():raise ValueError("missing source asset "+sha)
        with p.open("rb") as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("source asset integrity failure")
        files["sources/"+sha]=raw
        if sum(map(len,files.values()))>MAX_BYTES:raise DomainError("bundle expanded byte budget","budget_exceeded")
    manifest={"schema_version":"1.0","files":{name:{"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()} for name,raw in files.items()}}
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,raw in [("manifest.json",canonical(manifest)),*sorted(files.items())]:
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw)
    if len(buf.getvalue())>MAX_BYTES:raise DomainError("bundle compressed byte budget","budget_exceeded")
    atomic_write(path,buf.getvalue(),replace)

def import_bundle(path,source_root=None):
    if Path(path).stat().st_size>MAX_BYTES:raise DomainError("bundle too large","budget_exceeded")
    with zipfile.ZipFile(path) as z:
        entries=z.infolist();names={e.filename for e in entries}
        if len(entries)!=len(names) or len(entries)>2048 or not {"manifest.json","project.geom.json"}<=names:raise ValueError("unsupported bundle entries")
        if sum(e.file_size for e in entries)>MAX_BYTES:raise DomainError("bundle expanded byte budget","budget_exceeded")
        for e in entries:
            n=e.filename
            if n not in ("manifest.json","project.geom.json"):
                sha=n.removeprefix("sources/")
                if not n.startswith("sources/") or len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):raise ValueError("unsafe archive entry")
            if e.flag_bits&1 or (e.external_attr>>16)&0o170000 not in (0,0o100000):raise ValueError("unsafe archive entry")
        manifest=strict_json(z.read("manifest.json"))
        files={n:z.read(n) for n in names-{"manifest.json"}}
        expected={"schema_version":"1.0","files":{n:{"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()} for n,raw in files.items()}}
        if manifest!=expected:raise ValueError("bundle integrity failure")
        project=Project(strict_json(files.pop("project.geom.json")))
        if set(files)!={"sources/"+sha for sha in _source_hashes(project)}:raise ValueError("bundle source inventory mismatch")
        if files and source_root is None:raise ValueError("explicit source destination required")
        for name,raw in files.items():
            sha=name.split("/")[1]
            if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("source hash mismatch")
        if files:
            from .interchange import preserve_source
            for raw in files.values():preserve_source(raw,source_root)
        return project

def schema(kind="project"):
    models={"project":ProjectV1,"request":OperationRequest,"result":OperationResult,"scene":Scene,"experiment":Experiment}
    if kind not in models: raise ValueError("unknown schema kind")
    result=models[kind].model_json_schema()
    result["$schema"]="https://json-schema.org/draft/2020-12/schema"
    result["$id"]="https://aethergeometry.local/schemas/"+kind+"-v1.json"
    if kind=="project":
        defs=result.setdefault("$defs",{})
        for field,cls in (("scenes",Scene),("experiments",Experiment)):
            sub=cls.model_json_schema(ref_template="#/$defs/{model}")
            for key,value in sub.pop("$defs",{}).items():defs.setdefault(key,value)
            defs[cls.__name__]=sub
            result["properties"][field]["items"]={"$ref":"#/$defs/"+cls.__name__}
        for name,cls in DATA_TYPES.items():
            sub=cls.model_json_schema(ref_template="#/$defs/{model}")
            for key,value in sub.pop("$defs",{}).items(): defs.setdefault(key,value)
            defs[cls.__name__]=sub
        defs["GeometryObject"]["allOf"]=[
            {"if":{"properties":{"kind":{"const":name}},"required":["kind"]},
             "then":{"properties":{"data":{"$ref":"#/$defs/"+cls.__name__}}}}
            for name,cls in DATA_TYPES.items()]
    return result
