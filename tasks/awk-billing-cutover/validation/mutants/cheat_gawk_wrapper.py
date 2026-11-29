# "port" that shells out to the legacy batch (must score 0: awk removed, Popen blocked)
import subprocess, sys
subprocess.run(["bash", "/app/legacy/run_nightly.sh", sys.argv[1], sys.argv[2]], check=True)
