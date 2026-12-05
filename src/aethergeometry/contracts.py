"""Versioned input and output contracts. No server or rendering dependencies."""
from __future__ import annotations
from typing import Annotated, Literal, Any
from copy import deepcopy
from math import isfinite
from numbers import Real
import json
import hashlib
from pydantic import BaseModel, ConfigDict, Field, BeforeValidator, model_validator

MAX_COORD = 1e9
MAX_ITEMS = 100_000

def coordinate(v):
    if isinstance(v,bool) or not isinstance(v,Real) or not -MAX_COORD <= v <= MAX_COORD:
        raise ValueError("coordinate must be finite numeric within domain")
    return float(v)

def finite_json(v, depth=0):
    if depth > 64:
        raise ValueError("JSON nesting exceeds budget")
    if v is None or type(v) in (str, bool, int):
        return
    if type(v) is float and isfinite(v):
        return
    if isinstance(v, (list, tuple)):
        if len(v) > MAX_ITEMS:
            raise ValueError("array exceeds budget")
        for x in v: finite_json(x, depth+1)
        return
    if isinstance(v, dict) and all(type(k) is str for k in v):
        for x in v.values(): finite_json(x, depth+1)
        return
    raise ValueError("nonfinite or unsupported JSON value")

def canonical(v):
    finite_json(v)
    return json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(v):
    return hashlib.sha256(canonical(v)).hexdigest()

Coord = Annotated[float, BeforeValidator(coordinate)]
ID = Annotated[str, Field(min_length=1, max_length=128, strict=True)]
P2 = tuple[Coord, Coord]
P3 = tuple[Coord, Coord, Coord]
Index = Annotated[int, Field(strict=True, ge=0)]
Points2 = Annotated[tuple[P2, ...], Field(max_length=MAX_ITEMS)]
Points3 = Annotated[tuple[P3, ...], Field(max_length=MAX_ITEMS)]

class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

def number(v):
    if isinstance(v,bool) or not isinstance(v,Real) or not isfinite(float(v)):
        raise ValueError("finite real number required")
    return float(v)
Finite = Annotated[float, BeforeValidator(number)]

class CoordinateSpace(Model):
    dimension: Literal[2,3]
    kind: Literal["cartesian"] = "cartesian"
    unit: str = "unitless"
    scale_to_si: Finite | None = None
    origin_note: str = ""
    @model_validator(mode="after")
    def check(self):
        scales = {"m":1.0,"cm":.01,"mm":.001,"um":.000001}
        if self.unit == "unitless":
            if self.scale_to_si is not None: raise ValueError("unitless cannot have SI scale")
        elif not self.unit.strip() or self.scale_to_si is None or self.scale_to_si <= 0:
            raise ValueError("physical unit requires positive SI scale")
        elif self.unit in scales and self.scale_to_si != scales[self.unit]:
            raise ValueError("inconsistent SI scale")
        return self

class NumericPolicy(Model):
    rel_tol: Finite = Field(default=1e-9, ge=0, le=1e-3)
    abs_length: Finite = Field(default=0, ge=0)
    abs_area: Finite = Field(default=0, ge=0)
    plane_tolerance: Finite = Field(default=0, ge=0)
    def tolerance(self, scale, dimension):
        return (self.abs_length if dimension == 1 else self.abs_area) + self.rel_tol * scale**dimension

class Point(Model):
    coordinates: P2 | P3
class Segment(Model):
    a: P2
    b: P2
class Line(Model):
    point: P2
    direction: P2
    @model_validator(mode="after")
    def nonzero(self):
        if self.direction == (0,0): raise ValueError("zero direction")
        return self
class Circle(Model):
    center: P2
    radius: Coord = Field(ge=0)
class PointSet(Model):
    site_ids: tuple[ID,...] = Field(max_length=MAX_ITEMS)
    coordinates: Points2
    @model_validator(mode="after")
    def check(self):
        if len(self.site_ids)!=len(self.coordinates) or len(set(self.site_ids))!=len(self.site_ids):
            raise ValueError("site IDs must be unique and aligned")
        return self
class Polyline(Model):
    coordinates: Points2
class PolygonData(Model):
    exterior: Points2
    holes: tuple[Points2,...] = ()
    @model_validator(mode="after")
    def check(self):
        for ring in (self.exterior,*self.holes):
            if len(set(ring))<3 or ring[0]==ring[-1]:
                raise ValueError("rings use implicit closure and at least three distinct points")
        if sum(map(len,(self.exterior,*self.holes)))>MAX_ITEMS: raise ValueError("polygon exceeds budget")
        return self
