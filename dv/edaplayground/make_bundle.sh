#!/bin/bash
# Rebuild the EDA Playground files from the sources:
#   design.sv     the AES core RTL of one design tree (pnr_opt/rtl/<design>), concatenated
#   testbench.sv  the base UVM testbench (no AXI/LP/DBG/JTAG defines), concatenated
#   aes_ref.c     the C reference model with aes_ref.h inlined (EDA Playground has one C file)
#   ./make_bundle.sh [original|winner]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DV="$HERE/.."
design="${1:-original}"
R="$DV/../pnr_opt/rtl/$design"

{ echo "// AES core RTL ($design S-box design). Concatenated from pnr_opt/rtl/$design."
  while read -r f; do echo; echo "// ===== $f ====="; cat "$R/$f"; done < "$R/filelist.txt"
} > "$HERE/design.sv"

{ echo "// AES UVM testbench, concatenated from dv/tb. C reference model: aes_ref.c (DPI-C)."
  for f in aes_if.sv axi4l_if.sv aes_lp_if.sv aes_tb_pkg.sv aes_sva.sv tb_top.sv; do
    echo; echo "// ===== $f ====="; cat "$DV/tb/$f"
  done
} > "$HERE/testbench.sv"

{ sed -n '1,/#include "aes_ref.h"/p' "$DV/model/aes_ref.c" | grep -v '#include "aes_ref.h"'
  echo "/* ---- aes_ref.h (inlined) ---- */"
  grep -v -E '^#(ifndef|define) *AES_REF_H|^#endif' "$DV/model/aes_ref.h"
  sed -n '/#include "aes_ref.h"/,$p' "$DV/model/aes_ref.c" | tail -n +2
} > "$HERE/aes_ref.c"

for f in design.sv testbench.sv aes_ref.c; do
  n=$(wc -c < "$HERE/$f")
  [ "$n" -lt 100000 ] || echo "warning: $f is $n characters; EDA Playground allows 100,000 per file" >&2
  printf '%-13s %6d characters\n' "$f" "$n"
done
