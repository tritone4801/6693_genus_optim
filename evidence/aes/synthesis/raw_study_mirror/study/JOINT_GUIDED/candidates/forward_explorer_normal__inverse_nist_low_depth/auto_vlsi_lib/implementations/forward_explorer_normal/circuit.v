// Utsav Banerjee, AES S-Box Explorer. MIT; see retained LICENSE.
module GF_2_2_INV_Norm (q, a);

    input   [1:0]   a;

    output  [1:0]   q;

    assign q[1] = a[0];
    assign q[0] = a[1];

endmodule
module GF_2_2_MUL_Norm (q, a, b);

    input   [1:0]   a, b;

    output  [1:0]   q;

    wire    t;

    assign t = (a[1] ^ a[0]) & (b[1] ^ b[0]);

    assign q[1] = t ^ (a[1] & b[1]);
    assign q[0] = t ^ (a[0] & b[0]);

endmodule
module GF_2_2_SQR_SCLw_Norm (q, a);

    input   [1:0]   a;
    
    output  [1:0]   q;

    assign q[1] = a[1] ^ a[0];
    assign q[0] = a[0];

endmodule
module GF_2_4_INV_Nw_NormNorm (q, a);

    input   [3:0]   a;

    output  [3:0]   q;

    wire    [1:0]   t, t0, t1, t2, q1, q0;

    assign t = a[3:2] ^ a[1:0];

    GF_2_2_MUL_Norm u_mul_0 (.q(t0), .a(a[3:2]), .b(a[1:0]));

    GF_2_2_SQR_SCLw_Norm u_sqr_scl (.q(t1), .a(t));

    GF_2_2_INV_Norm u_inv (.q(t2), .a(t0 ^ t1));

    GF_2_2_MUL_Norm u_mul_1 (.q(q1), .a(t2), .b(a[1:0]));

    GF_2_2_MUL_Norm u_mul_2 (.q(q0), .a(t2), .b(a[3:2]));

    assign q = {q1, q0};

endmodule
module GF_2_2_SCLw_Norm (q, a);

    input   [1:0]   a;
    
    output  [1:0]   q;

    assign q[1] = a[1] ^ a[0];
    assign q[0] = a[1];

endmodule
module GF_2_4_MUL_Nw_NormNorm (q, a, b);

    input   [3:0]   a, b;

    output  [3:0]   q;

    wire    [1:0]   t0, t1, t2, t3;

    GF_2_2_MUL_Norm u_mul_0 (.q(t0), .a(a[1:0]), .b(b[1:0]));
    
    GF_2_2_MUL_Norm u_mul_1 (.q(t1), .a(a[3:2]), .b(b[3:2]));
    
    GF_2_2_MUL_Norm u_mul_2 (.q(t2), .a(a[3:2] ^ a[1:0]), .b(b[3:2] ^ b[1:0]));

    GF_2_2_SCLw_Norm u_scl (.q(t3), .a(t2));

    assign q = {(t3 ^ t1), (t3 ^ t0)};

endmodule
module GF_2_2_SQR_SCLw2_Norm (q, a);

    input   [1:0]   a;
    
    output  [1:0]   q;

    assign q[1] = a[1];
    assign q[0] = a[1] ^ a[0];

endmodule
module GF_2_4_SQR_SCL_N_0_Nw_NormNorm (q, a);

	input	[3:0]	a;

	output	[3:0]	q;

	wire	[1:0]	t00, t01, t10, t11;

	assign t10 = 2'b00;

	GF_2_2_SQR_SCLw2_Norm u_sqr_scl_00 (.q(t00), .a(a[1:0]));

	GF_2_2_SQR_SCLw_Norm u_sqr_scl_11 (.q(t11), .a(a[3:2]));

	GF_2_2_SQR_SCLw2_Norm u_sqr_scl_01 (.q(t01), .a(a[3:2]));

	assign q = {(t10 ^ t11), (t00 ^ t01)};

endmodule
module AES_SBox_GF_2_2_2_PolyNormMixBasis_361 (out, in);

	input [7:0] in;
	output [7:0] out;

	wire [7:0] g_in, g_out;

	wire [3:0] t1, t2, t3, t4, t5, t6, t7;

	// Mapping from GF(2^8) to GF(((2^2)^2)^2)

	assign g_in[7] = in[7] ^ in[6] ^ in[4] ^ in[3] ^ in[2];
	assign g_in[6] = in[3] ^ in[2] ^ in[1];
	assign g_in[5] = in[7] ^ in[5] ^ in[1];
	assign g_in[4] = in[7] ^ in[6] ^ in[4];
	assign g_in[3] = in[5] ^ in[0];
	assign g_in[2] = in[5] ^ in[3] ^ in[0];
	assign g_in[1] = in[2] ^ in[0];
	assign g_in[0] = in[7] ^ in[6] ^ in[2] ^ in[1] ^ in[0];

	// GF(((2^2)^2)^2) Inverter

	assign t1 = g_in[7:4] ^ g_in[3:0];
	GF_2_4_MUL_Nw_NormNorm u_mul_1 (.q(t2), .a(t1), .b(g_in[3:0]));
	GF_2_4_SQR_SCL_N_0_Nw_NormNorm u_sqr_scl (.q(t3), .a(g_in[7:4]));
	assign t4 = t2 ^ t3;
	GF_2_4_INV_Nw_NormNorm u_inv (.q(t5), .a(t4));
	GF_2_4_MUL_Nw_NormNorm u_mul_2 (.q(t6), .a(t5), .b(g_in[7:4]));
	GF_2_4_MUL_Nw_NormNorm u_mul_3 (.q(t7), .a(t5), .b(t1));
	assign g_out = {t6, t7};

	/*****************************************************
	* Inverse Map + Affine Matrix:
	*
	*	1 0 0 0 1 0 1 0 
	*	0 1 1 1 0 0 0 0 
	*	0 0 0 1 0 1 0 1 
	*	0 0 0 1 1 1 0 1 
	*	1 0 1 1 1 0 0 0 
	*	0 0 0 0 0 0 0 1 
	*	0 0 0 0 1 0 1 1 
	*	0 0 0 1 1 0 0 0 
	*****************************************************/

	// Mapping from GF((2^4)^2) to GF(2^8) Combined with Affine Transformation

	assign out[7] = g_out[7] ^ g_out[3] ^ g_out[1];
	assign out[6] = ~( g_out[6] ^ g_out[5] ^ g_out[4] );
	assign out[5] = ~( g_out[4] ^ g_out[2] ^ g_out[0] );
	assign out[4] = g_out[4] ^ g_out[3] ^ g_out[2] ^ g_out[0];
	assign out[3] = g_out[7] ^ g_out[5] ^ g_out[4] ^ g_out[3];
	assign out[2] = g_out[0];
	assign out[1] = ~( g_out[3] ^ g_out[1] ^ g_out[0] );
	assign out[0] = ~( g_out[4] ^ g_out[3] );

endmodule
