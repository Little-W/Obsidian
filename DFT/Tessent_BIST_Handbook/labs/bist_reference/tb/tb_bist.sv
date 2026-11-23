`timescale 1ns/1ps
`default_nettype none

module tb_bist;
    logic clk = 1'b0;
    logic rst_n = 1'b0;
    always #5 clk = ~clk;

    logic lb_start, lb_fault_en, lb_fault_value;
    logic [7:0] lb_seed;
    logic [1:0] lb_mask;
    logic [3:0] lb_fault_site;
    logic lb_busy, lb_done, lb_seed_err, lb_compact_en;
    logic [7:0] lb_signature, lb_lfsr, lb_chain;
    logic [9:0] lb_cycles;
    logic [8:0] lb_compact_count;
    logic [2:0] lb_phase;
    logic [5:0] lb_pattern;
    logic [1:0] lb_shift, lb_phase_bits, lb_raw, lb_active_mask;

    logic mb_start, mb_busy, mb_done, mb_fail, mb_read_en, mb_write_en;
    logic [3:0] mb_address, mb_first_address;
    logic [7:0] mb_write_data, mb_read_data, mb_expected, mb_first_expected, mb_first_actual;
    logic mb_read_vld, mb_step, mb_compare, mb_mismatch;
    logic [2:0] mb_element, mb_first_element;
    logic [1:0] mb_action;
    logic [7:0] mb_ops;
    logic [6:0] mb_compares;
    logic [2:0] mem_fault_type, mem_fault_bit;
    logic [3:0] mem_fault_address;

    integer lb_file, lb_summary, mb_file, mb_summary;
    integer site, value, kind, address, bit_index, run_id;
    string out_dir;

    lbist_demo u_lbist (
        .clk(clk), .rst_n(rst_n), .i_start(lb_start), .i_seed(lb_seed), .i_mask(lb_mask),
        .dbg_fault_en(lb_fault_en), .dbg_fault_site(lb_fault_site), .dbg_fault_value(lb_fault_value),
        .o_busy_lvl(lb_busy), .o_done_lvl(lb_done), .o_seed_err(lb_seed_err),
        .o_signature(lb_signature), .o_cycle_count(lb_cycles), .o_compact_count(lb_compact_count),
        .dbg_phase(lb_phase), .dbg_pattern(lb_pattern), .dbg_shift(lb_shift),
        .dbg_lfsr(lb_lfsr), .dbg_chain(lb_chain), .dbg_phase_bits(lb_phase_bits),
        .dbg_raw(lb_raw), .dbg_mask(lb_active_mask), .dbg_compact_en(lb_compact_en)
    );

    march_cminus u_mbist (
        .clk(clk), .rst_n(rst_n), .i_start(mb_start), .i_read_data(mb_read_data), .i_read_vld(mb_read_vld),
        .o_read_en(mb_read_en), .o_write_en(mb_write_en), .o_address(mb_address), .o_write_data(mb_write_data),
        .o_busy_lvl(mb_busy), .o_done_lvl(mb_done), .o_fail_sty(mb_fail),
        .o_op_count(mb_ops), .o_compare_count(mb_compares), .o_first_address(mb_first_address),
        .o_first_expected(mb_first_expected), .o_first_actual(mb_first_actual),
        .o_first_element(mb_first_element), .dbg_element(mb_element), .dbg_step(mb_step),
        .dbg_action(mb_action), .dbg_expected(mb_expected), .dbg_compare(mb_compare), .dbg_mismatch(mb_mismatch)
    );

    sync_sram_model u_memory (
        .clk(clk), .rst_n(rst_n), .i_read_en(mb_read_en), .i_write_en(mb_write_en),
        .i_address(mb_address), .i_write_data(mb_write_data),
        .dbg_fault_type(mem_fault_type), .dbg_fault_address(mem_fault_address), .dbg_fault_bit(mem_fault_bit),
        .o_read_data(mb_read_data), .o_read_vld(mb_read_vld)
    );

    // Record pre-edge controls and post-edge state for one complete LBIST run.
    task automatic run_lbist(input integer id, input integer seed, input integer fault,
                             input integer stuck, input integer mask, input integer busy_start);
        integer cycle, phase, pattern, shift_count, lfsr, phase_bits, chain, raw, compact, active_mask, misr;
        begin
            @(negedge clk);
            lb_seed = seed;
            lb_mask = mask;
            lb_fault_en = (fault >= 0);
            lb_fault_site = (fault >= 0) ? fault : 0;
            lb_fault_value = stuck;
            lb_start = 1'b1;
            @(posedge clk); #1;
            @(negedge clk);
            lb_start = 1'b0;
            cycle = 0;
            while (lb_busy) begin
                cycle = cycle + 1;
                if (busy_start && cycle == 7) begin
                    lb_start = 1'b1;
                    lb_seed = 8'h77;
                    lb_mask = 2'b11;
                end else begin
                    lb_start = 1'b0;
                end
                phase = lb_phase;
                pattern = lb_pattern;
                shift_count = lb_shift;
                lfsr = lb_lfsr;
                phase_bits = lb_phase_bits;
                chain = lb_chain;
                raw = lb_raw;
                compact = lb_compact_en;
                active_mask = lb_active_mask;
                misr = lb_signature;
                @(posedge clk); #1;
                if ((^{lb_lfsr, lb_chain, lb_signature}) === 1'bx) begin
                    $fatal(1, "Unknown LBIST state");
                end
                $fdisplay(lb_file, "%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",
                    id, cycle, phase, pattern, shift_count, lfsr, phase_bits, chain, raw,
                    compact, active_mask, misr, lb_lfsr, lb_chain, lb_signature, lb_done);
                if (cycle > 164) begin
                    $fatal(1, "LBIST did not complete");
                end
                @(negedge clk);
            end
            lb_start = 1'b0;
            if (!lb_done || lb_cycles != cycle) begin
                $fatal(1, "LBIST completion mismatch");
            end
            if (seed == 0) begin
                if (!lb_seed_err || cycle != 0) begin
                    $fatal(1, "Zero seed was not rejected");
                end
            end else if (lb_seed_err || cycle != 164 || lb_compact_count != 128) begin
                $fatal(1, "LBIST run length mismatch");
            end
            $fdisplay(lb_summary, "%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",
                id, seed, mask, fault, stuck, cycle, lb_signature, lb_compact_count, lb_seed_err);
        end
    endtask

    // Reset the behavioral memory when requested, then run the controller to completion.
    task automatic run_mbist(input integer id, input integer fault, input integer target,
                             input integer bit_number, input integer reset_memory);
        integer cycle, action, element, step, addr, expected, compare, mismatch, is_read;
        begin
            @(negedge clk);
            if (reset_memory) begin
                rst_n = 1'b0;
                repeat (2) @(posedge clk);
                @(negedge clk);
                rst_n = 1'b1;
            end
            mem_fault_type = fault;
            mem_fault_address = target;
            mem_fault_bit = bit_number;
            mb_start = 1'b1;
            @(posedge clk); #1;
            @(negedge clk);
            mb_start = 1'b0;
            cycle = 0;
            while (mb_busy) begin
                cycle = cycle + 1;
                action = mb_action;
                element = mb_element;
                step = mb_step;
                addr = mb_address;
                expected = mb_expected;
                compare = mb_compare;
                mismatch = mb_mismatch;
                is_read = (action == 1) || (action == 2);
                if (compare && !mb_read_vld) begin
                    $fatal(1, "Read data was not valid at the comparison edge");
                end
                if (mb_read_en && mb_write_en) begin
                    $fatal(1, "Concurrent memory commands");
                end
                @(posedge clk); #1;
                $fdisplay(mb_file, "%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",
                    id, cycle, action, element, step, addr, is_read, expected, mb_read_data,
                    compare, mismatch, mb_fail, mb_ops, mb_compares, mb_done);
                if (cycle > 240) begin
                    $fatal(1, "MBIST did not complete");
                end
                @(negedge clk);
            end
            if (!mb_done || cycle != 240 || mb_ops != 160 || mb_compares != 80) begin
                $fatal(1, "MBIST count mismatch");
            end
            if (mb_fail != (fault != 0)) begin
                $fatal(1, "MBIST detection mismatch");
            end
            $fdisplay(mb_summary, "%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",
                id, fault, target, bit_number, cycle, mb_fail, mb_ops, mb_compares,
                mb_first_address, mb_first_element, mb_first_expected, mb_first_actual);
        end
    endtask

    initial begin
        lb_start = 0;
        lb_seed = 1;
        lb_mask = 0;
        lb_fault_en = 0;
        lb_fault_site = 0;
        lb_fault_value = 0;
        mb_start = 0;
        mem_fault_type = 0;
        mem_fault_address = 0;
        mem_fault_bit = 0;
        if (!$value$plusargs("OUT_DIR=%s", out_dir)) begin
            out_dir = "results";
        end
        lb_file = $fopen({out_dir, "/rtl_lbist_cycles.csv"}, "w");
        lb_summary = $fopen({out_dir, "/rtl_lbist_runs.csv"}, "w");
        mb_file = $fopen({out_dir, "/rtl_mbist_cycles.csv"}, "w");
        mb_summary = $fopen({out_dir, "/rtl_mbist_runs.csv"}, "w");
        if (!lb_file || !lb_summary || !mb_file || !mb_summary) begin
            $fatal(1, "Cannot open result files");
        end
        $fdisplay(lb_file, "run_id,cycle,phase,pattern,shift,lfsr_before,phase_bits,chain_before,raw,compact_en,mask,misr_before,lfsr_after,chain_after,misr_after,done");
        $fdisplay(lb_summary, "run_id,seed,mask,fault_site,fault_value,cycles,signature,compact_count,seed_err");
        $fdisplay(mb_file, "run_id,cycle,action,element,step,address,is_read,data,actual,compare,mismatch,fail_sty,op_count,compare_count,done");
        $fdisplay(mb_summary, "run_id,fault_type,fault_address,fault_bit,cycles,fail_sty,op_count,compare_count,first_address,first_element,first_expected,first_actual");
        repeat (2) @(posedge clk);
        @(negedge clk);
        rst_n = 1'b1;

        run_lbist(0, 1, -1, 0, 0, 0);
        run_lbist(1, 1, -1, 0, 0, 0);
        run_lbist(2, 90, -1, 0, 0, 0);
        run_lbist(3, 1, -1, 0, 2, 0);
        run_lbist(4, 1, -1, 0, 0, 1);
        run_id = 5;
        for (site = 0; site < 16; site = site + 1) begin
            for (value = 0; value < 2; value = value + 1) begin
                run_lbist(run_id, 1, site, value, 0, 0);
                run_id = run_id + 1;
            end
        end
        run_lbist(37, 0, -1, 0, 0, 0);
        run_lbist(38, 1, -1, 0, 0, 0);
        run_id = 39;
        for (site = 0; site < 16; site = site + 1) begin
            for (value = 0; value < 2; value = value + 1) begin
                run_lbist(run_id, 1, site, value, 2, 0);
                run_id = run_id + 1;
            end
        end

        run_mbist(0, 0, 0, 0, 1);
        run_id = 1;
        for (kind = 1; kind <= 4; kind = kind + 1) begin
            for (address = 0; address < 16; address = address + 1) begin
                for (bit_index = 0; bit_index < 8; bit_index = bit_index + 1) begin
                    run_mbist(run_id, kind, address, bit_index, 1);
                    run_id = run_id + 1;
                end
            end
        end
        run_mbist(513, 2, 3, 2, 1);
        run_mbist(514, 0, 0, 0, 0);
        $fclose(lb_file);
        $fclose(lb_summary);
        $fclose(mb_file);
        $fclose(mb_summary);
        $display("PASS: 71 LBIST requests and 515 MBIST runs completed");
        $finish;
    end

    initial begin
        #2000000;
        $fatal(1, "Simulation timeout");
    end
endmodule

`default_nettype wire
