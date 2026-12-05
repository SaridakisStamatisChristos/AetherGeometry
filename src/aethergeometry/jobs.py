"""Bounded spawn-worker lifecycle. The parent owns durable result publication."""
import multiprocessing as mp
import threading
import time
import os
from pathlib import Path
from uuid import uuid4, UUID
import psutil
from .project import Project, atomic_write, strict_json, MAX_BYTES
from .contracts import OperationRequest, canonical

def worker(conn,project,request):
    try:
        from .operations import GeometryEngine
        result=GeometryEngine().run(Project(project),OperationRequest.model_validate(request))
        raw=canonical({"kind":"result","result":result.model_dump(mode="json")})
        if len(raw)>MAX_BYTES: raw=canonical({"kind":"error","error":"result exceeds byte budget"})
        conn.send_bytes(raw)
    except Exception as e:
        try:conn.send_bytes(canonical({"kind":"error","error":str(e)}))
        except (BrokenPipeError,OSError):pass
    finally: conn.close()

_ENV_LOCK=threading.Lock()
_THREAD_ENV=("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS")

class Jobs:
    MAX_QUEUED=2
    def __init__(self,workspace):
        self.workspace=workspace;self.context=mp.get_context("spawn")
        self.lock=threading.RLock();self.records={};self.active={};self.queued={}
        self.run_dir=workspace.root/"runs";self.run_dir.mkdir(exist_ok=True)
        self.stop=threading.Event()
        self.monitor=threading.Thread(target=self._monitor,daemon=True,name="geometry-job-monitor")
        self.monitor.start()
    def _monitor(self):
        while not self.stop.wait(.05):
            self.poll()
    def _persist(self,job):
        path=self.run_dir/(job+".json")
        atomic_write(path,canonical(self.records[job]),replace=path.exists())
    def submit(self,request):
        with self.lock:
            self.poll()
            if len(self.queued)>=self.MAX_QUEUED: raise RuntimeError("worker queue full")
            if len(self.records)>=256: raise RuntimeError("job history budget")
            p=self.workspace.snapshot()
            if request.revision!=p.revision: raise ValueError("stale revision")
            job=str(uuid4())
            self.records[job]={"job_id":job,"state":"queued","revision":p.revision,"input_project_hash":p.sha256,
                               "request":request.model_dump(mode="json"),"thread_policy":{k:"1" for k in _THREAD_ENV}}
            self.queued[job]=(p,request);self._persist(job)
            self._start_next()
            return job
    def _start_next(self):
        if self.active or not self.queued or self.stop.is_set(): return
        job=next(iter(self.queued));p,request=self.queued.pop(job);record=self.records[job]
        if p.sha256!=self.workspace.snapshot().sha256:
            record["state"]="stale";self._persist(job);self._start_next();return
        parent,child=self.context.Pipe(duplex=False)
        proc=self.context.Process(target=worker,args=(child,p.to_dict(),request.model_dump(mode="json")),daemon=True)
        try:
            with _ENV_LOCK:
                old={k:os.environ.get(k) for k in _THREAD_ENV}
                try:
                    for k in _THREAD_ENV:os.environ[k]="1"
                    proc.start()
                finally:
                    for k,v in old.items():
                        if v is None:os.environ.pop(k,None)
                        else:os.environ[k]=v
        except Exception as e:
            parent.close();child.close();record.update(state="failed",error=str(e));self._persist(job);return
        child.close();record["state"]="running"
        self.active[job]=(proc,parent,time.monotonic(),request);self._persist(job)
    def _reap(self,job,terminate=False):
        proc,conn,_,_=self.active[job]
        if terminate and proc.is_alive():proc.terminate()
        proc.join(2)
        if proc.is_alive():proc.kill();proc.join(5)
        if proc.is_alive():raise RuntimeError("worker not reaped")
        conn.close();del self.active[job]
    def poll(self):
        with self.lock:
            for job,(proc,conn,started,req) in list(self.active.items()):
                record=self.records[job]
                try:
                    rss=psutil.Process(proc.pid).memory_info().rss
                    record["peak_observed_rss"]=max(record.get("peak_observed_rss",0),rss)
                except (psutil.NoSuchProcess,psutil.AccessDenied):rss=0
                if rss>req.memory_budget_bytes or time.monotonic()-started>req.wall_budget_seconds:
                    self._reap(job,True);record.update(state="failed",error="worker resource budget exceeded",status="budget_exceeded");self._persist(job);continue
                if conn.poll():
                    try: payload=strict_json(conn.recv_bytes(MAX_BYTES))
                    except (EOFError,OSError,ValueError) as e:payload={"kind":"error","error":"worker result unreadable: "+str(e)}
                    self._reap(job)
                    with self.workspace.lock:
                        if record["input_project_hash"]!=self.workspace.current.sha256:
                            record.update(state="stale",diagnostic="completed result belongs to an older revision")
                            if payload.get("kind")=="result":record["historical_result"]=payload["result"]
                        elif payload.get("kind")=="result":
                            r=payload["result"];record.update(state="succeeded" if r["status"]=="ok" else "failed",result=r)
                        else:record.update(state="failed",error=payload.get("error","worker failure"))
                    self._persist(job)
                elif not proc.is_alive():
                    self._reap(job);record.update(state="failed",error="worker exit without result");self._persist(job)
            self._start_next()
    def get(self,job):
        with self.lock:
            self.poll()
            if job not in self.records:
                try:
                    if str(UUID(job))!=job:raise ValueError
                except ValueError:raise KeyError(job)
                path=self.run_dir/(job+".json")
                if not path.is_file():raise KeyError(job)
                record=strict_json(path.read_bytes())
                if record["state"] in ("queued","running","cancel_requested"):
                    record.update(state="failed",error="interrupted prior server process")
                    self.records[job]=record;self._persist(job)
                else:self.records[job]=record
            return dict(self.records[job])
    def cancel(self,job):
        with self.lock:
            if job in self.queued:
                del self.queued[job];self.records[job]["state"]="cancelled";self._persist(job)
            elif job in self.active:
                self.records[job]["state"]="cancel_requested";self._persist(job)
                self._reap(job,True);self.records[job]["state"]="cancelled";self._persist(job)
            return self.get(job)
    def close(self):
        self.stop.set();self.monitor.join(2)
        with self.lock:
            for job in list(self.queued)+list(self.active):self.cancel(job)
