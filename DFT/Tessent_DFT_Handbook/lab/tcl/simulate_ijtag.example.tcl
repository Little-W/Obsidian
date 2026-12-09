# IJTAG 和 MemoryBIST 图形仿真示例。图形生成完成后在相应工具会话中运行。

# 先调用 process_patterns_specification，确保当前会话能找到对应测试台。
# sim_models 应列出实际使用的全部 Verilog 仿真库。
# sim_models 应包含当前配置所用的标准单元、IO 和宏仿真模型。
if {![info exists sim_models] || [llength $sim_models] == 0} {error "Set sim_models"}
set library_args {}
# 逐项验证模型存在并追加 -v 参数。保留 Tcl 列表结构，路径含空格也能正确传递。
foreach path $sim_models {
    if {![file isfile $path]} {error "Missing simulation model: $path"}
    lappend library_args -v $path
}
# 一次传递所需模型列表，随后启动测试平台。查看各用例的结果和失败阶段。
set_simulation_library_sources {*}$library_args
run_testbench_simulations
check_testbench_simulations -report_status
