# 04　Tessent 工程准备与规则检查

本章把逻辑自测试的结构要求转换成 Tessent Shell 可以处理的工程输入。完成本章以后，应能回答四个问题：工具读入了哪一版设计；哪些寄存器与时钟参与 LBIST；测试控制从哪里进入；下一个阶段会读取哪些设计与测试数据。

本篇工具流程采用配置式 Hybrid TK/LBIST：RTL 阶段生成 EDT、LogicBIST 与 OCC，综合后执行测试点、X-bounding 和扫描连接，再进行 LBIST 故障仿真及 IJTAG 图形生成。命令核对资料为 Siemens《Hybrid TK/LBIST Flow User’s Manual》2025.1、Revision 36，以及《Tessent Shell User’s Manual》和 Reference Manual 2021.3。它们提供接口定义和完整流程实例；安装版本的命令帮助与配置语法仍是运行工程时应保存的输入。[^LB04_FLOW]

## 4.1 为什么工程准备决定后续结果

考虑一个具有两组时钟的运算模块。功能时钟驱动数据通路，低速测试时钟负责移动扫描数据。若脚本只读入网表而没有描述时钟选择关系，工具可能知道某个触发器存在，却无法判断怎样使它完成移位和捕获。若复位在测试中持续有效，PRPG 可以不断产生数据，而扫描状态始终被清除。若一个 SRAM 输出在 LBIST 时没有定义，其未知值可能经过组合逻辑进入多个扫描触发器，最终污染 MISR。

这三种情况分别对应时钟可控性、状态可控性和响应确定性。它们都会影响最终签名，却需要不同的处理：补充真实时钟控制；明确复位时序；为不参与当前测试的来源设置有效隔离或 X-bounding。工程准备的作用，是把这些电路条件表达成可检查的设计对象和测试设置。

还需要区分三个阶段的成功结果。设计加载成功表示工具建立了设计模型；规则检查通过表示指定测试条件满足相应结构规则；故障仿真得到目标覆盖率表示所选图形检测了规定故障集合。每个阶段都提供下一阶段所需的信息，报告时应保留各自的名称。

## 4.2 确定本实验的输入边界

配套脚本位于 [labs/lbist_tessent](../../labs/lbist_tessent/README.md)。默认入口是一个已经建立基础测试访问结构的 `rtl1` 设计。该设计可以来自 MBIST 插入阶段，也可以来自只建立 IJTAG 和必要测试控制的第一轮 DFT 处理。

| 输入 | 工程中需要提供的内容 | 本阶段的用途 |
|---|---|---|
| 设计源文件 | RTL、参数、宏定义、包含目录，或综合后的门级网表 | 建立实际受测结构 |
| Tessent cell library | 工艺单元的测试行为及所需测试点单元模型 | 识别触发器、门控时钟、扫描单元与测试结构 |
| 先前阶段的 TSDB | 相应 `design_id` 的 ICL、PDL、TCD 和设计数据 | 继续使用已生成的访问结构和仪器信息 |
| 功能 SDC | 功能时钟、跨时钟关系、false path 与 multicycle path | 支持测试点选择及 X-bounding 分析 |
| 仿真模型 | 标准单元、存储器、PLL 或其他必要模型 | 执行生成的测试平台 |
| 物理与电源说明 | 电源域、隔离方式、允许的时钟频率、测试电流限制 | 限定可执行测试模式 |
| 项目设置文件 | 顶层名称、端口、实例选择、NCP、文件路径 | 将通用驱动应用到当前设计 |

Liberty、Tessent cell library 和 Verilog 仿真模型对应不同任务。文件扩展名相似时，应检查文件格式和读入命令。对于 SRAM，MemoryBIST 的测试描述和功能模型也应来自同一宏配置；LBIST 对其外围逻辑的处理还需明确存储器在当前模式下是否旁路。

