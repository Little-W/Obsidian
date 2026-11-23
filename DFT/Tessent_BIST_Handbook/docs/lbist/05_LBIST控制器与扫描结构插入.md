# 05　LBIST 控制器与扫描结构插入

本章完成两项相互衔接的工作：先在 RTL 层建立混合 EDT/LBIST 硬件、访问接口和捕获控制，再在综合后的网表中加入测试点、X-bounding 和扫描连接。理解两项工作之间的数据传递，才能正确解释链长、计数器能力和最终可执行图形。

![Tessent BIST 插入、综合和测试生成的阶段关系](../../assets/common/02_integrated_flow.svg)

## 5.1 从测试任务分解硬件职责

一次逻辑自测试需要产生输入、移动状态、施加捕获时钟、累积响应，并向外部提供结果。混合架构让 EDT 与 LBIST 共用部分数据通路，控制方式随测试模式改变。Siemens 的公开架构资料说明了这种共享关系；具体生成结构由 DFT 配置决定。[^LB05_PRODUCT]

| 结构 | 本章关注的职责 | 配置或验证入口 |
|---|---|---|
| EDT/混合数据通路 | 驱动扫描链，压缩扫描输出，参与 PRPG/MISR 功能 | `EDT/Controller/LogicBistOptions` |
| LogicBIST 控制器 | 移位、暂停、捕获、图形计数和状态转换 | `LogicBist/Controller` |
| OCC | 将所选测试时钟转换为受控的捕获脉冲 | `OCC/Controller` |
| NCP 选择与译码 | 将捕获程序选择映射到规定的时钟操作 | `LogicBist/NcpIndexDecoder` |
| IJTAG 访问结构 | 配置控制器，启动测试，读取状态与签名 | SIB、ICL、PDL 和生成图形 |
| 扫描与测试点 | 将内部状态变为可控、可观察的测试对象 | 门级分析及 `insert_test_logic` |

一个 `Controller(main)` 的名字只在所属 wrapper 中具有意义。`EDT/Controller(main)` 和 `LogicBist/Controller(main)` 描述不同结构。工程记录应保存完整配置路径；网表中的实际模块、实例名称则从插入结果查询。

## 5.2 硬件能力与运行参数怎样对应

硬件生成时必须预留计数范围和访问能力。随后某次测试可以在这些能力内选择运行参数。例如，控制器能容纳较大的图形计数，最初调试仍可以只运行 256 个图形；支持 256 个移位周期的硬件，也可能按当前扫描结构运行 128 个移位周期。

需要同时保存三个数：规划值、生成结构支持的范围、最终运行值。规划值用于控制规模；生成范围限定硬件能力；最终值由实际扫描结构及测试图形确定。后续改变链结构时，至少应重新检查最终值和预期签名。

本实验配置片段位于 [hybrid_single_clock.dftspec](../../labs/lbist_tessent/config/hybrid_single_clock.dftspec)。其中的 `ShiftCycles`、`CaptureCycles`、`PatternCount`、`WarmupPatternCount` 和 `LogicBistOptions` 均来自已核实的配置接口。[^LB05_CONFIG]

```text
LogicBist {
  ijtag_host_interface : Sib(lbist);
  Controller(main) {
    pre_post_shift_dead_cycles : 8;
    ShiftCycles { max : 256; hardware_default : 128; }
    CaptureCycles { max : 8; }
    PatternCount { max : 65535; hardware_default : 256; }
    WarmupPatternCount { max : 128; }
    SingleChainForDiagnosis { present : on; }
    Connections { shift_clock_src : lbist_shift_clk; }
  }
  NcpIndexDecoder {
    Ncp(core_pair) {
      cycle(0) : OCC(core_clk);
      cycle(1) : OCC(core_clk);
    }
  }
}
```

该片段用于教学中的单时钟域捕获方案。`lbist_shift_clk` 是实际连接对象；`OCC(core_clk)` 引用同一配置中名为 `core_clk` 的 OCC 控制器。`core_pair` 是捕获程序名称，应出现在后续故障仿真的 NCP 设置中。硬件默认移位长度 128 必须与最终扫描结构检查结果相容。

