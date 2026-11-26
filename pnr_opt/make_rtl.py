#!/usr/bin/env python3
"""Build plain RTL trees for the course (cu-adam) flow.

original/ : secworks AES (vendor/secworks_aes/src/rtl).
winner/   : JOINT_GUIDED trial_0016 RTL = forward S-box -> explorer_normal
            (Banerjee AES_SBox_GF_2_2_2_PolyNormMixBasis_361), inverse S-box ->
            NIST low-depth SLP (aes-sbox-rev-g127-a34-d16-ad4).  The four lookup
            lines in aes_sbox.v / aes_inv_sbox.v are replaced by instances,
            exactly as auto_vlsi/catalog.py plan_materialization does.
en_cr/, nd_nd/, nd_cr/ : the next three S-box pairs by synthesis area in the
            auto_vlsi study (see VARIANTS), built only with --variants; Canright
            needs pyslang (pip install pyslang) for the OpenTitan package projection.
Both trees also get the AES-1 fix in aes_core.v (dv/README.md): init/next are
forwarded to key_mem and the enc/dec blocks only while the core FSM is IDLE, and
next is dropped when init arrives in the same cycle (init has priority in the FSM).
`--unfixed` reproduces the vendor aes_core.v (used for the first P&R sweeps).
Each new S-box module is checked against the original lookup table on all 256
inputs with Icarus Verilog (exhaustive => complete for an 8-bit combinational block).
"""
import re, shutil, subprocess, sys, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:
    import pyslang  # noqa: F401  needed only for the Canright package projection
except ImportError:
    sys.modules["pyslang"] = types.ModuleType("pyslang")
sys.path.insert(0, str(ROOT))
from auto_vlsi.providers import (emit_slp, canright_wrapper, project_canright_package,  # noqa: E402
                                 flatten_canright_matrices)

VENDOR = ROOT / "auto_vlsi/vendor"
SRC = VENDOR / "secworks_aes/src/rtl"
OUT = Path(__file__).resolve().parent / "rtl"
FILES = ["aes_sbox.v", "aes_inv_sbox.v", "aes_key_mem.v", "aes_encipher_block.v",
         "aes_decipher_block.v", "aes_core.v", "aes.v"]
EXPLORER_TOP = "AES_SBox_GF_2_2_2_PolyNormMixBasis_361"


def module_text(path, name):
    m = re.search(r"(?ms)^module %s\b.*?^endmodule" % re.escape(name), path.read_text())
    assert m, name
    return m.group(0)


def explorer_lib():
    fam = VENDOR / "explorer/AES_SBox_GF_2_2_2_PolyNormMixBases/AES_SBox_GF_2_2_2_PolyNormMixBases.v"
    top = module_text(fam, EXPLORER_TOP)
    helpers = (VENDOR / "explorer/aes_sbox_modules.v").read_text()
    wrapper = ("module av_explorer_normal(input wire [7:0] data_i, output wire [7:0] data_o);\n"
               f"{EXPLORER_TOP} leaf(.in(data_i), .out(data_o));\nendmodule\n")
    return ("// Utsav Banerjee, AES S-Box Explorer (MIT, see vendor/explorer/LICENSE)\n"
            + helpers + "\n" + top + "\n" + wrapper)


# name -> (forward S-box, inverse S-box); None = original lookup table.
# Areas: best eligible Genus area in evidence/aes/synthesis (auto_vlsi study, 1 ns).
VARIANTS = {
    "original": (None, None),                           # 2207.72
    "winner": ("explorer_normal", "nist_low_depth"),    # 2053.08 (trial_0016)
    "en_cr": ("explorer_normal", "canright"),           # 2059.16
    "nd_nd": ("nist_low_depth", "nist_low_depth"),      # 2065.34
    "nd_cr": ("nist_low_depth", "canright"),            # 2071.85
}
NIST = {"forward": "aes-sbox-fwd-g128-a34-d16-ad4.slp", "inverse": "aes-sbox-rev-g127-a34-d16-ad4.slp"}


def canright_files():
    if not hasattr(sys.modules["pyslang"], "syntax"):
        sys.exit("Canright variants need pyslang: pip install pyslang")
    up = VENDOR / "opentitan/upstream"
    pkg, _ = project_canright_package(up / "aes_pkg.sv")
    pkg, cpkg = flatten_canright_matrices(pkg, (up / "aes_sbox_canright_pkg.sv").read_bytes())
    return {"ot_aes_pkg.sv": pkg, "ot_canright_pkg.sv": cpkg, "ot_canright.sv": (up / "aes_sbox_canright.sv").read_bytes()}


def provider(direction, family):
    """-> (module name, {file name: bytes}) for one S-box implementation."""
    if family == "explorer_normal" and direction == "forward":
        return "av_explorer_normal", {"av_explorer_normal.v": explorer_lib().encode()}
    if family == "nist_low_depth":
        module = "av_%s_nist_low_depth" % direction
        src, _ = emit_slp(VENDOR / "nist" / NIST[direction], module)
        return module, {module + ".v": src}
    if family == "canright":
        module, wrapper = canright_wrapper(direction)
        return module, {**canright_files(), module + ".sv": wrapper}
    raise ValueError((direction, family))


