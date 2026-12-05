"""Run public console commands from an unrelated cwd, using the installed wheel."""
import json,os,subprocess,sys,sysconfig,platform,hashlib,importlib.resources,shutil
from pathlib import Path
import aethergeometry
def main():
    root=Path.cwd()
    exe=Path(sysconfig.get_path("scripts"))/("aethergeometry.exe" if os.name=="nt" else "aethergeometry")
    assert exe.is_file()
    assert "site-packages" in str(Path(aethergeometry.__file__).resolve())
    data=importlib.resources.files("aethergeometry")
    for p in ("project","request","result","scene","experiment"):
        assert json.loads(data.joinpath("schemas",p+".json").read_text())["$schema"]
    assert data.joinpath("studio","index.html").is_file()
    def run(*args,code=0):
        proc=subprocess.run([str(exe),*map(str,args)],capture_output=True,text=True,timeout=240)
        assert proc.returncode==code,(args,proc.returncode,proc.stdout,proc.stderr)
        return json.loads(proc.stdout) if proc.stdout else None
    run("doctor");run("list-operations","--json")
    run("new","demo","--template","polygon-hole")
    project="demo/project.geom.json"
    run("validate",project)
    result=run("run",project,"--op","polygon.measure","--input","p","--out","runs/measure.json")
    assert result["output"]["area"]==12
    run("new","overlay","--template","hole-overlay")
    run("run","overlay/project.geom.json","--experiment","hole-overlay","--out","runs/overlay")
    run("export","runs/overlay","--format","npz","--out","geometry.npz")
    run("render",project,"--format","svg","--out","figure.svg")
    run("animate",project,"--fps",30,"--frames",3,"--out","frames","--width",640,"--height",360)
    assert shutil.which("ffmpeg") and shutil.which("ffprobe"),"qualification requires optional video tools"
    run("video",project,"--fps",30,"--frames",3,"--out","demo.mp4","--width",640,"--height",360)
    Path("points.csv").write_text("id,x,y\np,0,0\nq,1,1\n",encoding="utf-8")
    run("import","points.csv","--format","csv","--unit","mm","--out","points.geom.json")
    run("export","points.geom.json","--format","csv","--out","roundtrip.csv")
    run("export",project,"--format","bundle","--out","bundle.zip")
    run("export",project,"--format","neutral","--out","neutral.json")
    run("benchmark","--suite","smoke","--out","benchmark.json")
    print(json.dumps({"platform":platform.platform(),"python":sys.version,"wheel_module":aethergeometry.__file__,"artifacts":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}},indent=2))
if __name__=="__main__":main()