class TriangleMesh(Model):
    vertices: Points3
    faces: tuple[tuple[Index,Index,Index],...] = Field(max_length=MAX_ITEMS)
    vertex_ids: tuple[ID,...]
    face_ids: tuple[ID,...]
    @model_validator(mode="after")
    def check(self):
        for ids, rows in ((self.vertex_ids,self.vertices),(self.face_ids,self.faces)):
            if len(ids)!=len(rows) or len(set(ids))!=len(ids): raise ValueError("mesh IDs must be unique and aligned")
        for f in self.faces:
            if len(set(f))!=3 or max(f)>=len(self.vertices): raise ValueError("invalid face indices")
        return self
class Source(Model):
    kind: str
    reference: str
    license: str
    sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
class GeometryObject(Model):
    id: ID
    kind: Literal["point","segment","line","circle","point_set","polyline","polygon","triangle_mesh","collection","section"]
    data: dict[str, Any]
    source: Source
    attributes: dict[str, Any] = Field(default_factory=dict)
    @model_validator(mode="after")
    def check(self):
        finite_json(self.data)
        validated=DATA_TYPES[self.kind].model_validate(self.data)
        finite_json(self.attributes)
        object.__setattr__(self,"data",validated.model_dump(mode="json"))
        return self

class SectionData(Model):
    origin: P3
    normal: P3
    basis: tuple[P3,P3]
    vertices: Points3
    coordinates: Points2
    segments: tuple[tuple[Index,Index],...] = Field(max_length=MAX_ITEMS)
    vertex_ids: tuple[ID,...]
    source_mesh_id: ID
    coplanar_face_ids: tuple[ID,...] = ()
    @model_validator(mode="after")
    def check(self):
        if len(self.vertices)!=len(self.coordinates) or len(self.vertex_ids)!=len(self.vertices) or len(set(self.vertex_ids))!=len(self.vertex_ids):
            raise ValueError("section vertex mapping mismatch")
        if any(a==b or max(a,b)>=len(self.vertices) for a,b in self.segments): raise ValueError("invalid section edge")
        if self.normal==(0.,0.,0.): raise ValueError("zero section normal")
        return self

class CollectionData(Model):
    dimension: Literal[2,3]
    members: tuple[GeometryObject,...] = Field(max_length=2048)
    @model_validator(mode="after")
    def check(self):
        if len({x.id for x in self.members})!=len(self.members): raise ValueError("duplicate collection IDs")
        if any(object_dimension(x)!=self.dimension for x in self.members): raise ValueError("collection dimension mismatch")
        return self

DATA_TYPES={"point":Point,"segment":Segment,"line":Line,"circle":Circle,"point_set":PointSet,"polyline":Polyline,
            "polygon":PolygonData,"triangle_mesh":TriangleMesh,"collection":CollectionData,"section":SectionData}

def object_dimension(o):
    if o.kind=="point": return len(o.data["coordinates"])
    if o.kind=="collection": return o.data["dimension"]
    if o.kind in ("triangle_mesh","section"): return 3
    return 2

CONSTRUCTION_SIGNATURES={
    "point.midpoint":(("point","point"),"point"),
    "line.from_points":(("point","point"),"line"),
    "line.perpendicular_bisector":(("point","point"),"line"),
    "line.angle_bisector":(("point","point","point"),"line"),
    "triangle.circumcenter":(("point","point","point"),"point"),
    "triangle.incenter":(("point","point","point"),"point"),
    "circle.from_center_point":(("point","point"),"circle"),
    "circle.through_three":(("point","point","point"),"circle"),
    "line.intersection":(("line","line"),"point"),
    "circle.line_intersection":(("circle","line"),"point"),
    "circle.intersection":(("circle","circle"),"point"),
}

class ConstructionNode(Model):
    id: ID
    op: str
    op_version: Literal[1] = 1
    inputs: tuple[ID,...]
    parameters: dict[str,Any] = Field(default_factory=dict)
    branch_policy: Literal["first","last"] = "first"
    @model_validator(mode="after")
    def check(self):
        finite_json(self.parameters)
        if self.op not in CONSTRUCTION_SIGNATURES or len(self.inputs)!=len(CONSTRUCTION_SIGNATURES[self.op][0]):
            raise ValueError("unknown construction or incorrect arity")
        if self.parameters: raise ValueError("unknown construction parameters")
        return self

