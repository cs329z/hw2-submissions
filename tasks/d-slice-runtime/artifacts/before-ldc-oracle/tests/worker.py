"""Trusted host adapter, copied beside each isolated evaluation working directory."""
import importlib
import json
from pathlib import Path
import resource
import sys

submission, request_path = sys.argv[1:]
request=json.loads(Path(request_path).read_text())
resource.setrlimit(resource.RLIMIT_CPU,(12,12))
resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
resource.setrlimit(resource.RLIMIT_FSIZE,(8*1024*1024,8*1024*1024))

def audit(event,args):
    if event.startswith(('subprocess.','socket.','ctypes.')) or event in (
        'os.system','os.exec','os.posix_spawn','os.spawn','os.fork','os.forkpty'):
        raise RuntimeError('Embedded runtime cannot use external processes/network/native evaluators')

sys.addaudithook(audit)
sys.dont_write_bytecode=True
sys.path.insert(0,submission)
module=importlib.import_module('runtime')
answers=[]
for n in request['inputs']:
    try:
        result=module.evaluate(request['source'],n)
        if type(result) is not int:raise TypeError('evaluate must return a Python integer')
        answers.append({'value':result})
    except Exception as error:
        answers.append({'error':True,'detail':type(error).__name__+': '+str(error)[:600]})
print(json.dumps(answers))
