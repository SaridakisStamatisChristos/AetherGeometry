"""Single-user loopback workstation. No arbitrary file paths in HTTP."""
from contextlib import asynccontextmanager
from pathlib import Path
import hashlib
import secrets
import socket
import threading
import tempfile
import io
import zipfile
import json
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response, JSONResponse, FileResponse
from pydantic import ValidationError
from ..project import Project, Workspace, Conflict, MAX_BYTES, strict_json, export_bundle, import_bundle
from ..contracts import OperationRequest, OperationResult, DomainError, canonical
from ..operations import capabilities, GeometryEngine
from ..experiments import new_project, blank_project, generate_cloud, GALLERY, request_for
from ..constructions import evaluate
from ..interchange import import_data, exact_weld, preserve_source
from ..jobs import Jobs
from ..render import render_bytes, animate, video

HERE=Path(__file__).parent
CSP="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"

def create_app(root,allowed_hosts=("127.0.0.1:8000","localhost:8000")):
    ws=Workspace(root,new_project())
    jobs=Jobs(ws)
    token=secrets.token_urlsafe(32)
    artifacts={}
    render_lock=threading.Lock()
    construction_lock=threading.Lock()
    construction_cache={}
    asset_root=Path(root)/"artifacts"
    asset_root.mkdir(exist_ok=True)
    @asynccontextmanager
    async def lifespan(app):
        try: yield
        finally: jobs.close()
    app=FastAPI(title="AetherGeometry",docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.state.workspace=ws;app.state.jobs=jobs
    def error(code,message,status):
        return JSONResponse({"code":code,"message":str(message),"details":{},"request_id":secrets.token_hex(8)},status_code=status)
    @app.middleware("http")
    async def boundaries(request:Request,call_next):
        host=request.headers.get("host","")
        origin=request.headers.get("origin")
        if host not in allowed_hosts or (origin is not None and origin!="http://"+host):
            return error("forbidden_origin","unapproved Host or Origin",403)
        if request.method not in ("GET","HEAD"):
            if not secrets.compare_digest(request.headers.get("x-aether-token",""),token):
                return error("write_token_required","missing or invalid session token",403)
            length=request.headers.get("content-length")
            if length is None or not length.isdecimal() or int(length)>MAX_BYTES:
                return error("request_budget","bounded Content-Length required",413)
        try:
            response=await call_next(request)
        except Exception:
            return error("internal_error","operation could not complete",500)
        response.headers["Content-Security-Policy"]=CSP
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Cache-Control"]="no-store"
        response.headers["Referrer-Policy"]="no-referrer"
        return response
    @app.exception_handler(Conflict)
    async def conflict(request,e): return error("revision_conflict",e,409)
    @app.exception_handler(ValidationError)
    async def validation(request,e): return error("invalid_schema",e,422)
    @app.exception_handler(DomainError)
    async def domain(request,e): return error(e.status,e,413 if e.status=="budget_exceeded" else 422)
    @app.exception_handler(ValueError)
    async def value(request,e): return error("invalid_input",e,422)
    @app.exception_handler(KeyError)
    async def missing(request,e): return error("not_found","unknown resource",404)
    @app.exception_handler(RuntimeError)
    async def busy(request,e): return error("busy",e,409)
    @app.get("/")
    def home(): return FileResponse(HERE/"index.html",media_type="text/html")
    @app.get("/app.js")
    def js(): return FileResponse(HERE/"app.js",media_type="application/javascript")
    @app.get("/style.css")
    def css(): return FileResponse(HERE/"style.css",media_type="text/css")
    async def bounded_body(request):
        result=bytearray()
        async for part in request.stream():
            if len(result)+len(part)>MAX_BYTES:raise DomainError("request exceeds byte budget","budget_exceeded")
            result.extend(part)
        return bytes(result)
    @app.get("/api/v1/session")
    def session(): return {"token":token,"project_id":ws.snapshot().project_id}
    @app.get("/api/v1/health")
    def health(): return {"alive":True}
    @app.get("/api/v1/ready")
    def ready():
        if not ws.path.is_file(): return error("not_ready","workspace unavailable",503)
        return {"ready":True,"revision":ws.snapshot().revision}
    @app.get("/api/v1/capabilities")
    def caps(): return {**capabilities(),"gallery":GALLERY}
    def project_id(pid):
        if ws.snapshot().project_id!=pid: raise KeyError(pid)
    def packet(p):
        with construction_lock:
            previous=construction_cache.get("nodes")
            evaluated=evaluate(p,previous)
            construction_cache.update(hash=p.sha256,nodes=evaluated["nodes"])
        return {"project":p.to_dict(),"sha256":p.sha256,"constructions":evaluated,"recovery_notice":ws.recovery_notice}
    @app.get("/api/v1/projects/{pid}")
    def get_project(pid:str):
        project_id(pid);return packet(ws.snapshot())
    @app.post("/api/v1/projects")
    async def create(request:Request):
        data=strict_json(await bounded_body(request))
        before=ws.snapshot()
        if "template" in data:p=new_project(data["template"],before.project_id,data.get("seed",42))
        elif "blank" in data:p=blank_project(data["blank"]["dimension"],data["blank"]["unit"],before.project_id)
        else:p=Project(data["project"])
        return packet(ws.replace_project(data.get("revision"),p))
    @app.patch("/api/v1/projects/{pid}")
    async def edit(pid:str,request:Request):
        project_id(pid);data=strict_json(await bounded_body(request))
        if data.get("history") in ("undo","redo"): p=ws.history(data["revision"],data["history"]=="redo")
        else: p=ws.edit(data["revision"],data["edit"])
        return packet(p)
    @app.post("/api/v1/projects/{pid}/preview")
    async def preview(pid:str,request:Request):
        project_id(pid);data=strict_json(await bounded_body(request));p=ws.snapshot()
        candidate=p.apply_edit(data["revision"],{"objects":data["objects"]})
        with construction_lock:previous=construction_cache.get("nodes")
        return {"base_revision":p.revision,"constructions":evaluate(candidate,previous)}
    @app.post("/api/v1/projects/{pid}/generate")
    async def generate(pid:str,request:Request):
        project_id(pid);data=strict_json(await bounded_body(request));p=ws.snapshot()
        if data.get("revision")!=p.revision:raise Conflict("stale revision")
        if p.model.space.dimension!=2:raise ValueError("2D generator requires 2D project")
        o=generate_cloud(data["count"],data["seed"],data.get("window",[-1,-1,1,1]),"sites-"+secrets.token_hex(5))
        scenes=[{**s,"object_ids":[*s["object_ids"],o["id"]]} for s in p.to_dict()["scenes"]]
        return packet(ws.edit(p.revision,{"objects":[*p.to_dict()["objects"],o],"scenes":scenes}))
    @app.post("/api/v1/projects/{pid}/imports")
    async def imports(pid:str,request:Request,format:str,unit:str,revision:int):
        project_id(pid)
        before=ws.snapshot()
        if revision!=before.revision:raise Conflict("stale revision")
        raw=await bounded_body(request)
        if format=="bundle":
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"project.zip";path.write_bytes(raw);p=import_bundle(path,source_root=root)
            if p.model.space.unit!=unit:raise ValueError("bundle unit differs from explicit import unit")
        else:p=import_data(raw,format,unit,"browser upload")
        before=ws.snapshot()
        if revision!=before.revision:raise Conflict("stale revision")
        preserve_source(raw,root)
        if format in ("json","bundle"):return packet(ws.replace_project(revision,p))
        d=p.to_dict();o=d["objects"][0];o["id"]="import-"+secrets.token_hex(6)
        if d["space"]["dimension"]!=before.model.space.dimension or d["space"]["unit"]!=before.model.space.unit:
            # Explicit new workspace is required for a coordinate-space change.
            raise ValueError("import coordinate space mismatch; create matching project first")
        scenes=[{**s,"object_ids":[*s["object_ids"],o["id"]]} for s in before.to_dict()["scenes"]]
        return packet(ws.edit(revision,{"objects":[*before.to_dict()["objects"],o],"scenes":scenes}))
    @app.post("/api/v1/projects/{pid}/runs",status_code=202)
    async def run(pid:str,request:Request):
        project_id(pid);data=strict_json(await bounded_body(request))
        req=OperationRequest.model_validate(data)
        if req.revision!=ws.snapshot().revision: raise Conflict("stale revision")
        job=jobs.submit(req)
        return {"job_id":job,"state":jobs.get(job)["state"]}
    @app.get("/api/v1/runs/{job}")
    def result(job:str): return jobs.get(job)
    @app.post("/api/v1/runs/{job}/cancel")
    def cancel(job:str): return jobs.cancel(job)
    def store_artifact(raw,extension,mime,revision,input_hash):
        if len(artifacts)>=128: raise RuntimeError("artifact count budget")
        if len(raw)>MAX_BYTES: raise DomainError("artifact exceeds download budget","budget_exceeded")
        sha=hashlib.sha256(raw).hexdigest(); aid=secrets.token_hex(16)
        from ..project import atomic_write
        path=asset_root/(aid+"."+extension)
        atomic_write(path,raw)
        artifacts[aid]={"path":path,"mime":mime,"sha256":sha,"revision":revision,"input_hash":input_hash}
        return {"artifact_id":aid,"url":"/api/v1/artifacts/"+aid,"sha256":sha,"size":len(raw),"revision":revision,"input_hash":input_hash}
    @app.post("/api/v1/projects/{pid}/renders")
    async def render(pid:str,request:Request):
        project_id(pid);data=strict_json(await bounded_body(request));p=ws.snapshot()
        if data.get("revision")!=p.revision: raise Conflict("stale revision")
        fmt=data.get("format","svg");scene=data.get("scene","main")
        frozen=None
        if data.get("job_id"):
            record=jobs.get(data["job_id"])
            if record["input_project_hash"]!=p.sha256 or "result" not in record:raise Conflict("run is unavailable or belongs to an older project revision")
            frozen=OperationResult.model_validate(record["result"])
        if fmt not in ("svg","png","json","bundle","frames","mp4"): raise ValueError("unknown export format")
        if not render_lock.acquire(blocking=False): raise RuntimeError("renderer busy")
        try:
            from starlette.concurrency import run_in_threadpool
            def compute():
                if fmt=="json":
                    result=frozen or GeometryEngine().run(p,request_for(p))
                    return canonical(result.model_dump(mode="json")),"json","application/json",result.input_hash
                if fmt in ("svg","png"):
                    raw,r=render_bytes(p,scene,fmt,result=frozen,frame=data.get("frame"),frames=data.get("frames"))
                    return raw,fmt,"image/svg+xml" if fmt=="svg" else "image/png",r.input_hash if r else None
                with tempfile.TemporaryDirectory() as tmp:
                    dest=Path(tmp)
                    if fmt=="bundle":
                        export_bundle(p,dest/"project.zip",source_root=root);return (dest/"project.zip").read_bytes(),"zip","application/zip",None
                    fps=data.get("fps",30);count=data.get("frames",30)
                    if type(count) is not int or not 1<=count<=180: raise ValueError("studio export frame cap 180")
                    if fmt=="mp4":
                        manifest=video(p,dest/"video.mp4",scene,fps,count,result=frozen)
                        return (dest/"video.mp4").read_bytes(),"mp4","video/mp4",manifest["input_hash"]
                    manifest=animate(p,dest/"frames",scene,fps,count,result=frozen)
                    buf=io.BytesIO()
                    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
                        for f in sorted((dest/"frames").iterdir()):
                            if buf.tell()+f.stat().st_size>MAX_BYTES: raise DomainError("frame archive budget","budget_exceeded")
                            z.write(f,f.name)
                    return buf.getvalue(),"zip","application/zip",manifest["input_hash"]
            raw,ext,mime,ih=await run_in_threadpool(compute)
            if p.sha256!=ws.snapshot().sha256: raise Conflict("render revision changed")
            return store_artifact(raw,ext,mime,p.revision,ih)
        finally: render_lock.release()
    @app.get("/api/v1/artifacts/{aid}")
    def artifact(aid:str,download:bool=False):
        a=artifacts[aid]
        if hashlib.sha256(a["path"].read_bytes()).hexdigest()!=a["sha256"]: raise ValueError("artifact integrity failure")
        return FileResponse(a["path"],media_type=a["mime"],filename=a["path"].name if download else None)
    return app

def serve(workspace,port=0):
    import uvicorn
    if not 0<=port<=65535: raise ValueError("invalid port")
    sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1",port));sock.listen(128);actual=sock.getsockname()[1]
        app=create_app(workspace,("127.0.0.1:"+str(actual),"localhost:"+str(actual)))
        print("AetherGeometry: http://127.0.0.1:"+str(actual),flush=True)
        uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=actual,access_log=False)).run(sockets=[sock])
    finally: sock.close()
