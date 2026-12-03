# 05 ATPG 原理与图形生成

[全书目录](../README.md) · [上一章](04_从综合到平坦扫描插入.md) · [下一章](06_EDT_OCC与BIST集成.md) · [ATPG 脚本](../lab/tcl/20_flat_atpg.tcl)

## 1. 图形是怎样找到的

对固定型故障，ATPG 在当前测试模式允许的输入空间中寻找一组值，使故障点的正确值与故障值相反，并把差异传播到主输出或捕获单元。例如 `n_and=q0&din0` 固定为 0 时，需要 `q0=1,din0=1`。其后级为 `d0=n_and XOR q1`，此处任意已知 `q1` 都能让差异到达 `d0`。扫描装载给出 `q0` 和 `q1`，然后使用一次功能捕获。

另一故障 `n_or/SA0` 要求 `n_or=q2|din1=1`，还需 `q0=1` 才能通过 `d1=n_or&q0`。故障激活后若 `q0=0`，正确电路、故障电路的 `d1` 都为 0，该故障仍未被检测。

教材枚举全部 $16\times4=64$ 组扫描状态和主输入，对四个指定位置各注入 SA0、SA1。两个图形的检测集合如下：

| 扫描状态 `q[3:0]` | `din[1:0]` | 无故障捕获 | 检测到的故障 |
|---|---|---|---|
| `0011` | `00` | `1101` | `n_and/SA1`、`n_or/SA1`、`n_xor/SA0`、`n_sel/SA1` |
| `0101` | `11` | `1111` | `n_and/SA0`、`n_or/SA0`、`n_xor/SA1`、`n_sel/SA0` |

一个图形只能让同一节点的正确值等于 0 或 1，因而不能同时检测该节点的两种固定型故障。两幅图形达到该实验的下界。完整 [故障字典](../lab/results/fault_dictionary.csv) 给出每组输入的无故障与含故障响应。实际 ATPG 采用适用于大规模电路的搜索和仿真，不会枚举全部扫描状态。

## 2. 图形压缩的两种含义

**减少图形数。** 若测试目标 A 只要求 `q0=1,din0=1`，目标 B 只要求 `q0=1,q2=1`，两个测试立方可以合并为 `q0=1,q2=1,din0=1`。若 B 要求 `q0=0` 就不能直接合并。动态压缩是在生成图形时尽量追加故障，静态压缩在生成后移除冗余或合并兼容图形，仍需对结果运行故障仿真。

**减少每幅图形送到芯片的数据。** EDT 利用指定比特通常仅占一部分扫描位置的特点，用外部输入和片上解压器重建满足要求的比特。末端由响应压缩与屏蔽减少输出数据。本手册第 06 章给出模 2 求解例子。减少图形数和降低单幅图形的输入位数都影响测试成本，应分别看报告。

## 3. 在 Tessent 中生成固定型图形

以下从已保存的平坦扫描模式开始。代码适配了 Shell 手册的 TSDB 读取接口和 Scan and ATPG 手册的故障生成接口。完整脚本会检查前一阶段的标识与输出目录。

```tcl
set_context patterns -scan
read_cell_library ./technology/design.tcelllib
open_tsdb ./runs/demo/tsdb
read_design dft_demo_top -design_id scan_gate
set_current_design dft_demo_top
set_current_mode flat_stuck_at
import_scan_mode flat_scan
add_input_constraints -c1 rst_n

set_system_mode analysis
report_drc_rules -fails_summary
set_fault_type stuck
add_faults -all
create_patterns
report_statistics -detailed_analysis
write_tsdb_data -replace

write_patterns ./stuck_serial.v -verilog -serial -replace
write_patterns ./stuck_parallel.v -verilog -parallel -pattern_sets scan -replace
write_patterns ./stuck.stil -stil -replace
```

`flat_scan` 是插入阶段定义的硬件配置名，`flat_stuck_at` 是图形结果模式名。导入的扫描描述与本次网表必须一致。约束 `rst_n=1` 只适合本例；工程项目要同时考虑复位可检测性和 test setup。例中的并行导出只取 scan 集合，请用工具报告核对输出中有哪些链图形及初始化过程。串行输出用于验证真实移位路径。STIL 是下游测试程序的输入之一，还需要测试机端口、时序和波形转换。

## 4. 转换故障加了什么要求

Slow-to-rise 需要从 0 发射到 1，再在指定时间捕获。对 `n_and=q0&din0`，先让 `q0=0`，令 `din0=1`，接着让 `q0` 在发射边沿变为 1，若传播路径过慢，目标捕获单元可能看见旧值。LOC（launch on capture）在移位结束后令扫描使能为捕获状态，第一脉冲发射变化，第二脉冲捕获。LOS（launch on shift）以最后一次移位发射，扫描使能也必须按所需时序切换。两者的可达状态、时钟及功耗不同。

有匹配 OCC 的集成工程中，原厂示例使用下面的关键步骤。它依赖已经验证的 `edt_mode`、OCC、自测试控制和捕获过程，可用在已加载正确设计的独立 ATPG 会话。

```tcl
set_current_mode edt_transition
import_scan_mode edt_mode -fast_capture_mode on -verbose
# Apply validated project-specific mode settings before analysis.
set_system_mode analysis
set_fault_type transition
add_faults -all
create_patterns
report_statistics -detailed_analysis
```

快速捕获条件必须从实际时钟网络和生成过程取得。检查 OCC 选择、PLL 初始化、发射/捕获间隔、脉冲数、跨域同步关系及 SDF 仿真。仅将故障类型改成 `transition`，并不验证硅上时序。

## 5. 怎样阅读覆盖率报告

在一个教学报告中，设故障总数为 1,000，已检出 920，已证明不可测 40，其余 40 尚未检出。若本例只统计确定检出，故障覆盖率为 $920/1000=92\%$；若分母剔除已证明不可测才给出测试覆盖率，则为 $920/960\approx95.83\%$。真实 Tessent 报告还取决于故障折叠、possibly detected 的权重、相关故障设置和故障类定义。核对工具公式、分母和每类具体数目，才能比较不同运行。

| 报告现象 | 下一步检查 |
|---|---|
| 目标故障数突然减少 | 顶层、模式、故障模型、black box、故障过滤与折叠设置 |
| 未检出故障集中在一个区域 | 复位/时钟、非扫描状态、X、宏边界、观察点和隔离 |
| 大量 ATPG abort | 区分搜索资源限制、难测逻辑和 EDT 编码限制，不将 abort 当成不可测 |
| 两种模式覆盖率差异很大 | 固定同一故障集合，比较初始化、捕获过程、掩码和发射条件 |
| 覆盖率增加而图形数显著增多 | 估算测试时间，并检查难测故障是否集中在少数模块 |

固定型、转换、cell-aware、桥接或时序感知测试的目标集合不同。只有在模型、应用条件和可检测性证据明确时，才合并统计或比较覆盖结果。接口与产品能力见 [资料索引](11_命令索引与资料.md)。
