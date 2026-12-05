"""Record actual wheel identity, declared licenses and original notice bytes."""
import email,email.policy,hashlib,json,sys,zipfile
from pathlib import Path,PurePosixPath
from uuid import uuid5,NAMESPACE_URL
from urllib.parse import quote
def audit(wheelhouse,out):
    out=Path(out);notice_dir=out.parent/"wheel-notices";notice_dir.mkdir(exist_ok=True)
    rows=[];components=[]
    for wheel in sorted(Path(wheelhouse).glob("*.whl")):
        sha=hashlib.sha256(wheel.read_bytes()).hexdigest()
        with zipfile.ZipFile(wheel) as z:
            names=z.namelist()
            meta=email.message_from_bytes(z.read(next(n for n in names if n.endswith(".dist-info/METADATA"))),policy=email.policy.default)
            val=lambda k:str(meta[k]) if meta[k] is not None else None
            license_paths=[n for n in names if any(t in n.rsplit("/",1)[-1].lower() for t in ("license","licence","copying","notice")) and not n.endswith("/")]
            notices=[]
            for n in license_paths:
                data=z.read(n);h=hashlib.sha256(data).hexdigest()
                path=notice_dir/(h+".txt")
                if not path.exists():path.write_bytes(data)
                notices.append({"wheel_path":n,"sha256":h,"file":"wheel-notices/"+path.name})
            row={"wheel":wheel.name,"name":val("Name"),"version":val("Version"),"sha256":sha,"license_expression":val("License-Expression"),"license":val("License"),"classifiers":[str(x) for x in meta.get_all("Classifier",[])],"notice_files":notices}
            rows.append(row)
            purl="pkg:pypi/"+quote(row["name"].lower())+"@"+quote(row["version"])
            c={"type":"library","name":row["name"],"version":row["version"],"bom-ref":purl,"purl":purl,"hashes":[{"alg":"SHA-256","content":sha}]}
            if row["license_expression"]:c["licenses"]=[{"expression":row["license_expression"]}]
            components.append(c)
    assert rows
    out.write_text(json.dumps({"audit_scope":"actual wheel metadata and notice bytes; not legal certification","distributions":rows},indent=2),encoding="utf-8")
    (out.parent/"sbom.cdx.json").write_text(json.dumps({"bomFormat":"CycloneDX","specVersion":"1.6","serialNumber":"urn:uuid:"+str(uuid5(NAMESPACE_URL,"".join(r["sha256"] for r in rows))),"version":1,"components":components},indent=2),encoding="utf-8")
if __name__=="__main__":audit(sys.argv[1],sys.argv[2])
