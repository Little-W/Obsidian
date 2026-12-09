# 独立 RTL 路径示例二。读取第一遍 RTL 数据，同一遍配置 EDT 与 OCC。

# 先提供项目设置 setup2 和对应规格 edits2。
# 将第二遍设计登记为 rtl2，继续使用第一遍项目的 TSDB。
set_context dft -rtl -design_id rtl2
set_tsdb_output_directory $tsdb_dir
open_tsdb $tsdb_dir
foreach lib $tessent_libraries {read_cell_library $lib}
# 按 rtl1 读取第一遍设计和测试数据，不用功能设计覆盖它。
read_design $top -design_id rtl1
set_current_design $top
# 声明逻辑测试的动态信号、时钟控制和相关设置，再检查规则。
source $setup2
check_design_rules
# 用 -sri_sib_list 创建可访问 EDT 和 OCC 的分段，随后加载联合配置。
set spec [create_dft_specification -sri_sib_list {occ edt}]
source $edits2
report_config_data $spec
# 先检查时钟与接口路径的规格，再正式插入和提取 ICL。
process_dft_specification -validate_only
process_dft_specification
extract_icl
# 需要向综合工具交接时，输出用于加载插入完成的 RTL 的脚本。
# 将第二遍形成的 RTL 交给后续外部综合，本例只输出加载脚本。
if {[info exists synthesis_load_script] && $synthesis_load_script ne ""} {
    write_design_import_script $synthesis_load_script -replace
}