`SingleChainForDiagnosis` 为后续定位提供硬件能力。只有在产品确实需要相应诊断方式时，才应将其列入面积与访问需求。控制器链模式 CCM 用于测试测试硬件本身，它还需要相应控制、扫描段和独立图形；第 06 章说明它与受测逻辑覆盖率的关系。

## 5.3 配置 EDT 和链容量

与上述 LogicBIST 配置配套的 EDT 片段为：

```text
EDT {
  ijtag_host_interface : Sib(edt);
  Controller(main) {
    longest_chain_range : 64, 128;
    scan_chain_count : 16;
    input_channel_count : 2;
    output_channel_count : 2;
    LogicBistOptions {
      misr_input_ratio : 1;
      chain_mask_register_ratio : 1;
    }
  }
}
```

设最终待连接扫描单元数为 $F$，计划链数为 $K$，忽略时钟分组等约束时，最长链下界为：

$$
L_{\mathrm{ideal}}=\left\lceil\frac{F}{K}\right\rceil.
$$

**容量算例。** 1920 个功能扫描单元加 32 个独立测试点单元，共 1952 个。16 条链的理想长度为 122。按平均长度计算，规划上界 128 为每条链保留了 6 个单元的容量。实际分配还受到时钟和边沿限制。若扫描分析返回一条长度 133 的链，应检查该链所属时钟域的单元数与可用链数。

更具体地，假设域 A 有 1500 个单元、分到 12 条链，域 B 有 452 个单元、分到 4 条链。两域理想最长链分别为 125 和 113，整体下界为 125。如果为 A 分配 11 条、为 B 分配 5 条，A 的下界变成 `ceil(1500/11)=137`，超过 128。总链数保持 16，域内分配仍会明显改变最长链。

`misr_input_ratio` 参与 MISR 输入压缩结构的选择，应通过实际配置及生成 RTL 核对结果。`chain_mask_register_ratio` 则规定一个掩码位控制多少条扫描链。对于 16 条链，采用每位控制 4 条链的分组方式，会将这部分掩码存储需求从 16 位减至 4 位；若组内一条链必须屏蔽，其余三条也随之屏蔽。需要用故障仿真检查这种结构变化造成的观察损失。[^LB05_MASK]

## 5.4 OCC、NCP 与捕获窗口

OCC 控制实际捕获脉冲；NCP 描述捕获程序；LBIST 控制器为整个捕获过程提供时间窗口。三者的计数单位应分别说明。

```text
OCC {
  ijtag_host_interface : Sib(occ);
  capture_trigger : capture_en;
  static_clock_control : both;
  Controller(core_clk) {
    clock_intercept_node : core_clk;
  }
}
```

`clock_intercept_node` 指向需要由 OCC 控制的时钟对象。`capture_trigger` 和静态控制方式决定捕获请求如何进入 OCC。多 NCP 场景需要检查 NCP 选择与 OCC 并行控制的连接；只有一个 NCP 时，也仍需要定义其捕获动作。所用 OCC 类型及其支持模式应从安装资料核对。[^LB05_CLOCK]

**时间窗口算例。** 设 LBIST 控制器时钟周期为 20 ns，功能捕获时钟周期为 10 ns，希望产生两个捕获脉冲。测试计划为捕获阶段分配 8 个控制器周期，即 160 ns。若电路分析估计触发采样与同步最坏需要 40 ns，两次捕获需要 20 ns，剩余 100 ns 可供阶段转换及设计规定的间隔。这个预算只说明窗口容量；应在门级波形中确认实际脉冲全部发生在捕获状态内。

因此，下面的两个设置描述不同层面的内容：

```tcl
set_lbist_controller_options -capture_procedures {core_pair 100}
set_external_capture_options -fixed_cycles 8
```

第一条选择捕获程序及使用比例，第二条定义相对于控制器时钟的捕获窗口长度。把 NCP 中两个有效捕获脉冲直接解释为只需要两个慢时钟周期，会遗漏触发与同步延迟。

**两种 NCP 的比例算例。** 若域 A 的程序占 75%，域 B 的程序占 25%，在一个 256 图形的调度周期中，理想计数分别为 192 和 64。实际硬件按所生成的 NCP 译码顺序调度，故障仿真必须使用相同程序名称和顺序信息。比例总和为 100 只检查输入完整性，时钟行为还要通过生成的 NCP 数据核对。

