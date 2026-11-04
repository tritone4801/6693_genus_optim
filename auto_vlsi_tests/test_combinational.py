from pathlib import Path
import pytest
from auto_vlsi.common import ContractError
from auto_vlsi.combinational import certify_combinational
from auto_vlsi.contracts import DesignSpec
from auto_vlsi.frontend import ElaboratedDesign


def analyze(tmp_path, body):
    (tmp_path/"leaf.sv").write_text(body)
    return certify_combinational(ElaboratedDesign(tmp_path, DesignSpec("leaf", ("leaf.sv",))))


def test_complete_binary_case_is_stateless_and_scope_is_explicit(tmp_path):
    result = analyze(tmp_path, """module leaf(input [1:0] x, output reg [1:0] y);
always @(x) case(x) 0:y=2; 1:y=3; 2:y=0; 3:y=1; endcase
endmodule""")
    assert result["storage"] == "none_in_supported_binary_subset"
    assert not result["xz_input_equivalence_claim"]


@pytest.mark.parametrize("body", [
    "module leaf(input c,input x,output reg y); always @(posedge c) y<=x; endmodule",
    "module leaf(input x,output reg y); always @* if(x) y=1; endmodule",
    "module leaf(input [1:0] x,output reg y); always @* case(x) 0:y=0; 1:y=1; endcase endmodule",
    "module leaf(input x,output reg y); initial y=0; always @* y=x; endmodule",
    "module leaf(input a,b,output reg y); always @(a) y=a^b; endmodule",
    "module leaf(input a,output reg y); always @* y=y^a; endmodule",
    "module leaf(input x,output y); wire a,b; assign a=b^x; assign b=a; assign y=a; endmodule",
    "module leaf(input x,output reg [1:0] y); always @* y[0]=x; endmodule",
    "module leaf(input x,output y); function f(input a); reg state; begin state=~state; f=state^a; end endfunction assign y=f(x); endmodule",
])
def test_state_latches_cycles_undriven_and_incomplete_sensitivity_are_rejected(tmp_path, body):
    with pytest.raises(ContractError):
        analyze(tmp_path, body)
