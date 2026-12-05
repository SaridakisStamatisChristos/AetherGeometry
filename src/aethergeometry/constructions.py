"""Evaluated construction graph with explicit blocked and degenerate states."""
from .contracts import DomainError, GeometryObject, digest
from . import kernel as k

def evaluate(project,previous=None):
    model=project.model
    values={o.id:{"status":"ok","kind":o.kind,"data":o.data,"fingerprint":digest(o.model_dump(mode="json"))} for o in model.objects}
    pending={n.id:n for n in model.constructions}
    states={}; computed=[]
    while pending:
        for i,node in list(pending.items()):
            if not all(j in values for j in node.inputs): continue
            del pending[i]
            deps=[values[j] for j in node.inputs]
            key=digest({"node":node.model_dump(mode="json"),"inputs":[d["fingerprint"] for d in deps]})
            if previous and i in previous and previous[i]["fingerprint"]==key:
                state=dict(previous[i])
            elif any(x["status"]!="ok" for x in deps):
                state={"status":"blocked","diagnostic":"upstream construction unavailable"}
            else:
                computed.append(i)
                try:
                    op=node.op
                    if node.parameters: raise DomainError("unsupported construction parameters")
                    if op in ("point.midpoint","line.from_points","line.perpendicular_bisector","line.angle_bisector","triangle.circumcenter","triangle.incenter","circle.from_center_point","circle.through_three"):
                        if any(d["kind"]!="point" for d in deps): raise DomainError("expected point inputs")
                        args=[d["data"]["coordinates"] for d in deps]
                        if op=="point.midpoint": kind,data="point",{"coordinates":k.midpoint(*args)}
                        elif op=="line.perpendicular_bisector": kind,data="line",k.perpendicular_bisector(*args)
                        elif op=="line.from_points": kind,data="line",k.line_from_points(*args)
                        elif op=="line.angle_bisector": kind,data="line",k.angle_bisector(*args)
                        elif op=="circle.from_center_point": kind,data="circle",k.circle_from_center_point(*args)
                        elif op=="circle.through_three":
                            kind,data="circle",k.circle_through_three(*args)
                            data.pop("radius_residual")
                        else:
                            kind,data="point",{"coordinates":k.triangle_centers(*args)["circumcenter" if op.endswith("circumcenter") else "incenter"]}
                    elif op=="line.intersection":
                        if [d["kind"] for d in deps]!=["line","line"]: raise DomainError("expected lines")
                        a,b=[d["data"] for d in deps]; res=k.intersect_lines(a["point"],a["direction"],b["point"],b["direction"])
                        if res["kind"]!="point": raise DomainError(res["kind"],"degenerate")
                        kind,data="point",{"coordinates":res["coordinates"]}
                    elif op in ("circle.line_intersection","circle.intersection"):
                        expected=["circle","line"] if op=="circle.line_intersection" else ["circle","circle"]
                        if [d["kind"] for d in deps]!=expected: raise DomainError("incompatible circle inputs")
                        a,b=[d["data"] for d in deps]
                        res=k.circle_line(a["center"],a["radius"],b["point"],b["direction"]) if expected[1]=="line" else k.circle_circle(a["center"],a["radius"],b["center"],b["radius"])
                        if not res["points"]: raise DomainError(res["kind"],"degenerate")
                        kind,data="point",{"coordinates":res["points"][0 if node.branch_policy=="first" else -1]}
                    else: raise DomainError("unsupported construction","unsupported")
                    checked=GeometryObject(id=i,kind=kind,data=data,source={"kind":"derived","reference":node.op,"license":"input provenance"})
                    state={"status":"ok","kind":kind,"data":checked.data}
                except (ValueError,TypeError,ArithmeticError) as e:
                    state={"status":getattr(e,"status","invalid_input"),"diagnostic":str(e)}
            state.update(fingerprint=key,inputs=list(node.inputs),revision=model.revision)
            values[i]=states[i]=state
    return {"nodes":states,"computed":computed}
