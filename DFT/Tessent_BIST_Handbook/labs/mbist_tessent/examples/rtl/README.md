# RTL 与库接入

Tessent 实验使用工程提供的 SRAM RTL 仿真模型、Memory TCD、Tessent 单元库和设计文件。把这些文件的位置填写到 `scripts/site_local.tcl`，并从 `report_memory_instances` 取得真实实例名。

先选择一个已完成 TCD 检查的存储器小顶层，运行 `plan` 阶段，检查识别结果、时钟和配置对象；再依次执行插入、测试图形生成与仿真。

`u_mem0` 至 `u_mem5` 用于本实验的 Python 分组与配置编辑示例。示例实例清单、算法结果与实际设计的实例清单分别保存。
