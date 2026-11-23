`timescale 1ns/1ps
`default_nettype none

// Behavioral memory model for simulation; this is not a foundry SRAM macro.
module sync_sram_model (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       i_read_en,
    input  logic       i_write_en,
    input  logic [3:0] i_address,
    input  logic [7:0] i_write_data,
    input  logic [2:0] dbg_fault_type,
    input  logic [3:0] dbg_fault_address,
    input  logic [2:0] dbg_fault_bit,
    output logic [7:0] o_read_data,
    output logic       o_read_vld
);
    logic [7:0] memory [0:15];
    integer index;

    // Apply one stuck-at or transition fault to a write at the selected bit.
    function automatic logic [7:0] faulty_write(
        input logic [7:0] old_data,
        input logic [7:0] new_data,
        input logic [3:0] address
    );
        logic [7:0] value;
        begin
            value = new_data;
            if (address == dbg_fault_address) begin
                case (dbg_fault_type)
                    3'd1: value[dbg_fault_bit] = 1'b0;
                    3'd2: value[dbg_fault_bit] = 1'b1;
                    3'd3: begin
                        if (!old_data[dbg_fault_bit] && new_data[dbg_fault_bit]) begin
                            value[dbg_fault_bit] = 1'b0;
                        end
                    end
                    3'd4: begin
                        if (old_data[dbg_fault_bit] && !new_data[dbg_fault_bit]) begin
                            value[dbg_fault_bit] = 1'b1;
                        end
                    end
                    default: value = new_data;
                endcase
            end
            faulty_write = value;
        end
    endfunction

    // Apply stuck-at behavior at readout without altering transition semantics.
    function automatic logic [7:0] faulty_read(input logic [7:0] value, input logic [3:0] address);
        logic [7:0] result;
        begin
            result = value;
            if (address == dbg_fault_address) begin
                if (dbg_fault_type == 3'd1) begin
                    result[dbg_fault_bit] = 1'b0;
                end else if (dbg_fault_type == 3'd2) begin
                    result[dbg_fault_bit] = 1'b1;
                end
            end
            faulty_read = result;
        end
    endfunction

    // A request is sampled at this edge; its data is available after this edge.
    always_ff @(posedge clk) begin
        if (!rst_n) begin
            o_read_data <= 8'h00;
            o_read_vld <= 1'b0;
            for (index = 0; index < 16; index = index + 1) begin
                memory[index] <= 8'h00;
            end
        end else begin
            o_read_vld <= i_read_en;
            if (i_write_en) begin
                memory[i_address] <= faulty_write(memory[i_address], i_write_data, i_address);
            end
            if (i_read_en) begin
                o_read_data <= faulty_read(memory[i_address], i_address);
            end
        end
    end
endmodule

`default_nettype wire
