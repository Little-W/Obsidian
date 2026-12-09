# 独立 RTL 路径的 MBIST 设置。为物理块声明 MemoryBIST 需求和可控时钟。

# 仅用于已具备匹配 MemoryBIST 描述的物理块 RTL 第一遍。
# 在展开设计前读取 Memory TCD 与宏 Verilog 接口。
# 选择物理块层级。芯片 TAP 和边界扫描并非本设置片段的职责。
set_design_level physical_block
# 开启存储器测试需求，后续创建规格时才会分配相应硬件。
set_dft_specification_requirements -memory_test on
# 记录 memory_clock 的关闭值为 0。核查所选节点是否覆盖目标存储器。
add_clocks 0 $memory_clock
# 核对已识别实例与宏描述，使用实际路径检查遗漏的存储器。
report_memory_instances
