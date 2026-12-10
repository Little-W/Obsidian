# Tessent DFT 工程实操手册

本手册面向可测性设计（DFT，Design for Testability）初学者与一线工程人员，由基础实验和门级工程实操两部分组成。其中，前 11 章系统介绍 DFT 架构、扫描链（Scan Chain）、自动测试图形生成（ATPG，Automatic Test Pattern Generation）、嵌入式确定性测试（EDT，Embedded Deterministic Test）、片上时钟控制器（OCC，On-Chip Clock Controller）、内建自测试（BIST，Built-In Self-Test）、层次化设计以及设计规则检查（DRC，Design Rule Check）的故障排查方法，并配套一个 4 位平坦扫描实验；第 12 至 18 章则以完整的 `dft_demo_core` 工程为例，演示从已完成综合的功能门级网表出发，依次完成存储器内建自测试（MBIST）、EDT 与 OCC 联合插入、扫描链插入、ATPG 测试向量生成、芯片级重定向以及布线后复验的完整流程。

**阅读建议：** 如果你希望先掌握扫描链与 ATPG 的基本原理，建议先阅读[平坦扫描实验说明](lab/README.md)；如果你准备直接搭建完整的门级工程流程，则建议先阅读[第 12 章 TVAR 项目配置与运行阶段](docs/12_TVAR项目配置与运行阶段.md)，然后再查看[工程运行说明](lab/production/README.md)。这两类实验均提供了带完整中文注释的 Tcl 脚本，便于对照学习。

| 章节 | 主要内容 | 建议产出 |
|---|---|---|
| [01 从制造测试到第一个项目](docs/01_从制造测试到第一个项目.md) | 制造缺陷、故障模型、可控性、可观察性与工具角色划分 | 测试责任分工表 |
| [02 DFT 架构与资源预算](docs/02_DFT架构与资源预算.md) | 测试模式表、时钟与复位规划、扫描通道、功耗与测试时间估算 | 模式定义表与资源估算表 |
| [03 工程输入与 Tessent Shell](docs/03_工程输入与Tessent_Shell.md) | Tcl 基础、工艺库文件、TSDB 数据库、上下文、系统状态与报告 | 项目配置文件与输入检查记录 |
| [04 从综合到平坦扫描插入](docs/04_从综合到平坦扫描插入.md) | 门级映射网表、规则检查、扫描单元替换与扫描链构建 | 扫描网表与扫描链报告 |
| [05 ATPG 原理与图形生成](docs/05_ATPG原理与图形生成.md) | 固定型故障与转换故障、测试向量压缩、覆盖率分析与文件导出 | 故障覆盖统计、Verilog 测试平台与 STIL 文件 |
| [06 EDT、OCC 与 BIST 集成](docs/06_EDT_OCC与BIST集成.md) | 两遍 IP 插入、EDT 编解码原理、OCC 时钟脉冲与片上测试访问 | DFT 规格配置、ICL 描述与自测试向量 |
| [07 自顶向下规划与自底向上实现](docs/07_自顶向下规划与自底向上实现.md) | Wrapper 边界隔离、核内与核外模式、灰盒模型、重定向与 SSN | 子核交付清单与芯片级测试计划 |
| [08 仿真、物理实现与生产移交](docs/08_仿真物理实现与生产移交.md) | 串行仿真、并行仿真、功能等价性、测试模式 STA、后端重排与 ATE | 各模式验证结果与生产测试移交文件 |
| [09 Tessent DRC 故障排查](docs/09_Tessent_DRC故障排查.md) | S1/S2、C1/C3/C4/C6/C7、D5、E5 等典型规则与常见工程异常 | 按实例记录的问题排查、修复与复查记录 |
| [10 完整实验与练习](docs/10_完整实验与练习.md) | 本地算法验证实验、商业工具实操、课后练习与参考答案 | 运行日志、仿真波形与覆盖率统计 |
| [11 命令索引与排查方法](docs/11_命令索引与排查方法.md) | 上下文切换、系统状态、对象查询命令与问题定位顺序 | 常用命令速查表与排查步骤 |

