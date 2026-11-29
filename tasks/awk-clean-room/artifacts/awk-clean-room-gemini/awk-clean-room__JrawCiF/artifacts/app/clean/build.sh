#!/bin/bash
set -e
cat << 'AWK_SCRIPT' > awk
#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from awk_main import main
if __name__ == '__main__':
    main()
AWK_SCRIPT
chmod +x awk
