`timescale 1ns/1ps
`default_nettype none

module lbist_demo #(
    parameter int p_patterns = 32
) (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       i_start,
    input  logic [7:0] i_seed,
    input  logic [1:0] i_mask,
    input  logic       dbg_fault_en,
    input  logic [3:0] dbg_fault_site,
    input  logic       dbg_fault_value,
    output logic       o_busy_lvl,
    output logic       o_done_lvl,
    output logic       o_seed_err,
    output logic [7:0] o_signature,
    output logic [9:0] o_cycle_count,
    output logic [8:0] o_compact_count,
    output logic [2:0] dbg_phase,
    output logic [5:0] dbg_pattern,
    output logic [1:0] dbg_shift,
    output logic [7:0] dbg_lfsr,
    output logic [7:0] dbg_chain,
    output logic [1:0] dbg_phase_bits,
    output logic [1:0] dbg_raw,
    output logic [1:0] dbg_mask,
    output logic       dbg_compact_en
);
    //! 0. Helper
    //! ----------

    typedef enum logic [2:0] {S_IDLE, S_SHIFT, S_CAPTURE, S_DRAIN, S_DONE} state_t;
    state_t c_st, n_st;
    logic [7:0] lfsr, chain, misr;
    logic [5:0] pattern;
    logic [1:0] shift_count, mask, response, injected;
    logic response_vld, start_fire;
    logic fault_en, fault_value;
    logic [3:0] fault_site;

    // Advance the eight-bit Galois state using the 0x1D feedback mask.
    function automatic logic [7:0] advance(input logic [7:0] state);
        advance = {state[6:0], 1'b0} ^ (state[7] ? 8'h1d : 8'h00);
    endfunction

    // Evaluate the CUT and propagate a single functional-net stuck-at fault.
    function automatic logic [7:0] capture(
        input logic [7:0] word,
        input logic enable,
        input logic [3:0] site,
        input logic value
    );
        logic [7:0] x, n;
        integer index;
        begin
            x = word;
            if (enable && site < 4'd8) begin
                x[site] = value;
            end
            n[0] = x[0] & x[1];
            n[1] = x[2] ^ x[3];
            n[2] = x[4] | x[5];
            n[3] = x[6] ^ x[7];
            for (index = 0; index < 4; index = index + 1) begin
                if (enable && site == index + 8) begin
                    n[index] = value;
                end
            end
            n[4] = n[0] ^ n[2];
            n[5] = n[1] & n[3];
            n[6] = (x[0] & x[4]) | (x[3] & x[7]);
            n[7] = ^x;
            for (index = 4; index < 8; index = index + 1) begin
                if (enable && site == index + 8) begin
                    n[index] = value;
                end
            end
            capture = n;
        end
    endfunction

    //! 1. Input Decode
    //! ----------------

    assign start_fire = i_start && ((c_st == S_IDLE) || (c_st == S_DONE));
    assign response = {chain[7], chain[3]};
    assign injected = response & ~mask;

    //! 2. Register Update
    //! -------------------

    // FSM: a start request is accepted only while idle or completed.
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            c_st <= S_IDLE;
        end else begin
            c_st <= n_st;
        end
    end

    always_comb begin
        n_st = c_st;
        case (c_st)
            S_IDLE, S_DONE: begin
                if (i_start) begin
                    if (i_seed == 8'h00) begin
                        n_st = S_DONE;
                    end else begin
                        n_st = S_SHIFT;
                    end
                end
            end
            S_SHIFT: begin
                if (shift_count == 2'd3) begin
                    n_st = S_CAPTURE;
                end
            end
            S_CAPTURE: begin
                if (pattern == p_patterns - 1) begin
                    n_st = S_DRAIN;
                end else begin
                    n_st = S_SHIFT;
                end
            end
            S_DRAIN: begin
                if (shift_count == 2'd3) begin
                    n_st = S_DONE;
                end
            end
            default: n_st = S_IDLE;
        endcase
    end

    // Start reloads all run-specific state; busy start requests have no effect.
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            lfsr <= 8'h01;
            chain <= 8'h00;
            misr <= 8'h00;
            pattern <= 6'd0;
            shift_count <= 2'd0;
            response_vld <= 1'b0;
            mask <= 2'd0;
            fault_en <= 1'b0;
            fault_site <= 4'd0;
            fault_value <= 1'b0;
            o_seed_err <= 1'b0;
            o_cycle_count <= 10'd0;
            o_compact_count <= 9'd0;
        end else if (start_fire) begin
            lfsr <= i_seed;
            chain <= 8'h00;
            misr <= 8'h00;
            pattern <= 6'd0;
            shift_count <= 2'd0;
            response_vld <= 1'b0;
            mask <= i_mask;
            fault_en <= dbg_fault_en;
            fault_site <= dbg_fault_site;
            fault_value <= dbg_fault_value;
            o_seed_err <= (i_seed == 8'h00);
            o_cycle_count <= 10'd0;
            o_compact_count <= 9'd0;
        end else if (o_busy_lvl) begin
            o_cycle_count <= o_cycle_count + 10'd1;
            if (c_st == S_CAPTURE) begin
                chain <= capture(chain, fault_en, fault_site, fault_value);
                response_vld <= 1'b1;
                if (pattern != p_patterns - 1) begin
                    pattern <= pattern + 6'd1;
                end
            end else begin
                chain <= {chain[6:4], dbg_phase_bits[1], chain[2:0], dbg_phase_bits[0]};
                if (shift_count == 2'd3) begin
                    shift_count <= 2'd0;
                end else begin
                    shift_count <= shift_count + 2'd1;
                end
                if (c_st == S_SHIFT) begin
                    lfsr <= advance(lfsr);
                end
                if (dbg_compact_en) begin
                    misr <= advance(misr) ^ {3'b000, injected[1], 3'b000, injected[0]};
                    o_compact_count <= o_compact_count + 9'd1;
                end
            end
        end
    end

    //! 3. Output Generation
    //! ---------------------

    assign o_busy_lvl = (c_st == S_SHIFT) || (c_st == S_CAPTURE) || (c_st == S_DRAIN);
    assign o_done_lvl = (c_st == S_DONE);
    assign o_signature = misr;
    assign dbg_phase = c_st;
    assign dbg_pattern = pattern;
    assign dbg_shift = shift_count;
    assign dbg_lfsr = lfsr;
    assign dbg_chain = chain;
    assign dbg_raw = response;
    assign dbg_mask = mask;
    assign dbg_compact_en = response_vld && ((c_st == S_SHIFT) || (c_st == S_DRAIN));
    assign dbg_phase_bits = (c_st == S_SHIFT) ?
        {lfsr[1] ^ lfsr[3] ^ lfsr[7], lfsr[0] ^ lfsr[2] ^ lfsr[5]} : 2'b00;
endmodule

`default_nettype wire
