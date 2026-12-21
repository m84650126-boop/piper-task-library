"""R26 runs alongside the unchanged R25 source tree."""
import sys, os, json, hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
UP=Path(os.getenv("EGO_R25",str(HERE.parent))).resolve()
sys.path.insert(0,str(UP))
def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text(encoding="utf8"))
def dump(p,d):
    def default(x):
        if isinstance(x,Path):return str(x)
        if isinstance(x,np.generic):return x.item()
        return x.tolist()
    Path(p).write_text(json.dumps(d,default=default,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def seal(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def vec(x):return " ".join(format(float(y),".14g") for y in x)
def transform(xyz,R):
    t=np.eye(4);t[:3,3]=xyz;t[:3,:3]=R
    return t
