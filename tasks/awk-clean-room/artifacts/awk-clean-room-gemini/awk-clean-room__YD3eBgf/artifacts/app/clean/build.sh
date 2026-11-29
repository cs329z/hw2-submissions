#!/bin/bash
set -e
cat << 'SH' > awk
#!/usr/bin/env python3
import os, sys
clean_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, clean_dir)
import awk_main
if __name__ == '__main__':
    awk_main.main()
SH
chmod +x awk
