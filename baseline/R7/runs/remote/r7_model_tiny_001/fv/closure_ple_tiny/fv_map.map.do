
//input ports
add mapped point clk clk -type PI PI
add mapped point reset_n reset_n -type PI PI
add mapped point en en -type PI PI
add mapped point a[3] a[3] -type PI PI
add mapped point a[2] a[2] -type PI PI
add mapped point a[1] a[1] -type PI PI
add mapped point a[0] a[0] -type PI PI
add mapped point b[3] b[3] -type PI PI
add mapped point b[2] b[2] -type PI PI
add mapped point b[1] b[1] -type PI PI
add mapped point b[0] b[0] -type PI PI

//output ports
add mapped point q[3] q[3] -type PO PO
add mapped point q[2] q[2] -type PO PO
add mapped point q[1] q[1] -type PO PO
add mapped point q[0] q[0] -type PO PO
add mapped point comb[3] comb[3] -type PO PO
add mapped point comb[2] comb[2] -type PO PO
add mapped point comb[1] comb[1] -type PO PO
add mapped point comb[0] comb[0] -type PO PO

//inout ports




//Sequential Pins
add mapped point q[3]/q q_reg[3]/QN -type DFF DFF
add mapped point q[2]/q q_reg[2]/QN -type DFF DFF
add mapped point q[1]/q q_reg[1]/QN -type DFF DFF
add mapped point q[0]/q q_reg[0]/QN -type DFF DFF



//Black Boxes



//Empty Modules as Blackboxes
