"""Bounded spawn-worker lifecycle. The parent owns publication."""
import multiprocessing as mp
import threading
from uuid import uuid4
from .project import Project
from .contracts import OperationRequest

def worker(conn,project,request):
    try:
        from .operations import GeometryEngine
        result=GeometryEngine().run(Project(project),OperationRequest.model_validate(request))
        conn.send(("result",result.model_dump(mode="json")))
    except Exception as e:
        conn.send(("error",str(e)))
    finally: conn.close()

class Jobs:
    def __init__(self,workspace):
        self.workspace=workspace;self.context=mp.get_context("spawn")
        self.lock=threading.RLock();self.records={};self.active={}
    def submit(self,request):
        with self.lock:
            self.poll()
            if self.active: raise RuntimeError("worker busy")
            if len(self.records)>=256: raise RuntimeError("job history budget")
            p=self.workspace.snapshot()
            if request.revision!=p.revision: raise ValueError("stale revision")
            job=str(uuid4());parent,child=self.context.Pipe(duplex=False)
            proc=self.context.Process(target=worker,args=(child,p.to_dict(),request.model_dump(mode="json")),daemon=True)
            proc.start();child.close()
            self.records[job]={"job_id":job,"state":"running","revision":p.revision,"input_project_hash":p.sha256}
            self.active[job]=(proc,parent)
            return job
    def poll(self):
        with self.lock:
            for job,(proc,conn) in list(self.active.items()):
                record=self.records[job]
                if conn.poll():
                    try: kind,result=conn.recv()
                    except EOFError: kind,result="error","worker closed without result"
                    proc.join(1)
                    if proc.is_alive(): proc.terminate();proc.join()
                    with self.workspace.lock:
                        stale=record["input_project_hash"]!=self.workspace.current.sha256
                        if stale: record["state"]="stale"
                        elif kind=="result": record.update(state="succeeded" if result["status"]=="ok" else "failed",result=result)
                        else: record.update(state="failed",error=result)
                    conn.close();del self.active[job]
                elif not proc.is_alive():
                    proc.join();conn.close();del self.active[job];record.update(state="failed",error="worker exit without result")
    def get(self,job):
        with self.lock:
            self.poll()
            return dict(self.records[job])
    def cancel(self,job):
        with self.lock:
            if job in self.active:
                proc,conn=self.active[job]; self.records[job]["state"]="cancel_requested"
                proc.terminate();proc.join(5)
                if proc.is_alive(): proc.kill();proc.join(5)
                if proc.is_alive(): raise RuntimeError("worker not reaped")
                conn.close();del self.active[job];self.records[job]["state"]="cancelled"
            return self.get(job)
    def close(self):
        with self.lock:
            for job in list(self.active): self.cancel(job)