## 5.5 从配置检查到 IP 生成

在完成第 04 章的工程设置后，先运行检查阶段：

```bash
BIST_SITE=/project/dft/site_setup.tcl BIST_STAGE=ip_inspect \
    tessent -shell -dofile scripts/run_lbist.tcl
```

该阶段读取设计、设置时钟和 DFT 信号、执行规则检查、创建配置对象，并报告语法和实际内容。随后将已核对的文件填入 `ip_config`，运行 `BIST_STAGE=ip`。

驱动在生成阶段执行的核心命令如下。这里的文件与对象由工程配置提供：

```tcl
set spec [create_dft_specification -sri_sib_list {occ edt lbist}]
read_config_data $ip_config -in_wrapper $spec -replace
report_config_data $spec
process_dft_specification
extract_icl
write_design_import_script $synthesis_import_script -replace
```

先查看最终配置，再处理它，有助于发现控制器遗漏、错误层次或默认设置与预期不符。`extract_icl` 和设计导出产生后续阶段需要的访问描述及设计输入；导出脚本并未执行综合。综合工具需要另行读取工艺库、约束和设计文件，第 08 章给出交接内容。

处理完成后，至少核对以下结果：目标 EDT、LogicBIST 和 OCC 实例数量；实际时钟与控制连接；生成的计数范围；配置保存位置；ICL/PDL/TCD 文件；供综合使用的设计文件清单。若工程已有 MBIST mini-OCC，应检查它在此阶段是否作为真实 core instance 纳入相关测试设置。

## 5.6 在综合后的网表中完成扫描结构

门级插入需要同时读取综合网表和先前 RTL 插入的测试数据：

```tcl
set_context dft -test_points -scan -no_rtl -design_id gate_scan
set_tsdb_output_directory /project/dft/tsdb
read_cell_library /project/lib/tessent/standard_cells.tcelllib
read_verilog /project/synth/packet_core.vg
read_design packet_core -design_id rtl_lbist -no_hdl
set_current_design packet_core
```

`read_verilog` 提供综合后的结构，`read_design ... -no_hdl` 提供相应仪器描述。这样能够保持测试结构与实际门级实例之间的联系。若综合改变了名称，应使用工具支持的名称对应处理流程，并重新检查 TCD 与 ICL 中的实例关系。

在合并上下文中，后续顺序为测试点分析、X-bounding、扫描分析、统一插入。工具公开流程明确支持这一方式。[^LB05_INSERT]

```tcl
set_test_point_types lbist_test_coverage
set_test_point_analysis_options \
    -total_number 32 \
    -pattern_count_target 1024 \
    -test_coverage_target 95 \
    -minimum_shift_length 64
set_system_mode analysis
analyze_test_points
analyze_xbounding
set edt [get_instances -of_module *_edt_lbist_*]
add_scan_mode lbist_chains -edt $edt
analyze_scan_chains
write_test_point_dofile -replace -output_file test_points.dofile
insert_test_logic
```

这里的 95% 是分析目标，32 是测试点预算，1024 是评估图形数量。插入完成后需要重新执行故障仿真得到实际结果。`minimum_shift_length` 应与预期扫描长度相容；启用 OST 时，这个参数对分析过程尤为重要。

如需 wrapper 分析，应按实际层次测试方案加入对应步骤。为避免测试点进入 EDT、LBIST 或 OCC 的控制资源，应根据真实实例选择排除对象；对明确不转换为扫描的状态单元，还应在分析前指定其非扫描属性。

## 5.7 观察链与普通扫描链

启用 OST 时，测试点不仅在捕获阶段观察电路，还能在扫描移动期间积累响应。配置文件中的 `enable_ost` 会使配套脚本调用：

```tcl
set_test_point_analysis_options -capture_per_cycle_observe_points on
```

IP 阶段还需建立 `capture_per_cycle_static_en` 等相应控制。观察单元应按照工具给定的结构连接到独立观察链，后续故障仿真与图形生成使用同一结构。具体单元级工作原理见本篇前面的 LBIST 原理章节；本章关注其工程输入和连接检查。[^LB05_OST]

链长的变化会同时改变测试时间、移位期间的刺激轨迹和响应累积过程。新增或减少一个观察单元后，应重新检查扫描连接、故障仿真和签名。仅保留原来的最终签名会丢失它与扫描结构的对应关系。

