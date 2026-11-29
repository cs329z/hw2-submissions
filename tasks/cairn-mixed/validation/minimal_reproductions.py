
import json,sys,tempfile,os
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from cairn import Store,Conflict,Corruption
result={}
with tempfile.TemporaryDirectory() as td:
 s=Store(Path(td)/'db')
 t=s.begin(); t.put('x','A'); t.commit()
 old=s.begin(); old.scan('jobs/','jobs0',0); old.put('summary','empty')
 t=s.begin(); t.put('jobs/new','ready'); t.commit()
 t=s.begin(); t.delete('jobs/new'); t.commit()
 s.compact()
 try: old.commit()
 except Conflict: result['range_conflict_after_compaction']='Conflict'
 else: result['range_conflict_after_compaction']='incorrectly committed'
 s.close()
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'db'; s=Store(path)
 t=s.begin(); t.put('a','value'); t.commit()
 wal=path/'wal.0'; raw=bytearray(wal.read_bytes()); raw[7]^=1
 wal.write_bytes(raw); st=wal.stat(); os.utime(wal,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
 try: s.begin()
 except Corruption: result['changed_wal_checksum']='Corruption'
 else: result['changed_wal_checksum']='incorrectly accepted'
 s.close()
print(json.dumps(result))
