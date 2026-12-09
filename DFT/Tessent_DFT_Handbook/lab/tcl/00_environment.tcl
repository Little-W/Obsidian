# 平坦实验的输入预检。用普通 Tcl 执行，无需 Tessent 许可证。

# 读取公共配置函数。按照 DFT_PROJECT 查找项目数据，不依赖终端所在目录。
source [file join [file dirname [info script]] project_common.tcl]
# 读取设计名、模式、路径和链数量等必需字段，再检查格式。
set cfg [lab::config]
# 验证扫描输入网表和每个 Tessent 测试库存在且可读，不创建 TSDB。
lab::require_files [concat [dict get $cfg libraries] [list [dict get $cfg scan_input]]]
# 打印当前项目关键信息，供复核版本、目的目录和模式选择。
puts "Project: [dict get $cfg top]"
puts "Input: [dict get $cfg scan_input]"
puts "Run directory: [dict get $cfg run_root]"
puts "Scan mode: [dict get $cfg scan_mode]"
puts "Input file check passed"
