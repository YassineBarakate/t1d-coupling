"""Independent content snapshots. Never writes into the paths being surveyed."""
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = Path(os.environ.get("T1D_EXTENDED_HISTORICAL_ROOT", str(ROOT.parent))).resolve()
HIST = PROJECT / "T1D_V5_FINAL"
LOCAL = ("outputs", "work", "T1D_V5", "T1D_V5_G2", "T1D_V5_G2_LIVRAISON_AUDIT",
         "T1D_V5_G3", "T1D_V5_G4", "T1D_SCIENTIFIC_FINAL_F1", "T1D_V5_FINAL", "T1D_V5_FINAL_OPTIMIZED", "T1D_V4_V5_CONTROLLED_TRAINING_AUDIT")

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2)+"\n",encoding="utf8")
    tmp.replace(path)

def inventory():
    sources = [(PROJECT/name, name) for name in LOCAL]
    early = PROJECT.parents[1] / "2026-11-15/codex-i-want-you-to-implement"
    sources.append((early,"Early_T1D"))
    files, dirs, links = {}, [], {}
    for start,label in sources:
        assert start.is_dir(),start
        for base, children, leaves in os.walk(start):
            parent = Path(base)
            key = lambda p: label+"/"+p.relative_to(start).as_posix()
            dirs.append(key(parent))
            for name in children.copy()+leaves:
                path = parent/name
                if path.is_symlink() or path.is_junction():
                    links[key(path)] = os.readlink(path)
                    if name in children:
                        children.remove(name)
                elif name in leaves:
                    files[key(path)] = path
    for path in PROJECT.iterdir():
        if path.is_file():
            files[path.name] = path
    for path in (Path.home()/"Downloads").iterdir():
        if path.is_file() and any(token in path.name.upper() for token in ("T1D","MANCHESTERCSCOORDINATEDDIABETESSTUDY")):
            files["Downloads/"+path.name] = path
    for path in (Path.home()/".codex/attachments").glob("*/Pasted text.txt"):
        if "T1D" in path.read_text(encoding="utf-8-sig",errors="replace")[:1200].upper():
            files["Attachments/"+path.parent.name+"/"+path.name] = path
    # The Downloads and attachment directories are exchange locations, not historical projects.
    # Protect every original captured there and keep independently supplied later evidence separate.
    baseline=ROOT/"protection/external_scope.json"
    external=lambda k:k.startswith(("Downloads/","Attachments/"))
    if baseline.exists():
        known=set(json.loads(baseline.read_bytes()))
        files={k:v for k,v in files.items() if not external(k) or k in known}
    else:
        save(baseline,sorted(k for k in files if external(k)))
    return files, sorted(dirs), links

def file_record(item):
    key, path = item
    a = path.stat()
    digest = sha(path)
    b = path.stat()
    assert (a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),path
    return key,dict(bytes=a.st_size,sha256=digest)

def snapshot(label):
    folder = ROOT/"protection"
    dest = folder/(label+".json")
    if label=="before" and dest.exists():
        assert (folder/"before_receipt.json").is_file()
        return
    files, dirs, links = inventory()
    print("Files:",len(files),flush=True)
    values = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,(key,record) in enumerate(pool.map(file_record,sorted(files.items())),1):
            values[key]=record
            if i%12000==0:
                print(label,i,flush=True)
    files2,dirs2,links2=inventory()
    assert set(files)==set(files2) and dirs==dirs2 and links==links2
    data=dict(files=values,directories=dirs,links=links)
    save(dest,data)
    result=dict(status="CAPTURED",utc=datetime.now(timezone.utc).isoformat(),files=len(values),
                bytes=sum(r["bytes"] for r in values.values()),digest=sha(dest),directories=len(dirs),
                historical_roots=list(LOCAL)+["Early_T1D","Downloads/T1D* et Manchester*","Attachments/mandats T1D"])
    if label=="after":
        orig=folder/"before.json"
        old=json.loads(orig.read_bytes())
        a,b=old["files"],values
        result.update(before_digest=sha(orig),changed=sorted(k for k in a.keys() & b.keys() if a[k]!=b[k]),
                      added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()),
                      directories_identical=old["directories"]==dirs,links_identical=old["links"]==links)
        result["status"]="PASS" if data==old else "INCIDENT"
        save(ROOT/"RAPPORT_PROTECTION.json",result)
    save(folder/(label+"_receipt.json"),result)
    print(result,flush=True)
    assert result["status"]!="INCIDENT"

if __name__=="__main__":
    assert sys.argv[1] in ("before","after")
    snapshot(sys.argv[1])
