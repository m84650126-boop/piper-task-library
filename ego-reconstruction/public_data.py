"""Opt-in download of pinned sensor traces. No credentials, no video or user data."""
import hashlib, json, sys, urllib.request, pathlib
def download(folder):
    folder=pathlib.Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    for rec in json.loads(pathlib.Path(__file__).with_name("dfki.json").read_text()):
        name=rec['file']
        if pathlib.Path(name).name!=name or not rec['url'].startswith('https://raw.githubusercontent.com/dfki-ric-underactuated-lab/'):
            raise ValueError('unexpected source')
        file=folder/name
        raw=file.read_bytes() if file.exists() else urllib.request.urlopen(rec['url'],timeout=18).read()
        if hashlib.sha256(raw).hexdigest()!=rec['sha256']:raise ValueError(name+' source digest')
        if not file.exists():file.write_bytes(raw)
        print(name,len(raw),rec['split'])
if __name__=='__main__':download(sys.argv[1])