**一个可核对的输入清单。** 假设 `packet_core` 具有 1920 个预计扫描寄存器、一个 SRAM 和两个时钟源。初始清单至少记录：1920 的统计来源；排除的保持寄存器；SRAM 在 LBIST 时的输出来源；`core_clk` 的捕获路径；`lbist_shift_clk` 的移位路径；复位极性；扫描使能端口；当前 TSDB 中的 `rtl1`。后续新增 32 个测试点寄存器时，这份清单的扫描规模要重新计算，原来的 1920 不能继续作为最终链长计算的唯一输入。

## 4.3 `context`、`design_id` 和测试模式分别管理什么

`context` 决定当前会话能够执行的任务。`design_id` 将设计修改阶段与 TSDB 中的文件关联。测试模式名称用于区分同一设计上的测试条件和图形集合。这三类名称应独立管理。[^LB04_SHELL]

| 阶段 | 本教程使用的上下文 | 示例输出标识 | 主要结果 |
|---|---|---|---|
| 混合 IP 插入 | `dft -rtl` | `rtl_lbist` | 测试 RTL、ICL、PDL、TCD、SDC |
| 测试点与扫描插入 | `dft -test_points -scan -no_rtl` | `gate_scan` | 插入后的门级结构和扫描模式 |
| LBIST 故障仿真 | `patterns -scan` | `gate_lbist` | 故障分类、PatDB、签名所需数据 |
| IJTAG 图形生成 | `patterns -ijtag` | 读取 `gate_lbist` | 配置、启动、等待和比较操作 |

例如，`gate_scan` 保存物理扫描结构；`lbist_sa` 是在该结构上执行固定值故障仿真的模式名称；图形配置中的 `mode_name : lbist_sa;` 应指向这一次故障仿真产生的数据。把另一种种子、掩码或 NCP 条件的结果保存为另一模式，有助于明确每个签名对应的实验。

推荐在每个阶段启动独立会话，读取明确的输入标识。这样，退出 Tcl 后仍能从 TSDB 恢复，而无需依赖前一段交互操作留下的内存状态。配套驱动通过 `BIST_STAGE` 选择阶段，通过 `BIST_SITE` 选择工程设置。

## 4.4 填写 `site_setup.tcl`

先复制 [scripts/site_setup.tcl](../../labs/lbist_tessent/scripts/site_setup.tcl)，然后填写实际文件路径。相对路径按该配置文件所在目录解析，因此从不同工作目录启动时，输入仍指向同一文件。

```tcl
set ::lbist_lab::cfg(top) packet_core
set ::lbist_lab::cfg(tsdb) /project/dft/tsdb
set ::lbist_lab::cfg(output) /project/dft/lbist_run
set ::lbist_lab::cfg(libraries) {
    /project/lib/tessent/standard_cells.tcelllib
    /project/lib/tessent/memory.atpglib
    /project/lib/tessent/test_points.lib
}
set ::lbist_lab::cfg(input_design_id) rtl1
set ::lbist_lab::cfg(ip_design_id) rtl_lbist
set ::lbist_lab::cfg(scan_design_id) gate_scan
set ::lbist_lab::cfg(fault_design_id) gate_lbist
set ::lbist_lab::cfg(inspected_release) installed_release_from_session_banner
```

上例路径和顶层名是工程填写示例。`inspected_release` 应填写实际启动信息中的版本；它由项目记录提供，驱动不猜测安装版本。默认配置保留空的必需输入，选择相应阶段后会明确指出尚未填写的项目。

四个 `*_setup_hook` 是普通 Tcl 文件，分别设置 IP、扫描、故障仿真和 IJTAG 阶段的电路条件。这些文件用于保存已经核对的时钟、复位、黑盒和测试访问信息。工程需要特殊 PLL、已存在的 MBIST mini-OCC 或电源控制时，把经过当前版本帮助核对的设置放入对应文件，主驱动保持一致。

文件名列表用 Tcl 列表表达。包含空格的单个路径需要作为一个列表元素，例如：

