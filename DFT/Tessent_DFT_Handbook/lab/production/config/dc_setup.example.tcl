# DC 启动配置示例。复制为所用工程的 config/dc_setup.tcl，并替换所有占位库路径。

# 使用真实的标准单元、IO 和存储器 .db 文件。
# target_library 提供可映射标准单元。门级增量综合也要与原网表工艺库兼容。
set target_library [list /pdk/lib/stdcell.db]
# link_library 追加 IO 和 SRAM 等已映射的参考模块，避免 link 阶段因为缺库而找不到实例模型。
set link_library [concat "*" $target_library [list /pdk/lib/io.db /pdk/lib/sram.db]]
