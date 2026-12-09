# 14 MBIST 图形、保持、修复与时序

[全书目录](../README.md) · [上一章](13_MBIST输入分组与硬件配置.md) · [下一章](15_两遍DC综合与网表交接.md)

## 1. 先读取实际图形规格，再进行精确修改

以 `Patterns(MemoryBist_P1)/TestStep(run_time_prog)/MemoryBist` 为示例路径。设计不同、图形类型不同或工具版本不同，TestStep 名称和控制器实例长名称都可能改变。从 `lab/production` 执行 `./run.sh mbist_pattern_plan`，在独立 TSDB 中生成 `pattern_specification_mbist_org.spec`。从报告获取路径。下面是在当前图形树中所做的设置。

```tcl
set p [create_patterns_specification]
set rel {Patterns(MemoryBist_P1)/TestStep(run_time_prog)/MemoryBist}
set n [get_config_elements $rel -in_wrapper $p -count]
if {$n != 1} {error "Expected one MemoryBist wrapper; found $n"}
set_config_value reduced_address_count -in_wrapper ${p}/${rel} off
report_config_data $p
process_patterns_specification
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 为已插入的测试硬件生成图形规格并保存句柄。 |
| 2 | 保存目标 MemoryBIST 配置的相对路径。模式名称和步骤名称应取自当前设计的规格报告。 |
| 3 | 在当前规格根内统计匹配项。`-count` 提供可用于流程控制的数量。 |
| 4 | 匹配数不是 1 时终止。没有匹配通常需要改正路径，多项匹配需要缩小范围。 |
| 5 | 在指定 wrapper 内关闭地址缩减。核查修改只作用于待测的步骤。 |
| 6 | 输出修改后的图形规格，确认地址范围及其他保持不变的属性。 |
| 7 | 处理当前规格并写出测试图形。完整地址仿真还需校验等待时间、覆盖地址和最终完成状态。 |

`reduced_address_count=on` 使相应 RAM 测试使用缩减地址，适合快速验证访问、选择、启动、少量读写、完成和失败路径。`off` 让指定步骤按配置访问完整地址范围，适合内存深度、地址映射和时序回查。设置只对对应 wrapper 下的步骤生效。对其它 Pass、TestStep、子核、保持图形和修复模式，逐项检查实际方案。工程配置默认关闭地址缩减，为指定步骤生成完整地址的验证图形。制造图形由 `TVAR(mbist,pattern_usage)` 选择。制造图形、生产测试条件与修复流程需明确区分。

**工程复查。** 快速图形通过后，至少用中间地址、地址行列切换和最终地址检查宏参数正确性。在完整地址仿真中插入可控的模型故障，核查报告中对应宏与期待的失败状态。保持测试若缩短等待或缩减地址，只适合连接性复查，不能代替真实保持间隔的验证。

## 2. 配置算法选择、测试过程和等待时间

| 项目 | 配置位置或输入 | 对结果的影响 |
|---|---|---|
| `apply_algorithm`、`apply_operation_set` | 真正生成的 `Patterns(...)/TestStep(...)/MemoryBist/Controller(...)/AdvancedOptions`，所用算法必须已支持 | 影响读写路径、数据背景与操作周期 |
| `procfile_name` | 装机支持且实际存在的 Patterns `AdvancedOptions`，引用测试过程文件 | 影响时序、初始化、端口值及测试平台建立 |
| 初始 `iProc` | 已加载 ICL/PDL，仪器图形或 ATPG 对应的执行入口 | 可驱动初始化寄存器、复位和多级仪器访问 |
| `test_time_multiplier` | 只设置在当前版本支持且实际存在的对应 `AdvancedOptions` 下 | 调整生成过程依据计算时长设置的运行等待或超时，不改变扫描链长度、TCK、控制器频率、地址数或 March 序列 |
| 并行保持测试 | 独立 Patterns 组，对应写入、保持、读取、比较和排程 | 供电状态、等待间隔和数据背景都必须符合目标故障条件 |

需要自定义过程文件、初始化或等待时间时，先查 `report_config_syntax`，确认属性在当前 wrapper 可用。若需延长等待，先根据宏深度、时钟周期、图形读写操作及初始化做一次计算。例如只有当该 wrapper 的基准 200 μs 被乘以 1.1 时，对应等待为 220 μs，真实生成值还应检查时序量化和附加过程。若出现超时，先验证测试时钟、开始命令、捕获时机、并行和芯片状态，再决定是否延长。

**PDL 启动顺序。** 使用 PatternsSpecification 的项目需按版本支持的 `ProcedureStep/iCall` 配置，明确启动是发生在静态 DFT 信号之前还是之后。ATPG 或扫描图形重定向在 Setup 状态使用已加载的 PDL 和 `set_test_setup_icall`，通过 `-append -front` 加入前序列表。不同模式可选择不同启动过程。仿真前检查每个过程是否需要参数、I/O 最终值，以及重复执行是否会改变预期结果。不要同时从不同层重复调用同一个有副作用的初始化。

```tcl
# Example in a supported patterns -scan or -scan_retargeting setup context.
source ./test/chip_startup.pdl
set_test_setup_icall my_startup_sequence -append -front
report_test_setup_icall
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 2 | 装载芯片启动 PDL，使已定义的 `my_startup_sequence` 可供当前设计调用。 |
| 3 | 把启动过程加入测试设置。`-append` 保留已有设置，`-front` 将本过程放在相应调用列表前部。核对与 PLL、复位及其他过程的先后关系。 |
| 4 | 报告当前会话配置的启动调用，确定调用顺序，再检查生成图形是否实际执行该过程。 |

