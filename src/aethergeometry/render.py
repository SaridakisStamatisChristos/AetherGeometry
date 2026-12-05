"""CPU publication renderer. No server dependency or external SVG resources."""
from pathlib import Path
import io
import math
import hashlib
import tempfile
import shutil
import subprocess
import json
import os
import numpy as np
from .contracts import canonical, DomainError
from .project import atomic_write
from .operations import GeometryEngine
from .experiments import request_for
from .constructions import evaluate

def render_bytes(project,scene="main",format="svg",result=None,frame=None,frames=None,width=1600,height=900):
    if format not in ("svg","png"): raise ValueError("supported figure formats: svg/png")
    if type(width) is not int or type(height) is not int or min(width,height)<128 or width*height>16_000_000: raise ValueError("render dimension budget")
    model=project.model
    sc=next((x for x in model.scenes if x["scene_id"]==scene),None)
    if sc is None: raise ValueError("unknown scene")
    if result is None and sc.get("experiment_id"):
        result=GeometryEngine().run(project,request_for(project,sc["experiment_id"]))
    if result is not None and result.revision!=project.revision: raise ValueError("stale render result")
    import matplotlib
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.path import Path as MPath
    from matplotlib.patches import PathPatch, Circle
    from matplotlib.collections import LineCollection
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from shapely.geometry import shape
    from shapely.geometry.polygon import orient
    dark=sc.get("theme")=="dark"
    bg,fg,grid=("#121923","#e6e9ef","#384452") if dark else ("#f8f6f0","#24303a","#d6d9d7")
    orig,derived,accent,invalid=("#b3c2d2","#5eead4","#8ab4f8","#ff9c6e") if dark else ("#44566a","#087f81","#2457b7","#c05223")
    fig=Figure(figsize=(width/100,height/100),dpi=100,facecolor=bg)
    FigureCanvasAgg(fig)
    ax=fig.add_subplot(111,projection="3d" if model.space.dimension==3 else None)
    ax.set_facecolor(bg); ax.tick_params(colors=fg,labelsize=9)
    ax.grid(True,color=grid,alpha=.7)
    ax.set_xlabel("x ["+model.space.unit+"]",color=fg)
    ax.set_ylabel("y ["+model.space.unit+"]",color=fg)
    if model.space.dimension==3: ax.set_zlabel("z ["+model.space.unit+"]",color=fg)
    else: ax.set_aspect("equal",adjustable="box")
    anchors=[]
    def add_points(xy,color=orig,label=None):
        xy=np.asarray(xy,dtype=float)
        if not len(xy): return
        anchors.extend(xy.tolist())
        if xy.shape[1]==2: ax.scatter(xy[:,0],xy[:,1],s=22,c=color,zorder=5,label=label)
        else: ax.scatter(*xy.T,s=12,c=color,label=label)
    def line(xy,color=orig,closed=False,style="-",alpha=1):
        xy=np.asarray(xy,dtype=float)
        if not len(xy): return
        anchors.extend(xy.tolist())
        if closed: xy=np.vstack([xy,xy[0]])
        ax.plot(*xy.T,color=color,linewidth=1.5,linestyle=style,alpha=alpha)
    def polygon(g,color,alpha=.20):
        if g.is_empty: return
        if g.geom_type=="Polygon":
            g=orient(g,sign=1); verts=[];codes=[]
            for ring in [g.exterior,*g.interiors]:
                xy=list(ring.coords);anchors.extend(xy)
                verts.extend(xy);codes.extend([MPath.MOVETO]+[MPath.LINETO]*(len(xy)-2)+[MPath.CLOSEPOLY])
            ax.add_patch(PathPatch(MPath(verts,codes),facecolor=color,edgecolor=color,alpha=alpha,linewidth=1.6))
            for ring in [g.exterior,*g.interiors]: line(list(ring.coords),color)
        elif hasattr(g,"geoms"):
            for c in g.geoms: polygon(c,color,alpha)
        elif g.geom_type=="Point": add_points(list(g.coords),color)
        elif g.geom_type=="LineString": line(list(g.coords),color)
    def draw(kind,data,color=orig):
        if kind=="point": add_points([data["coordinates"]],color)
        elif kind=="point_set": add_points(data["coordinates"],color)
        elif kind=="polyline": line(data["coordinates"],color)
        elif kind=="segment": line([data["a"],data["b"]],color)
        elif kind=="line":
            p=np.array(data["point"]);d=np.array(data["direction"]); d=d/np.linalg.norm(d)
            line([p-3*d,p+3*d],color,style="--")
        elif kind=="circle":
            p=data["center"];r=data["radius"]
            anchors.extend([[p[0]-r,p[1]-r],[p[0]+r,p[1]+r]])
            ax.add_patch(Circle(p,r,fill=False,edgecolor=color,linewidth=1.6))
        elif kind=="polygon":
            from shapely.geometry import Polygon
            g=Polygon(data["exterior"],data.get("holes",[]))
            if g.is_valid: polygon(g,color)
            else:
                for ring in [data["exterior"],*data.get("holes",[])]: line(ring,invalid,closed=True,style="--")
        elif kind=="triangle_mesh":
            v=np.asarray(data["vertices"],dtype=float);f=np.asarray(data["faces"],dtype=int)
            if len(f):
                ax.add_collection3d(Poly3DCollection(v[f],facecolor=color,edgecolor=color,alpha=.12,linewidth=.7))
            add_points(v,color)
    selected=set(sc.get("object_ids",[o.id for o in model.objects]))
    for o in model.objects:
        if o.id in selected: draw(o.kind,o.data)
    for i,state in evaluate(project)["nodes"].items():
        if state["status"]=="ok":
            draw(state["kind"],state["data"],derived)
            if state["kind"]=="point": ax.annotate(i,state["data"]["coordinates"],color=fg,fontsize=9)
    status="input geometry"; label=""
    if result is not None:
        status=result.status+" · "+result.quality
        out=result.output
        reveal=1. if frame is None else (frame+1)/frames
        op=request_for(project,sc["experiment_id"]).op if sc.get("experiment_id") else ""
        if result.status=="ok":
            if "geometry" in out: polygon(shape(out["geometry"]),derived)
            if "circumcenter" in out:
                add_points([out["circumcenter"],out["incenter"]],derived)
                ax.add_patch(Circle(out["circumcenter"],out["circumradius"],fill=False,edgecolor=derived,linestyle="--"))
            if "points" in out and out["points"]: add_points(out["points"],derived)
            if "vertices" in out and "dimension" in out:
                trace=out.get("trace",[])
                if frame is not None and trace:
                    event=trace[min(len(trace)-1,int(reveal*len(trace))-1 if reveal*len(trace)>=1 else 0)]
                    source=next(o for o in model.objects if o.kind=="point_set")
                    lookup=dict(zip(source.data["site_ids"],source.data["coordinates"]))
                    line([lookup[i] for i in event["stack"]],accent)
                    label="Actual hull event: "+event["chain"]+" "+event["event"]
                    if frame==frames-1: line(out["vertices"],derived,closed=out["dimension"]==2)
                else:
                    line(out["vertices"],derived,closed=out["dimension"]==2)
            if "faces" in out and "site_ids" in out:
                xy=dict(zip(out["site_ids"],out["coordinates"]))
                for f in out["faces"][:math.ceil(len(out["faces"])*reveal)]: line([xy[i] for i in f],derived,closed=True)
                if frame is not None: label="Presentation only · final triangulation reveal"
            if "cells" in out:
                from shapely.geometry import Polygon
                colors=("#268c96","#b47738","#5672ac","#7a699b","#578551")
                for c in out["cells"][:math.ceil(len(out["cells"])*reveal)]:
                    color=colors[int(hashlib.sha256(c["site_id"].encode()).hexdigest(),16)%len(colors)]
                    polygon(Polygon(c["vertices"]),color)
                if frame is not None: label="Presentation only · final cell reveal"
            if "neighbors" in out:
                for v in out["neighbors"]: add_points([v["coordinates"]],derived)
            if "segments" in out and "nodes" in out:
                for s in out["segments"]:
                    line([out["nodes"][i]["xyz"] for i in s["nodes"]],derived)
            if "boundary_edges" in out:
                mesh=next(o for o in model.objects if o.kind=="triangle_mesh")
                lookup=dict(zip(mesh.data["vertex_ids"],mesh.data["vertices"]))
                for edge in out["boundary_edges"]: line([lookup[i] for i in edge],invalid,style="--")
                for edge in out["nonmanifold_edges"]: line([lookup[i] for i in edge],"#d83a36")
        if frame is not None and not label: label="Presentation only · static result"
    if anchors:
        xy=np.asarray(anchors)
        if model.space.dimension==3:
            mn=xy.min(axis=0);mx=xy.max(axis=0); center=(mn+mx)/2; radius=max(float(max(mx-mn))/2,.5)*1.1
            ax.set_xlim(center[0]-radius,center[0]+radius); ax.set_ylim(center[1]-radius,center[1]+radius);ax.set_zlim(center[2]-radius,center[2]+radius); ax.set_box_aspect((1,1,1))
        else:
            mn=xy.min(axis=0);mx=xy.max(axis=0); pad=max(float(max(mx-mn))*.12,.1)
            ax.set_xlim(mn[0]-pad,mx[0]+pad);ax.set_ylim(mn[1]-pad,mx[1]+pad)
    if model.space.dimension==2 and "extent" in sc:
        x0,y0,x1,y1=sc["extent"];ax.set_xlim(x0,x1);ax.set_ylim(y0,y1)
    fig.suptitle(model.name,color=fg,fontsize=19,fontweight="semibold",x=.06,ha="left")
    fig.text(.06,.91,status+" | revision "+str(project.revision),color=derived if result and result.status=="ok" else fg,fontsize=10)
    fig.text(.06,.035,label or "Original geometry: graphite · computed geometry: teal · units: "+model.space.unit,color=fg,fontsize=9)
    if result and result.diagnostics: fig.text(.06,.065,"; ".join(result.diagnostics)[:180],color=invalid,fontsize=8)
    fig.subplots_adjust(left=.10,right=.95,top=.86,bottom=.15)
    buf=io.BytesIO()
    with matplotlib.rc_context({"svg.hashsalt":"aethergeometry-v1","text.usetex":False,"svg.fonttype":"none","font.family":"DejaVu Sans"}):
        fig.savefig(buf,format=format,dpi=100,facecolor=bg,metadata={"Date":None,"Creator":"AetherGeometry"} if format=="svg" else {"Software":"AetherGeometry"})
    return buf.getvalue(),result

