# 平坦 Scan 插入。输入为功能映射网表，输出为两条扫描链、实际网表和 TSDB。
# 本例假设单一测试时钟和低有效复位，工具命令在 Tessent Shell 中执行。

# 加载通用程序，读取 DFT_PROJECT 并检查工具支持的指令。
source [file join [file dirname [info script]] project_common.tcl]
set cfg [lab::config]
lab::require_commands {set_context set_tsdb_output_directory read_cell_library read_verilog
    set_current_design add_clocks add_input_constraints set_scan_signals set_system_mode
    report_drc_rules add_scan_mode analyze_scan_chains report_scan_chains insert_test_logic
    report_scan_cells write_design}
# 逐一核对映射 Verilog 和工艺库可读取。
lab::require_files [concat [dict get $cfg libraries] [list [dict get $cfg scan_input]]]
set run [dict get $cfg run_root]
# 为当前扫描建立专用目录。已有结果时选择新运行目录。
set scan_dir [file join $run scan]
if {[file exists $run]} {error "Choose a new run_root for scan insertion: $run"}
file mkdir $scan_dir
# 选择扫描插入上下文，并使用后续 ATPG 能够定位的设计 ID。
set_context dft -scan -design_id [dict get $cfg scan_design_id]
# 指定扫描网表、模式和相关辅助数据的数据库位置。
set_tsdb_output_directory [file join $run tsdb]
lab::load_libraries $cfg
# 读入已映射的功能设计，选中实际顶层。
read_verilog [dict get $cfg scan_input]
set_current_design [dict get $cfg top]
# 0 表示测试时钟处于关闭状态时的值。具体移位时序随后由测试模式建立。
add_clocks 0 [dict get $cfg clock]
# 保持低有效复位为逻辑 1，让扫描状态不被异步清除。
add_input_constraints -c1 [dict get $cfg reset_n]
# 将扫描使能映射到真实端口。
set_scan_signals -sen [dict get $cfg scan_enable]
# 检查失败时保留规则摘要，并维持原始错误状态。
# 在改动设计前展开并运行检查。发生错误时尝试保留诊断，再结束本次运行。
if {[catch {set_system_mode analysis} detail opts]} {
    if {[catch {report_drc_rules -fails_summary} report_error]} {
        puts stderr "DRC summary unavailable: $report_error"
    }
    return -options $opts $detail
}
report_drc_rules -fails_summary > [file join $scan_dir drc.rpt]
# 建立 unwrapped 模式。-chain_count 指定期望的链条数。
add_scan_mode [dict get $cfg scan_mode] -type unwrapped -chain_count [dict get $cfg chains]
# 先计算扫描链计划，核对链端、长度、分区，再执行插入。
analyze_scan_chains
report_scan_chains > [file join $scan_dir chains_pre.rpt]
# 真实替换和连接扫描单元，并开启 TSDB 写入，使 ATPG 可以直接导入模式。
insert_test_logic -write_in_tsdb on
report_scan_chains > [file join $scan_dir chains_post.rpt]
# 保存纳入扫描的单元，为网表仿真和故障分析提供名单。
report_scan_cells > [file join $scan_dir scan_cells.rpt]
# 导出正式 Verilog 后写完成记录，防止 ATPG 读取未完成的结果。
write_design [file join $scan_dir [dict get $cfg top]_scan.v] -verilog -replace
lab::write_text [file join $scan_dir complete.txt] [list [dict get $cfg top] [dict get $cfg scan_design_id] [dict get $cfg scan_mode]]