`TVAR(mbist,profile_assignments)` 和 `TVAR(mbist,time_multipliers)` 都接收“已经存在的相对 wrapper 路径 + 参数”。显式选择 `mbist,pattern_targets` 后，程序按唯一性逐个设置。对一个路径未找到或多重匹配时停止生成，避免静默跳过。并行保持、子核和修复模式分配须以真实生成的规格单独记录。

## 3. 保持测试与 BISR 要独立验证

数据保持测试对目标地址写入数据后，在有效供电及指定温度、时钟、控制条件下等待，再读取比较。实际保持测试可能需要多个背景、读写阶段以及宏间并行。并行保持模式可以重叠多颗宏的保持等待，但需要检查总功率、开始和结束的顺序。如果为了调试把候选设为零等待，报告要在验证范围中明确。

修复流程区分三个实体：**MBIST** 负责查出失败，**BIRA** 从失败信息选择可用的冗余行或列，**BISR** 负责传输和装载修复信息。是否可用取决于 Memory TCD 及工艺宏物理提供的冗余资源。对已授权的、可擦写或模型化环境安排如下测试：

1. 无故障，读回无修复或初始映射状态，确认逻辑地址完整可访问。
2. 注入可修复的缺陷，运行检测和分析，检查修复数据、加载和复测，确认只预期的宏产生变化。
3. 注入不可修复的故障组合，确保状态正确报告，避免把检测成功误读为修复成功。
4. 复位与重新加载，记录修复状态在对应电源域的恢复和失效条件。
5. 若使用 fuse，独立验证读写访问、时序和电源控制。真实 fuse 编程属于生产操作，应使用项目提供的正式流程。

对含可修复宏的工程，`TVAR(mbist,bisr_policy)` 可以按本机和项目要求设为 `auto` 或 `on`，由第一遍在 DRC 前调用 `set_dft_specification_requirements -memory_bisr_chain`。之后复查链段顺序文件、跨供电域顺序和宏的真实修复资源。该设置不能凭空增加冗余行列。

不要为了生成 BISR 链假设所有宏都可修复。修复清单应依据实际宏实例、修复端口和生成的报告建立。包含同型号多实例时，按模块名去重会丢实例。保存宏实例表、候选修复清单、链顺序、失效条件和复测结果。

## 4. Multicycle Paths 是硬件/时序方案的一部分

可用的发行版本允许在创建规格时设置 `ControllerOptions/use_multicycle_paths auto` 和周期阈值，例如 `10ns`。此设置是控制器配置的生成策略。应逐一查看已生成控制器的配置、TCK 与控制器时钟关系及其对应的路径例外。应在本机检查 `report_config_syntax`、最终 `Controller(*)/AdvancedOptions`、导出的 SDC 和接口时钟路径，再验证组合和捕获时序。

最常见误用是从属性名直接推断整个 MBIST 时钟域都允许多周期。生产 STA 需要检查具体起点、终点、时钟关系、使能条件和最小延迟，同时保留功能和测试两种模式的完整时序。只给 `set_multicycle_path -setup` 而忽略对应保持关系会改变检查边沿。也不能把生成 SDC 中与 MBIST/TCK 相关的例外复制到不同版本的网表。实际流程应分别查看：

- MBIST 控制器至宏输入、宏输出至比较器的运行路径。
- TCK/IJTAG 访问与 MBIST 功能时钟之间的启动、状态读取和跨域路径。
- ICG、OCC 或 mux 选择，以及门控建立、保持、脉宽和复位恢复/移除。
- 活动频率和停钟策略。仿真中延长等待不会改善负时序裕量。

配套工程设置为 `auto`，周期阈值为 `10ns`。检查每个控制器的最终配置，逐条核对实际路径和工具生成的约束。

## 5. 配套图形阶段及其输入

| 流程动作 | 脚本中的操作 |
|---|---|
| 取得路径 | `mbist_pattern_plan` 在独立 TSDB 中建立 ICL 与初始图形规格，不生成正式交接记录 |
| 应用设置 | `mbist` 从刚提取的 ICL 建图形规格。项目通过 `mbist,commands_after_patspec` 设置 PDL 和过程 |
| 限定地址范围 | `require_cfg` 查询唯一位置，`set_config_value reduced_address_count` 设置 `TVAR(mbist,pattern_targets)` 的实际对象 |
| 生成并仿真 | `process_patterns_specification` 生成图形。可指定模型并运行仿真，逐项检查结果 |
| 准备综合 | `run_synthesis -generate_scripts_only` 完成后登记第一遍结果，交给第 15 章 |

[第一遍实现](../lab/production/block_script/1_bsd_mbist_insert.tcl)和[图形扩展](../lab/production/hooks/mbist_patterns.example.tcl)均提供中文注释。切换完整与缩减地址时分别保存规格和仿真记录。
