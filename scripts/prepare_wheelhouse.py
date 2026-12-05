"""Prepare hash-verified target wheelhouse; no external runtime dependencies."""
import argparse,hashlib,os,platform,subprocess,sys,tempfile,venv,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def tag():
    if sys.version_info[:2] not in ((3,11),(3,12)):raise SystemExit("Python 3.11 or 3.12 required")
    if platform.system() not in ("Linux","Windows") or platform.machine().lower() not in ("x86_64","amd64"):
        raise SystemExit("No qualified wheel lock for this OS/architecture")
    return f"{platform.system().lower()}-{sys.version_info.major}.{sys.version_info.minor}"
def call(args,**kw):subprocess.run([str(x) for x in args],check=True,**kw)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--out",type=Path,default=ROOT/"wheelhouse");parser.add_argument("--group",choices=("core","studio","test"),default="studio")
    a=parser.parse_args();dest=a.out.resolve();dest.mkdir(parents=True,exist_ok=True)
    suffix=tag()
    lock=ROOT/"requirements-lock"/f"{a.group}-{suffix}.txt"
    testlock=ROOT/"requirements-lock"/f"test-{suffix}.txt"
    call([sys.executable,"-m","pip","download","--only-binary=:all:","--require-hashes","-r",lock,"--dest",dest])
    with tempfile.TemporaryDirectory(prefix="geometry-build-") as tmp:
        tmp=Path(tmp);venv.EnvBuilder(with_pip=True).create(tmp/"venv")
        py=tmp/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        call([py,"-m","pip","install","--require-hashes","-r",testlock])
        # Copy project to staging; do not mutate a user's source checkout.
        work=tmp/"src";work.mkdir()
        shutil.copytree(ROOT/"src",work/"src")
        for name in ("pyproject.toml","LICENSE","THIRD_PARTY_NOTICES.md"):shutil.copy2(ROOT/name,work)
        env=dict(os.environ,PYTHONPATH=str(work/"src"))
        schemas=work/"src/aethergeometry/schemas";schemas.mkdir(exist_ok=True)
        for kind in ("project","request","result","scene","experiment"):
            target=schemas/(kind+".json")
            if target.exists():target.unlink()
            call([py,"-m","aethergeometry","schema","--kind",kind,"--out",target],env=env,cwd=work)
        call([py,"-m","build","--wheel","--no-isolation","--outdir",tmp/"dist"],cwd=work)
        wheels=list((tmp/"dist").glob("aethergeometry-*.whl"));assert len(wheels)==1
        wheel=wheels[0];target=dest/wheel.name;shutil.copy2(wheel,target)
        (dest/"project-wheel.sha256").write_text(hashlib.sha256(target.read_bytes()).hexdigest()+"  "+target.name+"\n",encoding="ascii")
    print("Prepared",dest,"group",a.group,"target",suffix)
if __name__=="__main__":main()