def replace_sites(text, table, module):
    n = 0
    for hi, lo in ((31, 24), (23, 16), (15, "08"), ("07", "00")):
        old = f"assign new_sboxw[{hi} : {lo}] = {table}[sboxw[{hi} : {lo}]];"
        assert text.count(old) == 1, old
        text = text.replace(old, f"{module} u_byte_{lo}(.data_i(sboxw[{hi} : {lo}]), .data_o(new_sboxw[{hi} : {lo}]));")
        n += 1
    assert n == 4
    return text


def check_leaf(lib_files, module, orig_file, orig_module, workdir):
    tb = workdir / f"tb_{module}.v"
    tb.write_text(f"""module tb;
reg [31:0] w; wire [31:0] a, b; integer v, bad;
{orig_module} ref_i(.sboxw(w), .new_sboxw(a));
wrap dut(.w(w), .o(b));
initial begin bad = 0;
  for (v = 0; v < 256; v = v + 1) begin w = {{4{{v[7:0]}}}}; #1;
    if (a !== b) begin bad = bad + 1; $display("MISMATCH %h %h %h", v[7:0], a[7:0], b[7:0]); end end
  if (bad == 0) $display("LEAF_PASS 256"); else $display("LEAF_FAIL %0d", bad); $finish; end
endmodule
module wrap(input [31:0] w, output [31:0] o);
{module} b0(.data_i(w[7:0]), .data_o(o[7:0]));   {module} b1(.data_i(w[15:8]), .data_o(o[15:8]));
{module} b2(.data_i(w[23:16]), .data_o(o[23:16])); {module} b3(.data_i(w[31:24]), .data_o(o[31:24]));
endmodule
""")
    exe = workdir / f"sim_{module}"
    subprocess.run(["iverilog", "-g2012", "-o", str(exe), str(tb), str(orig_file)] + [str(f) for f in lib_files], check=True)
    out = subprocess.run(["vvp", str(exe)], capture_output=True, text=True, check=True).stdout
    print(module, [l for l in out.splitlines() if l.startswith("LEAF_")])
    assert "LEAF_PASS 256" in out
    exe.unlink(); tb.unlink()


AES1_PATCHES = [  # (exact vendor text, replacement); each must match exactly once
    ("  reg            init_state;\n",
     "  reg            init_state;\n\n"
     "  // AES-1 fix: forward commands only when the core is idle (init has priority).\n"
     "  wire core_idle   = (aes_core_ctrl_reg == CTRL_IDLE);\n"
     "  wire keymem_init = init & core_idle;\n"
     "  wire core_next   = next & core_idle & ~init;\n"),
    ("                     .init(init),\n", "                     .init(keymem_init),\n"),
    ("          enc_next        = next;\n", "          enc_next        = core_next;\n"),
    ("          dec_next        = next;\n", "          dec_next        = core_next;\n"),
]


def fix_aes1(path):
    text = path.read_text()
    for old, new in AES1_PATCHES:
        if text.count(old) != 1:
            sys.exit("AES-1 patch: %r matches %d times in %s" % (old, text.count(old), path))
        text = text.replace(old, new)
    path.write_text(text)


def build(name, unfixed):
    fwd, inv = VARIANTS[name]
    d = OUT / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for f in FILES:
        shutil.copy(SRC / f, d / f)
    lib = {}
    for direction, family, sfile, table, orig_module in (
            ("forward", fwd, "aes_sbox.v", "sbox", "aes_sbox"),
            ("inverse", inv, "aes_inv_sbox.v", "inv_sbox", "aes_inv_sbox")):
        if family is None:
            continue
        module, files = provider(direction, family)
        for fn, raw in files.items():
            assert lib.get(fn, raw) == raw, fn
            lib[fn] = raw
            (d / fn).write_bytes(raw)
        p = d / sfile
        p.write_text(replace_sites(p.read_text(), table, module))
        check_leaf([d / fn for fn in files], module, SRC / sfile, orig_module, OUT)
    if not unfixed:
        fix_aes1(d / "aes_core.v")
    order = list(lib) + FILES
    (d / "filelist.txt").write_text("\n".join(order) + "\n")
    subprocess.run(["iverilog", "-g2012", "-o", "/dev/null", "-s", "aes"] + [str(d / f) for f in order], check=True)
    print(name, "elaborates:", len(order), "files", "(vendor aes_core)" if unfixed else "(AES-1 fixed)")


def main():
    args = sys.argv[1:]
    unfixed = "--unfixed" in args
    names = ["original", "winner"]
    if "--variants" in args:
        v = args[args.index("--variants") + 1]
        names = list(VARIANTS) if v == "all" else v.split(",")
    for n in names:
        build(n, unfixed)


if __name__ == "__main__":
    main()
