"""Standard-library installer. Offline mode has no package-index fallback."""
import argparse,hashlib,os,platform,subprocess,sys,venv
from pathlib import Path
from prepare_wheelhouse import tag,ROOT,call
def main():
    p=argparse.ArgumentParser();p.add_argument("--offline",action="store_true");p.add_argument("--core",action="store_true");p.add_argument("--venv",type=Path,default=ROOT/".venv");p.add_argument("--wheelhouse",type=Path,default=ROOT/"wheelhouse")
    a=p.parse_args();suffix=tag();group="core" if a.core else "studio";wheelhouse=a.wheelhouse.resolve()
    if not a.offline:call([sys.executable,ROOT/"scripts/prepare_wheelhouse.py","--out",wheelhouse,"--group",group])
    manifest=(wheelhouse/"project-wheel.sha256").read_text(encoding="ascii").strip().split()
    if len(manifest)!=2 or Path(manifest[1]).name!=manifest[1] or not manifest[1].startswith("aethergeometry-") or not manifest[1].endswith(".whl"):raise SystemExit("invalid project wheel manifest")
    wheel=wheelhouse/manifest[1]
    if hashlib.sha256(wheel.read_bytes()).hexdigest()!=manifest[0]:raise SystemExit("project wheel hash mismatch")
    venv.EnvBuilder(with_pip=True).create(a.venv)
    py=a.venv/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    lock=ROOT/"requirements-lock"/f"{group}-{suffix}.txt"
    call([py,"-m","pip","--disable-pip-version-check","install","--no-index","--find-links",wheelhouse,"--require-hashes","-r",lock])
    call([py,"-m","pip","--disable-pip-version-check","install","--no-index","--no-deps",wheel])
    call([py,"-m","pip","check"])
    call([py,"-m","aethergeometry","doctor"])
if __name__=="__main__":main()