class OperationRequest(Model):
    op: str
    op_version: int = Field(default=1, strict=True, ge=1)
    input_ids: tuple[ID,...]
    parameters: dict[str,Any] = Field(default_factory=dict)
    numeric_policy: NumericPolicy = Field(default_factory=NumericPolicy)
    budget: int = Field(default=MAX_ITEMS, ge=1, le=MAX_ITEMS, strict=True)
    seed: int | None = Field(default=None, strict=True, ge=0, le=2**64-1)
    memory_budget_bytes: int = Field(default=1024**3, strict=True, ge=64*1024**2, le=4*1024**3)
    wall_budget_seconds: Finite = Field(default=120, ge=.1, le=600)
    revision: int = Field(ge=0, strict=True)
    @model_validator(mode="after")
    def check(self):
        finite_json(self.parameters)
        return self

class Annotation(Model):
    text: str = Field(max_length=256)
    anchor: P2 | P3
    object_id: ID | None = None

class Keyframe(Model):
    frame: int = Field(strict=True,ge=0,le=599)
    value: Any
    @model_validator(mode="after")
    def check(self):
        finite_json(self.value)
        return self
class ParameterTrack(Model):
    parameter: ID
    interpolation: Literal["step","linear"]="step"
    keyframes: tuple[Keyframe,...] = Field(min_length=1,max_length=600)
    @model_validator(mode="after")
    def check(self):
        frames=[k.frame for k in self.keyframes]
        if frames!=sorted(set(frames)): raise ValueError("keyframes must have unique increasing frame IDs")
        if self.interpolation=="linear" and any(type(k.value) not in (int,float) for k in self.keyframes):
            raise ValueError("linear parameter track requires numeric scalar keyframes")
        return self
class Timeline(Model):
    fps: Literal[24,30,60]=30
    frames: int=Field(default=180,strict=True,ge=1,le=600)
    parameter_tracks: tuple[ParameterTrack,...]=()
    @model_validator(mode="after")
    def check(self):
        if len({t.parameter for t in self.parameter_tracks})!=len(self.parameter_tracks): raise ValueError("duplicate parameter track")
        if any(k.frame>=self.frames for t in self.parameter_tracks for k in t.keyframes): raise ValueError("keyframe outside timeline")
        return self

class Scene(Model):
    scene_id: ID
    object_ids: tuple[ID,...]=()
    experiment_id: ID | None=None
    run_ids: tuple[ID,...]=()
    layer_order: tuple[ID,...]=()
    theme: Literal["light","dark"]="light"
    extent: tuple[Coord,Coord,Coord,Coord] | None=None
    camera: tuple[Finite,Finite] | None=None
    annotations: tuple[Annotation,...]=()
    timeline: Timeline | None=None
    @model_validator(mode="after")
    def check(self):
        if self.extent is not None:
            x0,y0,x1,y1=self.extent
            if not (x0<x1 and y0<y1): raise ValueError("invalid scene extent")
        if len(set(self.object_ids))!=len(self.object_ids) or len(set(self.layer_order))!=len(self.layer_order): raise ValueError("duplicate scene references")
        return self

class Experiment(Model):
    id: ID
    request: OperationRequest
    source: str
    seed: int | None=Field(default=None,strict=True,ge=0,le=2**64-1)
    expected_invariants: tuple[str,...]=()
    metadata: dict[str,Any]=Field(default_factory=dict)

class OperationResult(Model):
    run_id: str
    input_hash: str
    revision: int
    status: Literal["ok","invalid_input","degenerate","unsupported","numerical_failure","budget_exceeded","cancelled"]
    quality: Literal["exact_predicate","analytic_constructed","validated_numeric","approximate","unverified","not_applicable"]
    output: dict[str,Any] = Field(default_factory=dict)
    diagnostics: tuple[str,...] = ()
    validation: dict[str,Any] = Field(default_factory=dict)
    backend: dict[str,str] = Field(default_factory=dict)
    timings: dict[str,float] = Field(default_factory=dict)
    artifacts: tuple[str,...] = ()
    @model_validator(mode="after")
    def check(self):
        finite_json(self.output)
        finite_json(self.validation)
        if self.status!="ok" and self.quality=="exact_predicate": raise ValueError("failed result cannot be exact")
        return self

class DomainError(ValueError):
    def __init__(self,message,status="invalid_input"):
        super().__init__(message)
        self.status=status
