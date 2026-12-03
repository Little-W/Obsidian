// The mapped version of this functional design is the Tessent input.
module dft_demo_top (
    input wire clk, rst_n, scan_en,
    input wire [1:0] din,
    output wire [3:0] q
);
    reg [3:0] state;
    wire n_and = state[0] & din[0];
    wire n_or  = state[2] | din[1];
    wire n_xor = state[1] ^ state[3];
    wire n_sel = din[1];
    wire [3:0] next_state;
    assign next_state[0] = n_and ^ state[1];
    assign next_state[1] = n_or & state[0];
    assign next_state[2] = n_xor ^ din[0];
    assign next_state[3] = n_sel ? state[2] : state[1];
    always @(posedge clk or negedge rst_n)
        if (!rst_n) state <= 4'b0000;
        else state <= next_state;
    assign q = state;
    // Preserve or add scan_en at the mapped design interface.
endmodule
