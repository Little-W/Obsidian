# 平坦固定型 ATPG。读取正式扫描的 TSDB 和模式，输出统计与可仿真的图形。

# 从工程设置取得正确的库、顶层和扫描 design ID。
source [file join [file dirname [info script]] project_common.tcl]
set cfg [lab::config]
lab::require_commands {set_context set_tsdb_output_directory read_cell_library open_tsdb read_design
    set_current_design set_current_mode import_scan_mode add_input_constraints set_system_mode
    report_drc_rules set_fault_type add_faults create_patterns report_statistics write_tsdb_data
    write_patterns}
lab::require_files [dict get $cfg libraries]
set run [dict get $cfg run_root]
set tsdb [file join $run tsdb]
# 检查上一阶段留下的完成记录，确认顶层、design ID 和扫描模式相同。
set stamp [file join $run scan complete.txt]
lab::require_files [list $stamp]
# 读取登记文本并在正常或异常情况下关闭文件。
set fh [open $stamp r]
try {set receipt [string trim [read $fh]]} finally {close $fh}
set expected [list [dict get $cfg top] [dict get $cfg scan_design_id] [dict get $cfg scan_mode]]
if {$receipt ne $expected || ![file isdirectory $tsdb]} {error "Scan receipt and TSDB must match this project"}
# 固定型结果使用独立目录，重新执行时保留既有输出。
set out [file join $run stuck_at]
if {[file exists $out]} {error "ATPG output already exists: $out"}
file mkdir $out
# 选择扫描图形生成上下文，再加载正式扫描的 TSDB 和匹配工艺模型。
set_context patterns -scan
set_tsdb_output_directory $tsdb
open_tsdb $tsdb
lab::load_libraries $cfg
# 使用扫描插入阶段保存的设计 ID，避免用未插入扫描的功能网表生成图形。
read_design [dict get $cfg top] -design_id [dict get $cfg scan_design_id]
set_current_design [dict get $cfg top]
# 为固定型测试建立独立的 ATPG 模式。
set_current_mode flat_stuck_at
# 导入扫描阶段保存的链组织与移位设置。
import_scan_mode [dict get $cfg scan_mode]
# 在移位和固定型捕获期间维持复位非激活。
# 在整个相应测试模式中将低有效复位置为非激活。其他项目应使用真实复位策略。
add_input_constraints -c1 [dict get $cfg reset_n]
# 完成测试模型分析，检查失败时停止生成图形并报告规则。
if {[catch {set_system_mode analysis} detail opts]} {
    if {[catch {report_drc_rules -fails_summary} report_error]} {
        puts stderr "DRC summary unavailable: $report_error"
    }
    return -options $opts $detail
}
report_drc_rules -fails_summary > [file join $out drc.rpt]
# 选择固定型模型，建立故障集合，然后生成实际的激励和观察序列。
set_fault_type stuck
add_faults -all
create_patterns
# 保存详细故障分类和图形统计。比较覆盖率时同时核查故障总数和排除范围。
report_statistics -detailed_analysis > [file join $out statistics.rpt]
# 保存测试模式数据，供仿真、诊断或其他工程步骤读取。
write_tsdb_data -replace
# 串行导出用于核对实际扫描操作。并行导出用于较快地定位捕获数据，STIL 提供测试机输入。
write_patterns [file join $out stuck_serial.v] -verilog -serial -replace
write_patterns [file join $out stuck_parallel.v] -verilog -parallel -pattern_sets scan -replace
write_patterns [file join $out stuck.stil] -stil -replace
