`timescale 1ns/1ps
`default_nettype none

module march_cminus (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       i_start,
    input  logic [7:0] i_read_data,
    input  logic       i_read_vld,
    output logic       o_read_en,
    output logic       o_write_en,
    output logic [3:0] o_address,
    output logic [7:0] o_write_data,
    output logic       o_busy_lvl,
    output logic       o_done_lvl,
    output logic       o_fail_sty,
    output logic [7:0] o_op_count,
    output logic [6:0] o_compare_count,
    output logic [3:0] o_first_address,
    output logic [7:0] o_first_expected,
    output logic [7:0] o_first_actual,
    output logic [2:0] o_first_element,
    output logic [2:0] dbg_element,
    output logic       dbg_step,
    output logic [1:0] dbg_action,
    output logic [7:0] dbg_expected,
    output logic       dbg_compare,
    output logic       dbg_mismatch
);
    //! 0. Helper
    //! ----------

    typedef enum logic [1:0] {S_IDLE, S_ISSUE, S_CHECK, S_DONE} state_t;
    state_t c_st, n_st;
    logic [2:0] element;
    logic step;
    logic [3:0] address;
    logic is_read, descending, last_step, last_address, final_operation;
    logic [7:0] data;
    logic start_fire, finish_fire;

    //! 1. Input Decode
    //! ----------------

    // Decode the six March elements while preserving the current read context.
    always_comb begin
        is_read = 1'b0;
        data = 8'h00;
        case (element)
            3'd0: begin
                is_read = 1'b0;
                data = 8'h00;
            end
            3'd1, 3'd3: begin
                is_read = !step;
                data = step ? 8'hff : 8'h00;
            end
            3'd2, 3'd4: begin
                is_read = !step;
                data = step ? 8'h00 : 8'hff;
            end
            3'd5: begin
                is_read = 1'b1;
                data = 8'h00;
            end
            default: begin
                is_read = 1'b0;
                data = 8'h00;
            end
        endcase
    end

    assign descending = (element == 3'd3) || (element == 3'd4) || (element == 3'd5);
    assign last_step = (element == 3'd0) || (element == 3'd5) || step;
    assign last_address = descending ? (address == 4'd0) : (address == 4'd15);
    assign final_operation = (element == 3'd5) && last_address;
    assign start_fire = i_start && ((c_st == S_IDLE) || (c_st == S_DONE));
    assign finish_fire = ((c_st == S_ISSUE) && !is_read) || (c_st == S_CHECK);

    //! 2. Register Update
    //! -------------------

    // FSM: every synchronous read gets a separate comparison edge.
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
                    n_st = S_ISSUE;
                end
            end
            S_ISSUE: begin
                if (is_read) begin
                    n_st = S_CHECK;
                end
            end
            S_CHECK: begin
                if (final_operation) begin
                    n_st = S_DONE;
                end else begin
                    n_st = S_ISSUE;
                end
            end
            default: n_st = S_IDLE;
        endcase
    end

    // Advance the address only after all operations at that address complete.
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            element <= 3'd0;
            step <= 1'b0;
            address <= 4'd0;
            o_fail_sty <= 1'b0;
            o_op_count <= 8'd0;
            o_compare_count <= 7'd0;
            o_first_address <= 4'd0;
            o_first_expected <= 8'd0;
            o_first_actual <= 8'd0;
            o_first_element <= 3'd0;
        end else if (start_fire) begin
            element <= 3'd0;
            step <= 1'b0;
            address <= 4'd0;
            o_fail_sty <= 1'b0;
            o_op_count <= 8'd0;
            o_compare_count <= 7'd0;
            o_first_address <= 4'd0;
            o_first_expected <= 8'd0;
            o_first_actual <= 8'd0;
            o_first_element <= 3'd0;
        end else begin
            if (c_st == S_ISSUE) begin
                o_op_count <= o_op_count + 8'd1;
            end
            if (c_st == S_CHECK) begin
                o_compare_count <= o_compare_count + 7'd1;
                if (dbg_mismatch) begin
                    o_fail_sty <= 1'b1;
                    if (!o_fail_sty) begin
                        o_first_address <= address;
                        o_first_expected <= data;
                        o_first_actual <= i_read_data;
                        o_first_element <= element;
                    end
                end
            end
            if (finish_fire && !final_operation) begin
                if (!last_step) begin
                    step <= 1'b1;
                end else begin
                    step <= 1'b0;
                    if (!last_address) begin
                        address <= descending ? address - 4'd1 : address + 4'd1;
                    end else begin
                        element <= element + 3'd1;
                        address <= ((element == 3'd2) || (element == 3'd3) || (element == 3'd4)) ? 4'd15 : 4'd0;
                    end
                end
            end
        end
    end

    //! 3. Output Generation
    //! ---------------------

    assign o_read_en = (c_st == S_ISSUE) && is_read;
    assign o_write_en = (c_st == S_ISSUE) && !is_read;
    assign o_address = address;
    assign o_write_data = data;
    assign o_busy_lvl = (c_st == S_ISSUE) || (c_st == S_CHECK);
    assign o_done_lvl = (c_st == S_DONE);
    assign dbg_element = element;
    assign dbg_step = step;
    assign dbg_action = (c_st == S_CHECK) ? 2'd2 : ((c_st == S_ISSUE) ? {1'b0, is_read} : 2'd3);
    assign dbg_expected = data;
    assign dbg_compare = (c_st == S_CHECK);
    assign dbg_mismatch = dbg_compare && (!i_read_vld || (i_read_data != data));
endmodule

`default_nettype wire
