"""Resolve binary dependencies in the actual target interpreter; emit wheel hashes."""
import argparse,email,hashlib,platform,subprocess,sys,tomllib,zipfile
from pathlib import Path
from packaging.utils import canonicalize_name

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--wheelhouse",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    spec=tomllib.loads((ROOT/"pyproject.toml").read_text())
    project=spec["project"]
    tag=f"{platform.system().lower()}-{sys.version_info.major}.{sys.version_info.minor}"
    for group,reqs in (("core",project["dependencies"]),("studio",project["dependencies"]+project["optional-dependencies"]["studio"]),("test",project["dependencies"]+project["optional-dependencies"]["studio"]+project["optional-dependencies"]["test"]+spec["build-system"]["requires"])):
        dest=args.wheelhouse/group
        dest.mkdir(parents=True,exist_ok=False)
        subprocess.run([sys.executable,"-m","pip","download","--only-binary=:all:","--dest",str(dest),*reqs],check=True)
        records={}
        for wheel in sorted(dest.glob("*.whl")):
            with zipfile.ZipFile(wheel) as z:
                metadata=email.message_from_bytes(z.read(next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))))
            name=canonicalize_name(metadata["Name"])
            if name in records:raise RuntimeError("duplicate wheel distribution "+name)
            records[name]=(metadata["Version"],hashlib.sha256(wheel.read_bytes()).hexdigest())
        if not records:raise RuntimeError("empty lock")
        name=f"{group}-{tag}.txt"
        body="".join(f"{n}=={v} --hash=sha256:{h}\n" for n,(v,h) in sorted(records.items()))
        (args.out/name).write_text(body,encoding="utf-8")
        print(f"LOCK_BEGIN {name}\n{body}LOCK_END",flush=True)
if __name__=="__main__":main()
