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
from ..project import Project, Workspace, Conflict, MAX_BYTES, strict_json, export_bundle
from ..contracts import OperationRequest, DomainError, canonical
from ..operations import capabilities, GeometryEngine
from ..experiments import new_project, GALLERY, request_for
from ..constructions import evaluate
from ..interchange import import_data, exact_weld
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
    def packet(p): return {"project":p.to_dict(),"sha256":p.sha256,"constructions":evaluate(p)}
    @app.get("/api/v1/projects/{pid}")
    def get_project(pid:str):
        project_id(pid);return packet(ws.snapshot())
    @app.post("/api/v1/projects")
    async def create(request:Request):
        data=strict_json(await request.body())
        with ws.lock:
            before=ws.current
            if data.get("revision")!=before.revision: raise Conflict("stale revision")
            if "template" in data: p=new_project(data["template"],before.project_id,data.get("seed",42))
            else: p=Project(data["project"])
            d=p.to_dict();d["revision"]=before.revision+1;d["project_id"]=before.project_id
            after=Project(d);after.save(ws.path,replace=True);ws.current=after;ws.undo_stack.append(before);ws.redo_stack.clear()
            return packet(after)
    @app.patch("/api/v1/projects/{pid}")
    async def edit(pid:str,request:Request):
        project_id(pid);data=strict_json(await request.body())
        if data.get("history") in ("undo","redo"): p=ws.history(data["revision"],data["history"]=="redo")
        else: p=ws.edit(data["revision"],data["edit"])
        return packet(p)
    @app.post("/api/v1/projects/{pid}/imports")
    async def imports(pid:str,request:Request,format:str,unit:str,revision:int):
        project_id(pid)
        raw=await request.body()
        p=import_data(raw,format,unit,"browser upload")
        with ws.lock:
            before=ws.current
            if revision!=before.revision: raise Conflict("stale revision")
            if format=="json":
                d=p.to_dict();d["project_id"]=pid;d["revision"]=before.revision+1
                after=Project(d)
            else:
                d=p.to_dict();o=d["objects"][0]
                o["id"]="import-"+secrets.token_hex(6)
                if d["space"]["dimension"]!=before.model.space.dimension or d["space"]["unit"]!=before.model.space.unit:
                    raise ValueError("import coordinate space mismatch; create matching project first")
                after=before.apply_edit(revision,{"objects":[*before.to_dict()["objects"],o]})
                # Preserve actual uploaded source separately; no user filename is interpreted as path.
                from ..project import atomic_write
                path=Path(root)/"sources"/hashlib.sha256(raw).hexdigest()
                if not path.exists(): atomic_write(path,raw)
            after.save(ws.path,replace=True);ws.current=after;ws.undo_stack.append(before);ws.redo_stack.clear()
            return packet(after)
    @app.post("/api/v1/projects/{pid}/runs",status_code=202)
    async def run(pid:str,request:Request):
        project_id(pid);data=strict_json(await request.body())
        req=OperationRequest.model_validate(data)
        if req.revision!=ws.snapshot().revision: raise Conflict("stale revision")
        return {"job_id":jobs.submit(req),"state":"running"}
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
        project_id(pid);data=strict_json(await request.body());p=ws.snapshot()
        if data.get("revision")!=p.revision: raise Conflict("stale revision")
        fmt=data.get("format","svg");scene=data.get("scene","main")
        if fmt not in ("svg","png","json","bundle","frames","mp4"): raise ValueError("unknown export format")
        if not render_lock.acquire(blocking=False): raise RuntimeError("renderer busy")
        try:
            from starlette.concurrency import run_in_threadpool
            def compute():
                if fmt=="json":
                    result=GeometryEngine().run(p,request_for(p))
                    return canonical(result.model_dump(mode="json")),"json","application/json",result.input_hash
                if fmt in ("svg","png"):
                    raw,r=render_bytes(p,scene,fmt,frame=data.get("frame"),frames=data.get("frames"))
                    return raw,fmt,"image/svg+xml" if fmt=="svg" else "image/png",r.input_hash if r else None
                with tempfile.TemporaryDirectory() as tmp:
                    dest=Path(tmp)
                    if fmt=="bundle":
                        export_bundle(p,dest/"project.zip");return (dest/"project.zip").read_bytes(),"zip","application/zip",None
                    fps=data.get("fps",30);count=data.get("frames",30)
                    if type(count) is not int or not 1<=count<=180: raise ValueError("studio export frame cap 180")
                    if fmt=="mp4":
                        manifest=video(p,dest/"video.mp4",scene,fps,count)
                        return (dest/"video.mp4").read_bytes(),"mp4","video/mp4",manifest["input_hash"]
                    manifest=animate(p,dest/"frames",scene,fps,count)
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
