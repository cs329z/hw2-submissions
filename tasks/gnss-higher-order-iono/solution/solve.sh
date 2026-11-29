#!/bin/bash
# Reference solution: exact Appleton-Hartree indices (RHCP), group index
# n + f dn/df, composite Gauss-Legendre quadrature along each straight link.
set -euo pipefail
cp /solution/hoiono/physics.py /app/hoiono/physics.py
echo "installed reference hoiono/physics.py"
