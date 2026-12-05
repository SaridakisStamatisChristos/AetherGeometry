"""Headless command line entrypoints."""
import argparse
import json
import sys
from pathlib import Path
from pydantic import ValidationError
from .contracts import OperationRequest, DomainError, canonical
from .project import Project, atomic_write, schema, export_bundle, import_bundle
from .operations import GeometryEngine, capabilities, export_run
from .experiments import GALLERY,new_project,blank_project,request_for
from .interchange import read_bytes,import_data,export_npz,preserve_source,export_geometry,export_result_npz,neutral_packet

def parser():
    p=argparse.ArgumentParser(prog="aethergeometry")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("doctor")
    q=sub.add_parser("list-operations");q.add_argument("--json",action="store_true")
    q=sub.add_parser("new");q.add_argument("directory");q.add_argument("--template",choices=[*GALLERY,"blank"],default="polygon-hole");q.add_argument("--seed",type=int,default=42);q.add_argument("--dimension",type=int,choices=(2,3),default=2);q.add_argument("--unit",default="m")
    q=sub.add_parser("validate");q.add_argument("project")
    q=sub.add_parser("schema");q.add_argument("--out");q.add_argument("--kind",choices=("project","request","result","scene","experiment"),default="project")
    q=sub.add_parser("run");q.add_argument("project");g=q.add_mutually_exclusive_group(required=True);g.add_argument("--op");g.add_argument("--experiment");q.add_argument("--input",action="append",default=[]);q.add_argument("--parameters",default="{}");q.add_argument("--out");q.add_argument("--replace",action="store_true")
    for command in ("render","animate","video"):
        q=sub.add_parser(command);q.add_argument("project");q.add_argument("--scene",default="main");q.add_argument("--out",required=True);q.add_argument("--width",type=int,default=1600 if command=="render" else 1920);q.add_argument("--height",type=int,default=900 if command=="render" else 1080)
        if command=="render": q.add_argument("--format",choices=("svg","png"),default="svg");q.add_argument("--replace",action="store_true")
        else: q.add_argument("--fps",type=int,default=30);q.add_argument("--frames",type=int,default=180)
    q=sub.add_parser("import");q.add_argument("source");q.add_argument("--format",choices=("csv","json","obj","stl","wkt","bundle"),required=True);q.add_argument("--unit",required=True);q.add_argument("--out",required=True);q.add_argument("--replace",action="store_true")
    q=sub.add_parser("export");q.add_argument("source");q.add_argument("--format",choices=("json","npz","bundle","csv","obj","stl","wkt","neutral"),required=True);q.add_argument("--object");q.add_argument("--out",required=True);q.add_argument("--replace",action="store_true")
    q=sub.add_parser("recover");q.add_argument("workspace")
    q=sub.add_parser("serve");q.add_argument("--workspace",default="workspace");q.add_argument("--port",type=int,default=0)
    q=sub.add_parser("benchmark");q.add_argument("--suite",default="smoke");q.add_argument("--out",required=True);q.add_argument("--replace",action="store_true")
    return p

def emit(data): print(canonical(data).decode())
def main(argv=None):
    a=parser().parse_args(argv)
    try:
        if a.command=="doctor": emit(capabilities())
        elif a.command=="list-operations": emit(capabilities()["operations"])
        elif a.command=="schema":
            if a.out: atomic_write(a.out,canonical(schema(a.kind)))
            else: emit(schema(a.kind))
        elif a.command=="new":
            p=blank_project(a.dimension,a.unit,Path(a.directory).name) if a.template=="blank" else new_project(a.template,Path(a.directory).name,a.seed)
            p.save(Path(a.directory)/"project.geom.json");emit({"project":str(Path(a.directory)/"project.geom.json"),"hash":p.sha256})
        elif a.command=="validate":
            p=Project.load(a.project);emit({"valid":True,"hash":p.sha256,"revision":p.revision})
        elif a.command=="run":
            p=Project.load(a.project)
            req=request_for(p,a.experiment) if a.experiment else OperationRequest(op=a.op,input_ids=a.input,parameters=json.loads(a.parameters),revision=p.revision)
            r=GeometryEngine().run(p,req)
            if a.out:
                path=Path(a.out)
                if not path.suffix: path=path/"result.json"
                export_run(r,path,a.replace)
            emit(r.model_dump(mode="json"))
            return 0 if r.status=="ok" else 3 if r.status in ("invalid_input","degenerate","unsupported") else 5
        elif a.command in ("render","animate","video"):
            from . import render as rr
            p=Project.load(a.project)
            kw={"scene":a.scene,"out":a.out,"width":a.width,"height":a.height}
            if a.command=="render": kw.update(format=a.format,replace=a.replace)
            else: kw.update(fps=a.fps,frames=a.frames)
            emit(getattr(rr,a.command)(p,**kw))
        elif a.command=="import":
            raw=read_bytes(a.source)
            if a.format=="bundle":
                p=import_bundle(a.source,source_root=Path(a.out).parent)
                if p.model.space.unit!=a.unit:raise ValueError("bundle unit differs from explicit import unit")
            else:p=import_data(raw,a.format,a.unit,Path(a.source).name);preserve_source(raw,Path(a.out).parent)
            p.save(a.out,a.replace);emit({"hash":p.sha256})
        elif a.command=="export":
            path=Path(a.source)
            if path.is_dir(): path=path/"result.json"
            if a.format=="json": atomic_write(a.out,read_bytes(path),a.replace)
            elif a.format=="bundle": export_bundle(Project.load(path),a.out,a.replace,source_root=path.parent)
            elif a.format in ("csv","obj","stl","wkt"):emit(export_geometry(Project.load(path),a.out,a.format,a.object,a.replace));return 0
            elif a.format=="neutral":atomic_write(a.out,canonical(neutral_packet(Project.load(path))),a.replace)
            else:
                try: p=Project.load(path)
                except (ValidationError,ValueError):
                    from .project import strict_json
                    from .contracts import OperationResult
                    r=OperationResult.model_validate(strict_json(read_bytes(path)))
                    export_result_npz(r,a.out,a.replace)
                else: export_npz(p,a.out,a.replace)
            emit({"path":a.out})
        elif a.command=="benchmark":
            from .benchmark import benchmark
            result=benchmark(a.suite);atomic_write(a.out,canonical(result),a.replace);emit(result)
        elif a.command=="recover":
            from .project import Workspace
            w=Workspace(a.workspace,new_project());p=w.recover()
            emit({"revision":p.revision,"hash":p.sha256,"recovery_notice":w.recovery_notice})
        elif a.command=="serve":
            from .studio.server import serve
            serve(a.workspace,a.port)
        return 0
    except KeyboardInterrupt: return 130
    except DomainError as e:
        print(str(e),file=sys.stderr);return 3 if e.status in ("invalid_input","degenerate","unsupported") else 5
    except ImportError as e:
        print("optional capability unavailable: "+str(e),file=sys.stderr);return 3
    except (ValidationError,ValueError) as e:
        print(str(e),file=sys.stderr);return 2
    except OSError as e:
        print(str(e),file=sys.stderr);return 4
    except Exception as e:
        print(str(e),file=sys.stderr);return 5

if __name__=="__main__": raise SystemExit(main())
