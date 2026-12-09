# 独立 RTL 路径示例一。演示第一次 DFT 插入，工程主流程采用另一个门级入口。

# 以新会话运行，并提前提供顶层、TSDB、库和项目设置文件。
# setup1 定义第一遍使用的设计层级、端口、时钟与测试需求。
# 在 RTL 数据上建立第一遍 design ID rtl1，选择 RTL 插入工具上下文。
set_context dft -rtl -design_id rtl1
set_tsdb_output_directory $tsdb_dir
# 按项目提供的工艺加载 Tessent 库，附加宏模型在设计展开前加载。
foreach lib $tessent_libraries {read_cell_library $lib}
if {[info exists source_setup1] && $source_setup1 ne ""} {source $source_setup1}
# 读取完整 RTL 并选定顶层，之后应用第一遍所需的测试访问和存储器配置。
foreach src $rtl_files {read_verilog $src}
set_current_design $top
# setup1 定义设计层级、测试端口、复位、时钟和所需的 DFT 能力。
source $setup1
# 确认当前测试条件满足规则，再生成具体硬件配置。
check_design_rules
# 建立 DFT 规格并保存句柄，可用 edits1 对实际 wrapper 作局部配置。
set spec [create_dft_specification]
# 可对已获得的 spec 应用项目专用规格片段。
if {[info exists edits1] && $edits1 ne ""} {source $edits1}
report_config_data $spec
# 先检查规格再执行插入。完成后由实际硬件提取 ICL。
process_dft_specification -validate_only
process_dft_specification
extract_icl
# 按 ICL 生成图形规格，核查当前测试步骤后处理。
set patterns [create_patterns_specification]
report_config_data $patterns
process_patterns_specification
