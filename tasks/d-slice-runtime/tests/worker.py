"""Trusted host adapter, copied beside each isolated evaluation working directory."""
import importlib
import json
from pathlib import Path
import resource
import sys

submission, request_path = sys.argv[1:]
request=json.loads(Path(request_path).read_text())
resource.setrlimit(resource.RLIMIT_CPU,(30,30))
resource.setrlimit(resource.RLIMIT_AS,(1536*1024*1024,1536*1024*1024))
resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024*1024,64*1024*1024))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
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