```tcl
set ::lbist_lab::cfg(gate_files) [list {/project/revision A/packet_core.vg}]
```

主驱动使用列表传递参数，不会把文件名拼成再次解释的命令字符串。本地检查专门包含带空格的路径。

## 4.5 环境检查和真实对象查询

没有 Tessent 的计算机也可以先运行环境检查：

```bash
BIST_STAGE=environment tclsh scripts/run_lbist.tcl
```

输出包括 Tcl 版本、解释器、阶段、输入文件位置和 `set_context` 是否存在。它不读取设计，也不会将缺少工具的状态写成插入成功。在安装 Tessent 的工作站上，使用：

```bash
BIST_SITE=/project/dft/site_setup.tcl BIST_STAGE=environment \
    tessent -shell -dofile scripts/run_lbist.tcl
```

工具会话中的 `help` 用于核对命令参数；配置对象采用 `report_config_syntax` 核对。以下查询分别回答接口形式、实际配置和实际实例三个问题：

```tcl
help set_lbist_controller_options
report_config_syntax DftSpecification/LogicBist
report_config_syntax DftSpecification/EDT
report_config_data $spec

set objects [get_instances -of_module *_edt_lbist_*]
puts [join [get_name_list $objects] "\n"]
```

配套驱动为已核实的测试点清单导出形式提供 `test_point_dofile_form` 设置：`output_file` 使用 2025.1 Hybrid 流程示例中的 `-output_file`；`positional` 使用 2021.3 Reference Manual 的位置参数形式。运行前查看 `help write_test_point_dofile`，据此填写该项目设置。[^LB04_EXPORT]

其中 `$spec` 是 `create_dft_specification` 返回的对象标识。模块通配符用于发现实例，随后应核对返回的完整名称及数量。若项目预期一个 EDT 实例，实际返回两个，就需要检查是否包含子块或重复导入，不能任取列表中的第一项。

**实例数量算例。** 一个顶层含 `u_cpu/u_edt` 和 `u_dma/u_edt` 两个控制器。通配符返回两项，项目设置 `expected_edt_instances=1`。驱动会在扫描分析前停止，并输出这两个名称。修订项目应明确选择当前物理块，或将预期数量与扫描模式设计一并扩展为两个控制器。单独把预期数量改为 2 还需要检查两个控制器是否共用当前 `scan_mode` 的配置。

## 4.6 规则检查前如何描述时钟和控制

一个单时钟物理块的设置文件可以从下列已核对的命令形式开始。端口必须在设计中存在，已有 DFT 信号应与第一轮处理的设置一致。

```tcl
add_dft_signals ltest_en int_ltest_en ext_ltest_en
add_dft_signals control_test_point_en observe_test_point_en x_bounding_en
add_dft_signals scan_en edt_update -source_node {scan_en edt_update}
add_dft_signals test_clock -source_node test_clock
add_dft_signals edt_clock shift_capture_clock -create_from_other_signals
add_clocks core_clk -period 10ns
add_clocks lbist_shift_clk -period 20ns
set_dft_specification_requirements -logic_test on
report_clocks
report_dft_signals
check_design_rules
```

这段设置首先声明测试信号，再给工具实际时钟来源，最后执行规则检查。`control_test_point_en`、`observe_test_point_en` 和 `x_bounding_en` 将在后面的门级结构中发挥作用，其定义与时钟关系一起参与前置检查。

复位应按有效电平和释放条件分析。若功能寄存器使用低有效异步复位，LBIST 的稳定测试阶段通常需要使该复位不再持续清除状态；若要测试异步置位、复位结构，则需要专门的测试序列。电源隔离和保持控制同样应基于实际电路状态填写，并通过规定的测试序列检查。

跨时钟路径需要同时考虑功能 SDC 和捕获程序。两个异步功能时钟在测试中的脉冲安排需要由捕获程序明确。第 05 章将用 NCP 明确哪些域在何时捕获，第 06 章进一步分析多周期路径与 X-bounding 的关系。

