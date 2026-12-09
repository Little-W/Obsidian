# Tessent DFT 工程实操手册

本手册由基础实验和门级工程两部分组成。前 11 章解释 DFT 架构、扫描、ATPG、EDT、OCC、BIST、层次设计与规则排查，并配有四位平坦扫描实验。第 12 至 18 章使用完整的 `dft_demo_core` 工程演示从功能综合网表到 MBIST、EDT 与 OCC、扫描、ATPG、芯片级重定向及布线后复验。

**从这里开始。** 学习扫描与 ATPG 原理请读[平坦实验](lab/README.md)。搭建工程请先读[项目配置](docs/12_TVAR项目配置与运行阶段.md)，再打开[工程运行说明](lab/production/README.md)。两类实验均提供中文注释 Tcl。

| 章节 | 主要内容 | 建议产出 |
|---|---|---|
| [01 从制造测试到第一个项目](docs/01_从制造测试到第一个项目.md) | 缺陷、故障、可控性、可观察性、工具角色 | 测试责任表 |
| [02 DFT 架构与资源预算](docs/02_DFT架构与资源预算.md) | 模式表、时钟与复位、扫描通道、功耗和测试时间 | 模式表与资源估算 |
| [03 工程输入与 Tessent Shell](docs/03_工程输入与Tessent_Shell.md) | Tcl、工艺文件、TSDB、上下文、运行阶段和报告 | 项目配置与输入检查 |
| [04 从综合到平坦扫描插入](docs/04_从综合到平坦扫描插入.md) | 映射网表、规则检查、扫描单元替换、链构建 | 扫描网表与链报告 |
| [05 ATPG 原理与图形生成](docs/05_ATPG原理与图形生成.md) | 固定型与转换故障、图形压缩、覆盖率与导出 | 故障统计、Verilog 与 STIL |
| [06 EDT、OCC 与 BIST 集成](docs/06_EDT_OCC与BIST集成.md) | 两次插入、EDT 编解码、时钟脉冲、测试访问 | DFT 配置、ICL 与自测试图形 |
| [07 自顶向下规划与自底向上实现](docs/07_自顶向下规划与自底向上实现.md) | Wrapper、内部与外部模式、graybox、重定向与 SSN | 核交付清单、芯片级测试计划 |
| [08 仿真、物理实现与生产移交](docs/08_仿真物理实现与生产移交.md) | 串行、并行、等价性、STA、后端重排、ATE | 各模式验证结果及生产文件 |
| [09 Tessent DRC 故障排查](docs/09_Tessent_DRC故障排查.md) | S1/S2、C1/C3/C4/C6/C7、D5、E5 与常见工程现象 | 按实例记录的问题、修复与复查 |
| [10 完整实验与练习](docs/10_完整实验与练习.md) | 本地算法实验、商业工具实验、练习与答案 | 运行日志、波形、覆盖统计 |
| [11 命令索引与排查方法](docs/11_命令索引与排查方法.md) | 上下文、状态、查询对象与诊断顺序 | 常用命令和排查步骤 |

## 门级工程实操

| 章节 | 主要内容 | 阶段结果 |
|---|---|---|
| [12 TVAR 项目配置与运行阶段](docs/12_TVAR项目配置与运行阶段.md) | 工艺与设计输入、顶层与块、参数及执行顺序 | 项目配置、测试条件和目录 |
| [13 MBIST 输入、分组与硬件配置](docs/13_MBIST输入分组与硬件配置.md) | Memory TCD、时钟、分组、算法与硬件 | 宏清单、控制器和 DFT 规格 |
| [14 MBIST 图形、保持、修复与时序](docs/14_MBIST图形保持修复与时序.md) | 地址范围、图形配置、修复、保持和多周期路径 | 图形及其验证条件 |
| [15 两遍 DC 综合与网表交接](docs/15_两遍DC综合与网表交接.md) | 3 号脚本、两次 DC、完整网表和报告 | 两次综合结果及交接记录 |
| [16 边界扫描接口与 EDT、OCC 联合插入](docs/16_边界扫描_EDT与OCC联合插入.md) | 引脚复用、链与通道资源、OCC 时钟 | 第二遍配置、硬件和 ICL |
| [17 Scan 与 ATPG 工程实操](docs/17_Scan与ATPG工程实操.md) | 测试点、链、固定型和转换图形 | 网表、链表、覆盖和 STIL |
| [18 层次化重定向、布线后复验与生产移交](docs/18_层次化重定向与布线后复验.md) | 核与芯片、重定向、最终网表和验证 | 芯片级及布线后测试结果 |

## 带中文注释的工程 Tcl

| 文件 | 所属阶段 |
|---|---|
| [top_setup.tcl](lab/production/top_setup.tcl) | 配置、设计 ID、工艺模型、宏时钟与各阶段的扩展文件 |
| [1_bsd_mbist_insert.tcl](lab/production/block_script/1_bsd_mbist_insert.tcl) | 第一遍 MBIST 与边界扫描 |
| [2_edt_occ_insert.tcl](lab/production/block_script/2_edt_occ_insert.tcl) | 第二遍 EDT 与 OCC |
| [3_dc_handoff.tcl](lab/production/block_script/3_dc_handoff.tcl) | 第一遍和第二遍之后各调用一次，执行或登记 Design Compiler 综合 |
| [4_scan_atpg.tcl](lab/production/block_script/4_scan_atpg.tcl) | 扫描与固定型、转换故障 ATPG 分别启动 |
| [5_retarget_atpg.tcl](lab/production/block_script/5_retarget_atpg.tcl) | 芯片级核图形重定向 |
| [6_post_layout_import.tcl](lab/production/block_script/6_post_layout_import.tcl) | 布线后网表关联和逻辑测试复验准备 |

`lab/tcl/` 对应基础实验与独立示例，`lab/production/` 对应工程主流程。解压后保留目录结构，按 [工程运行说明](lab/production/README.md) 填写实际的库、网表和模式条件。`figures/` 提供可编辑 SVG 和 PNG，`validation/` 汇总本手册的本地验证结果。也可运行 `python3 validation/verify_handbook.py` 复查。
