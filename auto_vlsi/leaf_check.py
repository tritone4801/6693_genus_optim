"""Compile and enumerate actual emitted HDL with four-state comparisons."""
from __future__ import annotations
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess
import time
from .common import ContractError, file_ref, identity, sha256, write_json


@dataclass(frozen=True)
class Icarus:
    executable: str
    vvp: str
    ivl_root: str | None = None

    @classmethod
    def discover(cls):
        exe = os.environ.get("AUTO_VLSI_IVERILOG") or shutil.which("iverilog")
        vvp = os.environ.get("AUTO_VLSI_VVP") or shutil.which("vvp")
        if not exe or not vvp:
            raise ContractError("Icarus/vvp paths must be explicitly resolved")
        return cls(exe, vvp, os.environ.get("AUTO_VLSI_IVL_ROOT"))

    def fingerprint(self):
        refs = [file_ref(self.executable), file_ref(self.vvp)]
        if self.ivl_root:
            refs += [file_ref(p) for p in sorted(Path(self.ivl_root).rglob("*")) if p.is_file()]
        return {"executable": self.executable, "vvp": self.vvp, "ivl_root": self.ivl_root,
                "files": refs, "sha256": identity("auto_vlsi.icarus_distribution.v1", refs)}


def _run(argv, directory, name, timeout):
    start = time.time()
    try:
        result = subprocess.run(argv, cwd=directory, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=timeout)
        data, code = result.stdout, result.returncode
    except subprocess.TimeoutExpired as exc:
        data, code = exc.stdout or b"", None
    path = Path(directory)/(name + ".log")
    path.write_bytes(data)
    return {"argv": argv, "started_utc": start, "ended_utc": time.time(),
            "exit_code": code, "timeout": code is None, "log": file_ref(path)}


def check_byte_hdl(sources, module, expected, directory, compiler, *, deadline=None):
    """A LEAF_CHECK_PASS covers all 256 byte inputs, never full-top C1."""
    from .combinational import certify_combinational
    from .contracts import DesignSpec
    from .frontend import ElaboratedDesign
    sources = [Path(p).resolve() for p in sources]
    if not sources:
        raise ContractError("Actual HDL sources are required")
    source_root = Path(os.path.commonpath([str(p.parent) for p in sources]))
    design = ElaboratedDesign(source_root, DesignSpec(module, tuple(p.relative_to(source_root).as_posix() for p in sources)))
    interface = {p["name"]: (p["direction"], p["width"], p["signed"]) for p in design.ports()}
    if interface != {"data_i": ("in", 8, False), "data_o": ("out", 8, False)}:
        raise ContractError("Actual byte implementation has an unexpected typed interface")
    purity = certify_combinational(design)
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=False)
    if len(expected) != 256 or any(type(v) is not int or not 0 <= v < 256 for v in expected):
        raise ContractError("Complete binary reference table required")
    (root/"expected.hex").write_text("\n".join(f"{v:02x}" for v in expected) + "\n")
    tb = f"""module av_leaf_check;
reg [7:0] input_byte;
wire [7:0] output_byte;
reg [7:0] expected [0:255];
integer n;
{module} dut(.data_i(input_byte), .data_o(output_byte));
initial begin
  $readmemh("expected.hex", expected);
  for (n=0; n<256; n=n+1) begin
    input_byte = n;
    #1;
    if (output_byte !== expected[n]) begin
      $display("AV_LEAF_MISMATCH %0d %02x %02x", n, output_byte, expected[n]);
      $fatal(1, "actual emitted HDL mismatch or unknown output");
    end
    $display("AV_LEAF_VECTOR %0d %02x", n, output_byte);
  end
  $display("AV_LEAF_COMPLETE 256");
  $finish;
end
endmodule
"""
    (root/"tb.sv").write_text(tb)
    before = [file_ref(p) for p in sources]
    args = [compiler.executable]
    if compiler.ivl_root:
        args += ["-B", compiler.ivl_root]
    args += ["-g2012", "-s", "av_leaf_check", "-o", str(root/"sim.vvp")]
    args += [str(p) for p in sources] + [str(root/"tb.sv")]
    remaining = lambda: max(0.01, min(120, deadline-time.time())) if deadline else 120
    compile_run = _run(args, root, "compile", remaining())
    simulation = None
    if compile_run["exit_code"] == 0:
        simulation = _run([compiler.vvp, str(root/"sim.vvp")], root, "simulation", remaining())
    text = (root/"simulation.log").read_text() if simulation else ""
    observed = []
    import re
    for x, y in re.findall(r"(?m)^AV_LEAF_VECTOR ([0-9]+) ([0-9a-fA-F]{2})$", text):
        observed.append((int(x), int(y, 16)))
    good = bool(simulation and simulation["exit_code"] == 0 and
                observed == list(enumerate(expected)) and text.count("AV_LEAF_COMPLETE 256\n") == 1 and
                [file_ref(p) for p in sources] == before)
    receipt = {"schema_version": "auto_vlsi.leaf_check.v1", "status": "LEAF_CHECK_PASS" if good else "LEAF_CHECK_FAIL",
               "scope": "binary byte domain with four-state actual HDL comparison; not full-top C1",
               "sources": before, "compiler": compiler.fingerprint(), "module": module,
               "expected": file_ref(root/"expected.hex"), "testbench": file_ref(root/"tb.sv"),
               "compile": compile_run, "simulation": simulation, "coverage_count": len(observed),
               "unique_inputs": len({x for x, _ in observed}), "all_outputs_known": good,
               "combinational": purity,
               "completed_before_deadline": deadline is None or time.time() <= deadline}
    if not receipt["completed_before_deadline"]:
        receipt["status"] = "LEAF_CHECK_LATE"
    write_json(root/"receipt.json", receipt)
    return receipt
