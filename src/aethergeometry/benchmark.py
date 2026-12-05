"""Reproducible measured smoke baseline; no superiority claims."""
import platform
import os
import threading
import psutil
import hashlib
import statistics
import time
import numpy as np
from .operations import GeometryEngine, versions
from .experiments import new_project,request_for

def benchmark(suite="smoke",repeats=20):
    if suite=="medium":return medium_benchmark(repeats)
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


def medium_benchmark(repeats=20):
    """Measured end-to-end workloads, independent reference checks before timing."""
    from .contracts import digest
    from .project import Project
    from .experiments import cloud,poly,mesh,generate_cloud
    from .spatial import convex_hull,delaunay,voronoi_clipped,SpatialIndex
    from .kernel import orient2d
    from .planar import polygon_overlay
    from .mesh import mesh_inspect
    from .render import render
    from scipy.spatial import ConvexHull
    from shapely.geometry import Polygon
    import tempfile
    from pathlib import Path
    if type(repeats) is not int or not 5<=repeats<=100:raise ValueError("invalid repeat count")
    rng=np.random.default_rng(42);cases=[]
    proc=psutil.Process()
    def rss():
        total=proc.memory_info().rss
        for child in proc.children(recursive=True):
            try:total+=child.memory_info().rss
            except (psutil.NoSuchProcess,psutil.AccessDenied):pass
        return total
    def measure(name,fn,check,source,n,target,scope):
        warm=fn();check(warm)
        samples=[];peaks=[]
        for _ in range(n):
            peak=[rss()];stop=threading.Event()
            def poll():
                while not stop.wait(.01):peak[0]=max(peak[0],rss())
            monitor=threading.Thread(target=poll,daemon=True);monitor.start()
            start=time.perf_counter()
            try:out=fn();elapsed=time.perf_counter()-start;peak[0]=max(peak[0],rss())
            finally:stop.set();monitor.join()
            check(out);samples.append(elapsed);peaks.append(peak[0])
        cases.append({"workload":name,"input_sha256":digest(source),"seed":42,"scope":scope,"warmups":1,"samples_seconds":samples,"median":statistics.median(samples),"p95":float(np.quantile(samples,.95)),"range_seconds":[min(samples),max(samples)],"peak_sampled_rss_bytes":max(peaks),"rss_samples_interval_seconds":.01,"sample_count":n,"target_seconds":target,"median_meets_target":statistics.median(samples)<target})
    def require(condition):
        if not condition:raise RuntimeError("benchmark correctness gate failed")
    xy=rng.uniform(-1,1,(10000,2));data=cloud("p",xy.tolist())["data"];reference=ConvexHull(xy).volume
    p=Project({"project_id":"bench","name":"10k points","space":{"dimension":2},"objects":[cloud("p",xy.tolist())]})
    raw=p._raw
    measure("project_load_10k",lambda:Project(__import__("json").loads(raw)),lambda x:require(x.sha256==p.sha256),{"project_sha256":p.sha256},repeats,1,"JSON decode + typed snapshot")
    triples=rng.integers(-10000,10000,(1000,3,2)).tolist()
    signs=[int(v>0)-int(v<0) for a,b,c in triples for v in [(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])]]
    measure("orientation_1k",lambda:[orient2d(*x) for x in triples],lambda x:require(x==signs),triples,repeats,1,"exact represented integer predicates; integer oracle")
    theta=np.linspace(0,2*np.pi,1000,endpoint=False);ring=np.column_stack([np.cos(theta),np.sin(theta)])
    a=poly("a",ring.tolist())["data"];b=poly("b",(ring+[.5,0]).tolist())["data"]
    expected=Polygon(a["exterior"]).intersection(Polygon(b["exterior"])).area
    measure("overlay_1k",lambda:polygon_overlay(a,b),lambda x:require(abs(x["after"]["area"]-expected)<1e-10),[a,b],repeats,1,"GEOS same-backend comparison; sampled membership validation")
    measure("hull_10k",lambda:convex_hull(data),lambda x:require(abs(x["area"]-reference)<1e-9),data,5,2,"exact containment; SciPy hull area comparator")
    measure("delaunay_10k",lambda:delaunay(data),lambda x:require(abs(x["area"]-reference)<1e-9 and len(x["site_ids"])==10000),data,5,3,"local edge predicates and hull area; not exhaustive")
    vd=cloud("p",xy[:100].tolist())["data"]
    measure("voronoi_100",lambda:voronoi_clipped(vd,[-1,-1,1,1]),lambda x:require(abs(x["area"]-4)<1e-8),vd,5,5,"full bounded partition validation")
    big=rng.uniform(-1,1,(100000,2));bd=cloud("p",big.tolist())["data"];queries=rng.uniform(-1,1,(1000,2)).tolist()
    idx=SpatialIndex(bd);expected=[int(np.argmin(np.sum((big-q)**2,axis=1))) for q in queries]
    measure("kdtree_build_100k",lambda:SpatialIndex(bd),lambda x:require(len(x.ids)==100000 and x.query(queries[0])[0]["site_id"]=="s"+str(expected[0])),bd,5,3,"typed snapshot + index build")
    measure("kdtree_query_1k",lambda:[idx.query(q)[0]["site_id"] for q in queries],lambda x:require(x==["s"+str(i) for i in expected]),{"points":bd,"queries":queries},repeats,2,"warm index; full brute force nearest oracle")
    # 50,000 triangles, indexed rectangular grid; analytic area and edge counts.
    n=159;v=[[i,j,0] for i in range(n) for j in range(n)]
    f=[]
    for i in range(n-1):
        for j in range(n-1):
            a=i*n+j;b=a+n;f.extend([[a,b,b+1],[a,b+1,a+1]])
    m=mesh("grid",v,f)["data"]
    measure("mesh_topology_49928",lambda:mesh_inspect(m),lambda x:require(x["surface_area"]==(n-1)**2 and x["euler_characteristic"]==1 and len(x["boundary_edges"])==4*(n-1)),m,5,5,"indexed open sheet; analytic area and Euler")
    fproject=Project({"project_id":"render-bench","name":"1000 point primitives","space":{"dimension":2},"objects":[cloud("p",xy[:1000].tolist())],"scenes":[{"scene_id":"main","object_ids":["p"]}]})
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/"figure.png"
        def figure():return render(fproject,format="png",out=target,replace=True,width=1600,height=900)
        measure("figure_1600x900",figure,lambda x:require(x["sha256"]==hashlib.sha256(target.read_bytes()).hexdigest()),{"project_sha256":fproject.sha256},repeats,3,"warm CPU rendering plus disk write")
    return {"suite":"medium","platform":platform.platform(),"python":platform.python_version(),"processor":platform.processor(),"logical_cpus":psutil.cpu_count(),"memory_bytes":psutil.virtual_memory().total,"versions":versions(),"thread_environment":{k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")},"cases":cases,"claim":"Observed host timings only; sampled RSS, not guaranteed maximum; targets are reference-machine goals; no comparative speedup claim."}
