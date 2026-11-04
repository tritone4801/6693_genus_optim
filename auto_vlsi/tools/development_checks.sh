#!/usr/bin/env bash
set -euo pipefail
auto_vlsi_checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$auto_vlsi_checkout"
export AUTO_VLSI_IVERILOG=/mnt/d/Cadence_projects/6693_genus_optim/R9/work/tooling/iverilog/extracted/usr/bin/iverilog
export AUTO_VLSI_VVP=/mnt/d/Cadence_projects/6693_genus_optim/R9/work/tooling/iverilog/extracted/usr/bin/vvp
export AUTO_VLSI_IVL_ROOT=/mnt/d/Cadence_projects/6693_genus_optim/R9/work/tooling/iverilog/extracted/usr/lib/x86_64-linux-gnu/ivl
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
exec .venv-auto-vlsi-linux/bin/python "$@"
