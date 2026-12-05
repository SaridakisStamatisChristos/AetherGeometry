"""Record actual wheel identity, declared license and contained notice files."""
import email,hashlib,json,sys,zipfile
from pathlib import Path
rows=[]
for wheel in sorted(Path(sys.argv[1]).glob("*.whl")):
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist()
        meta=email.message_from_bytes(z.read(next(n for n in names if n.endswith(".dist-info/METADATA"))))
        licenses=[n for n in names if any(t in n.rsplit("/",1)[-1].lower() for t in ("license","licence","copying","notice")) and not n.endswith("/")]
        rows.append({"wheel":wheel.name,"name":meta["Name"],"version":meta["Version"],"sha256":hashlib.sha256(wheel.read_bytes()).hexdigest(),"license_expression":meta.get("License-Expression"),"license":meta.get("License"),"classifiers":meta.get_all("Classifier",[]),"notice_files":licenses})
Path(sys.argv[2]).write_text(json.dumps({"audit_scope":"wheel metadata and filenames; not legal certification","distributions":rows},indent=2),encoding="utf-8")
assert rows