## 5.8 插入后的定位顺序

**控制器存在，扫描链数量异常。** 先确认扫描模式关联了正确 EDT 实例，再查看实际扫描候选、非扫描单元和时钟分组。检查测试点新增单元是否已经计入。最后再评估链数和长度上限是否合理。

**捕获后全部链出现错误。** 观察最后一个移位脉冲、扫描使能变化、OCC 的第一和最后捕获脉冲。若捕获脉冲延伸到下一移位阶段，重点检查捕获窗口；若根本没有捕获脉冲，检查 NCP 选择和 OCC 使能。

**局部结构无法识别。** 把 `get_instances` 的返回名称与综合输出逐一比较。若 RTL 阶段的 ICL/TCD 与另一版网表混用，应恢复同一组设计数据，再执行规则检查。实例名称匹配之后，仍需核对端口连接与控制功能。

## 5.9 本章练习与答案

**练习 1。** 16 条扫描链使用每位控制 4 条链的掩码，一个被屏蔽组占扫描链数的比例是多少？

**答案。** 一个组含 4 条链，比例为 `4/16=25%`。相应观察损失应按该组所承载的响应及故障传播分析，不能只从链数推算故障数量。

**练习 2。** 两个时钟域分别有 1500、452 个扫描单元，总共允许 16 条链，链长规划上限为 128。分配 11/5 和 12/4 哪个满足理想容量要求？

**答案。** 11/5 得到最长链下界 137，超出上限；12/4 得到 125 和 113，满足理想容量要求。实际物理限制和附加单元还需扫描分析确认。

**练习 3。** 修改 NCP 后，RTL 文件未变，是否需要重新保存故障仿真数据？

**答案。** 需要。NCP 决定捕获轨迹；新的捕获条件可能改变检测集合和 MISR 响应。应保存新的模式、故障仿真结果和图形配置，并检查硬件支持所需 NCP。

## 参考资料

[^LB05_PRODUCT]: Siemens. *Tessent LogicBIST* 产品说明，访问于 2026-11-20。[官方页面](https://www.siemens.com/en-us/products/ic/tessent/test/logicbist/)；另见 2024-01-30 的原厂流程介绍：[Enhance Test Time and Quality with Tessent Hybrid TestKompress/LogicBIST](https://blogs.sw.siemens.com/xcelerator-academy/2024/01/30/enhance-test-time-and-quality-with-tessent-hybrid-testkompress-logicbis/)。
[^LB05_CONFIG]: Siemens EDA. *Tessent Shell User’s Manual*, 2021.3, Revision 23，第 237–241 页；*Hybrid TK/LBIST Flow User’s Manual*, 2025.1, Revision 36，第 56–60 页。[Shell 原厂 PDF 副本](https://www.lirmm.fr/~virazel/COURS/M2%20-%20HAE926E/Labs/tshell_user.pdf)；[Hybrid 手册副本](https://studylib.net/doc/28387858/tshell-lbist-user)。
[^LB05_MASK]: Siemens EDA. *Tessent Shell Reference Manual*, 2021.3，`DftSpecification` 中 `chain_mask_register_ratio` 的定义，第 3684 页。[原厂 PDF 副本](https://www.lirmm.fr/~virazel/COURS/M2%20-%20HAE926E/Labs/tshell_ref.pdf)。
[^LB05_CLOCK]: Siemens EDA. *Hybrid TK/LBIST Flow User’s Manual*, 2025.1, Revision 36，第 30–32、143–146 页，NCP、捕获窗口与 OCC 说明。[原厂文档副本](https://studylib.net/doc/28387858/tshell-lbist-user)。
[^LB05_INSERT]: 同上，第 69–73、175–176 页，合并门级插入上下文及调用顺序。[原厂文档副本](https://studylib.net/doc/28387858/tshell-lbist-user)。
[^LB05_OST]: Siemens Digital Industries Software. *Reduce in-system test time and boost test quality with Tessent LBIST-OST*，第 3–5 页。[官方白皮书 PDF](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/2IJXIZKhBf093W1APtNQrn/en-US/Siemens-SW-LBIST-OST-optimizes-in-system-test-time-WP-82989-C5.pdf)。
