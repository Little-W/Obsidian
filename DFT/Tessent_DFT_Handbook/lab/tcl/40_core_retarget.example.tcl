# 芯片级固定型图形重定向命令示例。工程主流程可使用 5 号脚本及 TVAR 配置。

# 示例一次处理一个核的固定型图形。
# 新会话运行前完整设置顶层、核实例、模式和文件路径。
# 选择扫描重定向上下文，使核的图形按父层访问关系转换。
set_context patterns -scan_retargeting
set_tsdb_output_directory $chip_tsdb
# 先读芯片数据库，再补充每个需要复用的核 TSDB 与库。
open_tsdb $chip_tsdb
foreach path $child_tsdbs {open_tsdb $path}
foreach path $tessent_libraries {read_cell_library $path}
# 如需读入 IO 或模拟宏模型，先调用明确的模型设置文件。
if {[info exists model_setup] && $model_setup ne ""} {source $model_setup}
# 从已完成扫描的芯片设计加载实际顶层，再获取所需的核 graybox 视图。
read_design $top -design_id $chip_scan_id
foreach {module design_id} $graybox_views {
    read_design $module -design_id $design_id -view graybox
}
set_current_design $top
# 使用芯片级重定向模式名，以区分核生成图形时使用的内部模式。
set_current_mode $chip_retarget_mode
# 该项目文件负责设置芯片级重定向信号和实际启动过程。
source $retarget_mode_setup
# 将芯片内的实际实例与核模块、核 ATPG 模式关联。
add_core_instances -instances [list $core_instance] -core $core_module -mode $core_atpg_mode
report_core_descriptions
report_clocks
# 分析父层模式并验证芯片到核的测试路径后，再读取核的固定型图形。
set_system_mode analysis
write_tsdb_data -replace
read_patterns -module $core_module -fault_type stuck -mode $core_atpg_mode
# 若需附加初始化，只加载已经验证的芯片捕获过程。
if {[info exists capture_setup] && $capture_setup ne ""} {source $capture_setup}
# 导出芯片端的串行 Verilog 与 STIL，使用芯片的时序、引脚和启动设置复验。
write_patterns "${output_prefix}_serial.v" -verilog -serial -replace
# 导出芯片端的串行 Verilog 与 STIL，使用芯片的时序、引脚和启动设置复验。
write_patterns "${output_prefix}.stil" -stil -replace
