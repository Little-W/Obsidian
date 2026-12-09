# 四位 RTL 平坦实验的独立 DC 综合示例。先提供目标库和导出路径两个环境变量。

# 本文件由 DC Shell 执行，可替换为工程现有的功能综合流程。
# DFT_TARGET_DB 与 DFT_MAPPED_NETLIST 应为绝对路径。
# 在读设计前检查两个环境变量，避免使用 DC 的默认库或将网表写入意外位置。
foreach key {DFT_TARGET_DB DFT_MAPPED_NETLIST} {
    if {![info exists ::env($key)] || $::env($key) eq ""} {error "Set $key first"}
}
# 指定可映射的目标单元库。用真实工艺的 .db 文件替换示例。
set target [file normalize $::env(DFT_TARGET_DB)]
if {![file isfile $target]} {error "Missing target library: $target"}
# 网表输出选择新文件，保留已有映射结果。
set out [file normalize $::env(DFT_MAPPED_NETLIST)]
if {[file exists $out]} {error "Choose a new output path: $out"}
file mkdir [file dirname $out]
# 从脚本目录定位教学 RTL，与启动工作目录无关。
set rtl [file normalize [file join [file dirname [info script]] ../rtl/dft_demo_top.v]]
# 设置可用于映射的单元。link_library 提供链接时可以检索的参考库。
set_app_var target_library [list $target]
set_app_var link_library [list * $target]
# 读入 RTL，选择顶层并执行 link。检查是否有未解析的实例引用。
read_verilog $rtl
current_design dft_demo_top
if {![link]} {error "Unresolved reference in dft_demo_top"}
# 示例时钟周期使用工艺库的时间单位。
# 建立 clk 的功能约束。周期 10 的单位来自当前 DC 库，真实项目按功能 SDC 设置。
create_clock -name clk -period 10 [get_ports clk]
# 先检查设计，再用 compile_ultra 执行功能映射。扫描插入由下一阶段执行。
check_design
compile_ultra
# 检查映射时序与面积，最后写出层次化 Verilog 供 Tessent 读取。
report_timing
report_area
write_file -format verilog -hierarchy -output $out
