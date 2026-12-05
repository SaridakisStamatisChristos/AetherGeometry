"""Reproducible measured smoke baseline; no superiority claims."""
import platform
import statistics
import time
import numpy as np
from .operations import GeometryEngine, versions
from .experiments import new_project,request_for

def benchmark(suite="smoke",repeats=20):
    if suite!="smoke" or type(repeats) is not int or not 5<=repeats<=100: raise ValueError("unsupported benchmark")
    cases=[]
    for name in ("orientation","polygon-hole","hull","delaunay","voronoi","nearest","mesh-inspect","mesh-section"):
        p=new_project(name);req=request_for(p);engine=GeometryEngine()
        warm=engine.run(p,req)
        if warm.status!="ok": raise RuntimeError("benchmark correctness gate "+name+": "+str(warm.diagnostics))
        samples=[]
        for _ in range(repeats):
            start=time.perf_counter();r=engine.run(p,req);elapsed=time.perf_counter()-start
            if r.status!="ok" or r.output!=warm.output: raise RuntimeError("benchmark semantic mismatch")
            samples.append(elapsed)
        cases.append({"template":name,"project_hash":p.sha256,"seed":42,"samples_seconds":samples,"median":statistics.median(samples),"p95":float(np.quantile(samples,.95)),"validation":warm.validation})
    return {"suite":suite,"platform":platform.platform(),"python":platform.python_version(),"processor":platform.processor(),"versions":versions(),"cases":cases,"claim":"local end-to-end SDK timings only; no speedup or peak RSS claim"}