## 4.7 按现象读取检查结果

| 现象 | 首先检查的对象 | 可执行的定位步骤 |
|---|---|---|
| 顶层未建立或模块未解析 | 源文件、参数、库与顶层名称 | 检查读入日志；核对模块定义；确认宏模型和包含文件 |
| 时钟无法控制 | 时钟选择器、门控单元、OCC 入口 | 查看 `report_clocks`；从目标触发器时钟端反向检查控制路径 |
| 异步复位一直有效 | 复位端口、极性、测试控制 | 对照功能波形和测试设置，确定何时清除及释放状态 |
| 未知来源可到达扫描单元 | 非扫描状态、黑盒、主输入、存储器输出 | 定位来源及接收单元，确定旁路、初始化或 X-bounding 方式 |
| ICL 无法贯通 | TAP、SIB、仪器端口、选择条件 | 检查实际实例名称和选择信号；逐段核对访问连接 |
| 预期实例数量不符 | 查询模式、当前层次、重复读入 | 打印完整对象名称；明确本次处理的物理块 |

修改后应重新执行相关规则检查，并查看同一类问题是否消失、是否产生新的结构问题。对于工具无法自动修复的对象，工程设置应解释其实际处理方法。报告中的未处理对象也应保存在运行结果中，供后续故障集合与时序分析使用。

## 4.8 本章练习与答案

**练习 1：设计数据对应关系。** 门级网表由 `rtl_lbist` 综合得到，扫描阶段却用 `read_design packet_core -design_id rtl1 -no_hdl` 导入测试数据。应怎样检查？

**答案。** 首先确认网表的来源和综合导出脚本，再读取同一次 IP 插入的 `rtl_lbist` 元数据。`-no_hdl` 用于导入已有仪器信息，不会重新生成缺少的 IP。检查 EDT、LBIST、OCC 的实际实例与 TCD/ICL 所描述的实例是否一致。

**练习 2：规模计算。** 初始有 1920 个扫描候选寄存器，加入 32 个独立测试点寄存器，计划使用 16 条链，暂忽略其他新增单元。理想均衡后的最长链是多少？

**答案。** 总数为 1952，`1952/16=122`，理想最长链为 122。实际链还受到时钟、边沿、物理限制和附加单元的影响，因此硬件的移位长度应以扫描分析结果为准。本算例只验证容量规划的算术。

**练习 3：环境检查。** `tclsh` 输出 `TESSENT_COMMAND_AVAILABLE 0`，并完成 `environment` 阶段，说明什么？

**答案。** 普通 Tcl 能读取配置和执行驱动的环境检查；当前解释器没有 Tessent 命令。后续工具阶段需要在 Tessent Shell 中运行。本教程本地验证采用的就是这一明确区分。

## 参考资料

[^LB04_FLOW]: Siemens EDA. *Hybrid TK/LBIST Flow User’s Manual*. Software Version 2025.1, Document Revision 36，2025 年 3 月。第 15–24、56–58、69–85、91–94 页。公开保存的原厂文档副本：[完整文本](https://studylib.net/doc/28387858/tshell-lbist-user)。
[^LB04_SHELL]: Siemens EDA. *Tessent Shell User’s Manual*. Software Version 2021.3, Document Revision 23。第 28–40、44–51、121–133、237–253 页。原厂 PDF 的大学教学站副本：[PDF](https://www.lirmm.fr/~virazel/COURS/M2%20-%20HAE926E/Labs/tshell_user.pdf)。
[^LB04_EXPORT]: Siemens EDA. *Hybrid TK/LBIST Flow User’s Manual*, 2025.1, Revision 36，第 175–176 页，[原厂文档副本](https://studylib.net/doc/28387858/tshell-lbist-user)；*Tessent Shell Reference Manual*, 2021.3，第 2982 页，[原厂 PDF 副本](https://www.lirmm.fr/~virazel/COURS/M2%20-%20HAE926E/Labs/tshell_ref.pdf)。