def render(project,scene="main",format="svg",out=None,replace=False,**kw):
    raw,result=render_bytes(project,scene,format,**kw)
    if out is not None: atomic_write(out,raw,replace)
    return {"sha256":hashlib.sha256(raw).hexdigest(),"size":len(raw),"input_hash":result.input_hash if result else None,"revision":project.revision,"format":format} if out is not None else raw

def animate(project,out,scene="main",fps=30,frames=180,width=1920,height=1080):
    if type(fps) is not int or fps not in (24,30,60) or type(frames) is not int or not 1<=frames<=600:
        raise ValueError("fps must be 24, 30 or 60; frame count 1–600")
    out=Path(out)
    if out.exists(): raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".frames-",dir=out.parent))
    try:
        sc=next(x for x in project.model.scenes if x["scene_id"]==scene)
        result=GeometryEngine().run(project,request_for(project,sc["experiment_id"])) if sc.get("experiment_id") else None
        artifacts=[]
        for i in range(frames):
            raw,_=render_bytes(project,scene,"png",result=result,frame=i,frames=frames,width=width,height=height)
            name="frame_%06d.png"%i
            atomic_write(stage/name,raw)
            artifacts.append({"path":name,"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"frame":i,"timestamp":i/fps})
        manifest={"schema_version":"1.0","scene":scene,"revision":project.revision,"project_hash":project.sha256,
                  "input_hash":result.input_hash if result else None,"fps":fps,"frames":frames,"width":width,"height":height,
                  "semantics":"actual monotone-chain trace" if result and result.output.get("trace") else "presentation-only result reveal",
                  "artifacts":artifacts}
        atomic_write(stage/"manifest.json",canonical(manifest))
        os.rename(stage,out)
        return manifest
    finally:
        if stage.exists(): shutil.rmtree(stage)

def video(project,out,scene="main",fps=30,frames=180,width=1920,height=1080):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists(): raise FileExistsError(out)
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    frames_dir=out.with_suffix(".frames")
    manifest=animate(project,frames_dir,scene,fps,frames,width,height)
    if not ffmpeg or not ffprobe: raise DomainError("ffmpeg/ffprobe unavailable; numbered frames retained","unsupported")
    with tempfile.TemporaryDirectory(prefix=".video-",dir=out.parent) as tmp:
        target=Path(tmp)/"video.mp4"
        cmd=[ffmpeg,"-nostdin","-v","error","-framerate",str(fps),"-i",str(frames_dir/"frame_%06d.png"),"-frames:v",str(frames),"-c:v","libx264","-pix_fmt","yuv420p",str(target)]
        subprocess.run(cmd,check=True,timeout=300)
        probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=width,height,nb_read_frames,duration","-of","json",str(target)],timeout=60))
        stream=probe["streams"][0]
        if (int(stream["nb_read_frames"]),stream["width"],stream["height"])!=(frames,width,height) or abs(float(stream["duration"])-frames/fps)>1/fps:
            raise DomainError("ffprobe verification failure","numerical_failure")
        raw=target.read_bytes()
        manifest.update(video={"sha256":hashlib.sha256(raw).hexdigest(),"probe":stream})
        atomic_write(out,raw)
        atomic_write(out.with_suffix(".manifest.json"),canonical(manifest))
        return manifest
