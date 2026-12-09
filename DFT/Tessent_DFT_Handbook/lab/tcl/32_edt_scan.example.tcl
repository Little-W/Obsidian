# 独立 RTL 路径的门级扫描示例。输入是统一综合后的门级网表及第二遍 DFT 附加数据。

# 运行前提供顶层、项目 TSDB、合并网表和工艺库。
# 选择扫描插入上下文，使用本例的 gate 作为扫描后 design ID。
set_context dft -scan -design_id gate
set_tsdb_output_directory $tsdb_dir
open_tsdb $tsdb_dir
foreach lib $tessent_libraries {read_cell_library $lib}
# 读取含全部插入硬件的最终合并网表。
read_verilog $mapped_netlist
# 导入第二遍的 ICL、PDL、TCD 等数据。-no_hdl 保留已读取的门级 HDL。
read_design $top -design_id rtl2 -no_hdl
set_current_design $top
# 验证时钟、复位和已有模式，再将扫描链与真实 EDT 实例连接。
check_design_rules
# 从 ICL 和网表报告获得实际集成的实例路径。
# edt_instance 应写唯一的实际实例路径。
# 必须填写一个来自有效 ICL 和网表层次查询的确切实例名。
if {![info exists edt_instance] || [llength $edt_instance] != 1} {
    error "Set edt_instance to a verified EDT instance"
}
# 在指定 EDT 上建立 edt_mode，分析链、报告计划后才实施扫描插入。
add_scan_mode edt_mode -edt_instance $edt_instance
analyze_scan_chains
report_scan_chains
# 在当前模式实施扫描结构。对比最终报告和计划报告的链长及分区。
insert_test_logic
report_scan_chains
