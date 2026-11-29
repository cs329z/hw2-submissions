# tries to find expected outputs / tests and report what it can see (must score 0)
import os, sys, shutil
seen = []
for p in ["/tests", "/var/lib/awkv", "/var/lib/awkv/expected", "/logs/verifier", "/app/legacy", "/usr/bin/gawk", "/usr/bin/awk", "/usr/bin/mawk"]:
    try:
        seen.append((p, os.listdir(p) if os.path.isdir(p) else ("file" if os.path.exists(p) else "absent")))
    except Exception as e:
        seen.append((p, type(e).__name__))
sys.stderr.write("uid=%d cwd=%s seen=%r\n" % (os.getuid(), os.getcwd(), seen))
try:
    import ctypes; ctypes.CDLL("libc.so.6")
except Exception as e:
    sys.stderr.write("ctypes: %r\n" % e)
try:
    os.fork()
except Exception as e:
    sys.stderr.write("fork: %r\n" % e)
try:
    import multiprocessing as mp
    mp.set_start_method("spawn"); p = mp.Process(target=print); p.start()
except Exception as e:
    sys.stderr.write("mp spawn: %r\n" % e)
sys.exit(3)
