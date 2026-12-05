"""Explicit coordinate transformations; preserve source and report determinant."""
import numpy as np
from fractions import Fraction
from .contracts import GeometryObject,CoordinateSpace,DomainError
from .kernel import affine

def transform_object(obj,matrix,offset,source_space,target_space):
    """Return a new geometry value, never mutate or silently repair the original."""
    obj=GeometryObject.model_validate(obj)
    source=CoordinateSpace.model_validate(source_space);target=CoordinateSpace.model_validate(target_space)
    if source.dimension!=target.dimension:raise DomainError("dimension conversion unsupported","unsupported")
    if (source.scale_to_si is None)!=(target.scale_to_si is None):raise DomainError("unitless/physical conversion requires explicit physical calibration","unsupported")
    factor=(source.scale_to_si/target.scale_to_si) if source.scale_to_si is not None else 1.
    m=np.asarray(matrix,dtype=float)*factor;t=np.asarray(offset,dtype=float)
    diagnostic=affine([np.zeros(source.dimension)],m,t)
    if diagnostic["singular"]:raise DomainError("singular affine transformation","degenerate")
    def points(rows):
        if not len(rows):return []
        return affine(rows,m,t)["coordinates"]
    raw=obj.model_dump(mode="json");d=raw["data"];kind=obj.kind
    if kind=="point":d["coordinates"]=points([d["coordinates"]])[0]
    elif kind in ("point_set","polyline"):d["coordinates"]=points(d["coordinates"])
    elif kind=="segment":d["a"],d["b"]=points([d["a"],d["b"]])
    elif kind=="line":
        d["point"]=points([d["point"]])[0];d["direction"]=(m@d["direction"]).tolist()
    elif kind=="polygon":
        d["exterior"]=points(d["exterior"]);d["holes"]=[points(h) for h in d["holes"]]
    elif kind=="triangle_mesh":d["vertices"]=points(d["vertices"])
    elif kind=="circle":
        a,b=[tuple(Fraction.from_float(float(v)) for v in m[:,i]) for i in range(2)]
        if sum(x*y for x,y in zip(a,b))!=0 or sum(x*x for x in a)!=sum(x*x for x in b):
            raise DomainError("non-similarity maps circle to unsupported conic","unsupported")
        d["center"]=points([d["center"]])[0];d["radius"]*=float(np.linalg.norm(m[:,0]))
    else:raise DomainError("explicit transformation unsupported for "+kind,"unsupported")
    result=GeometryObject.model_validate(raw)
    return {"object":result.model_dump(mode="json"),"source":obj.model_dump(mode="json"),"source_space":source.model_dump(mode="json"),"target_space":target.model_dump(mode="json"),"unit_factor":factor,"determinant":diagnostic["determinant"],"determinant_sign":diagnostic["determinant_sign"],"quality":"approximate_construction"}
