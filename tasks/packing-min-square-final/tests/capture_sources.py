"""Capture final text source before scoring, including missing-plan failures.

No source parsing affects reward. The manifest records exclusions and caps.
"""
import hashlib,json,os,shutil
from pathlib import Path

SUFFIXES={'.py','.sh','.json','.md','.txt','.toml','.yaml','.yml','.c','.cpp','.h','.hpp','.js','.ts','.rs','.jl','.m'}
EXCLUDED_DIRS={'.git','.venv','venv','node_modules','__pycache__','.cache','site-packages'}

def capture(app, destination, temporary=None):
    app=Path(app);destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    entries=[];skipped=[];total=0;count=0
    paths=[]
    for current,dirs,files in os.walk(app,followlinks=False):
        dirs[:]=[d for d in dirs if d not in EXCLUDED_DIRS and not (Path(current)/d).is_symlink()]
        paths.extend((Path(current)/f,'app/'+str((Path(current)/f).relative_to(app))) for f in files)
    if temporary is not None:
        paths.extend((p,'tmp/'+p.name) for p in Path(temporary).glob('*') if p.is_file() and p.suffix in SUFFIXES)
    for source,relative in sorted(paths,key=lambda row:row[1]):
        if source.is_symlink():skipped.append({'path':relative,'reason':'symlink'});continue
        if source.name.startswith('.env') or source.suffix not in SUFFIXES:continue
        try:
            size=source.stat().st_size
            if size>2*1024*1024 or total+size>16*1024*1024 or count>=512:
                skipped.append({'path':relative,'reason':'archive size/file-count cap'});continue
            data=source.read_bytes();data.decode('utf-8')
            target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
            entries.append({'source':str(source),'archived':relative,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});total+=len(data);count+=1
        except (OSError,UnicodeError) as exc:skipped.append({'path':relative,'reason':type(exc).__name__})
    manifest={'files':entries,'skipped':skipped,'bytes':total,'note':'Final text workspace snapshot, not private reasoning or complete edit history. Tool trajectory records earlier commands. Temporary collection covers only top-level text files. Secret-value redaction may change hashes afterward.'}
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2));return manifest