## 门级工程实操

| 章节 | 主要内容 | 阶段交付结果 |
|---|---|---|
| [12 TVAR 项目配置与运行阶段](docs/12_TVAR项目配置与运行阶段.md) | 工艺与设计输入、顶层与物理块划分、TVAR 参数与执行顺序 | 项目配置文件、测试条件与标准目录 |
| [13 MBIST 输入、分组与硬件配置](docs/13_MBIST输入分组与硬件配置.md) | 存储器 TCD 描述、时钟定义、分组预算、测试算法与硬件选项 | 存储器宏清单、控制器规划与 DFT 规格 |
| [14 MBIST 图形、保持、修复与时序](docs/14_MBIST图形保持修复与时序.md) | 地址范围控制、测试向量配置、冗余修复、数据保持与多周期路径 | MBIST 测试向量及其验证条件 |
| [15 两遍 DC 综合与网表交接](docs/15_两遍DC综合与网表交接.md) | 3 号交接脚本、两遍 DC 综合流程、完整网表核对与交接报告 | 两次综合后的门级网表及交接记录 |
| [16 边界扫描接口与 EDT、OCC 联合插入](docs/16_边界扫描_EDT与OCC联合插入.md) | 功能引脚复用、扫描链与通道资源规划、OCC 时钟截取点配置 | 第二遍 DFT 配置、硬件网表与 ICL 描述 |
| [17 Scan 与 ATPG 工程实操](docs/17_Scan与ATPG工程实操.md) | 测试点插入、扫描链实现、固定型故障与转换故障向量生成 | 扫描网表、扫描链报告、覆盖率与 STIL 文件 |
| [18 层次化重定向、布线后复验与生产移交](docs/18_层次化重定向与布线后复验.md) | 物理块与芯片级分工、核向量重定向、布线后网表复验与交付 | 芯片级重定向结果与布线后复验记录 |

## 带中文注释的工程 Tcl 脚本

| 文件 | 所属阶段与主要作用 |
|---|---|
| [top_setup.tcl](lab/production/top_setup.tcl) | 集中管理项目配置、设计 ID、工艺模型、存储器宏时钟以及各阶段扩展脚本 |
| [1_bsd_mbist_insert.tcl](lab/production/block_script/1_bsd_mbist_insert.tcl) | 第一遍插入：实现 MBIST 与边界扫描（BoundaryScan）逻辑 |
| [2_edt_occ_insert.tcl](lab/production/block_script/2_edt_occ_insert.tcl) | 第二遍插入：联合实现 EDT 压缩逻辑与 OCC 时钟控制逻辑 |
| [3_dc_handoff.tcl](lab/production/block_script/3_dc_handoff.tcl) | 综合交接：在第一遍和第二遍插入后各调用一次，用于执行或登记 Design Compiler 综合结果 |
| [4_scan_atpg.tcl](lab/production/block_script/4_scan_atpg.tcl) | 扫描与向量生成：分别用于执行扫描链插入、固定型故障 ATPG 与转换故障 ATPG |
| [5_retarget_atpg.tcl](lab/production/block_script/5_retarget_atpg.tcl) | 层次化重定向：将子核级测试向量映射到芯片顶层引脚 |
| [6_post_layout_import.tcl](lab/production/block_script/6_post_layout_import.tcl) | 布线后导入：关联后端布线后的最终网表，并为逻辑测试复验做好准备 |

在目录组织方面，`lab/tcl/` 存放基础实验脚本和独立功能示例，而 `lab/production/` 则存放完整的门级工程主流程。解压手册后请保留原有的目录结构，并按照[工程运行说明](lab/production/README.md)的要求填入实际项目使用的工艺库、门级网表与测试模式条件。此外，`figures/` 目录提供了可编辑的 SVG 与 PNG 插图，`validation/` 目录汇总了本手册的本地自动化验证结果；你也可以随时运行 `python3 validation/verify_handbook.py` 来复查手册的结构完整性。
