# 06 EDT、OCC 与 BIST 集成

[全书目录](../README.md) · [上一章](05_ATPG原理与图形生成.md) · [下一章](07_自顶向下规划与自底向上实现.md)

## 1. 哪个阶段加入哪些硬件

本章采用两次测试 IP 插入的平坦 RTL 流程。两次插入之后进行综合和门级扫描。第一次常部署 MemoryBIST、芯片级边界扫描及相应访问结构。第二次根据已插入的电路和可扫描单元规模部署 EDT 或 Hybrid TestKompress/LogicBIST 以及 OCC。中间需验证存储器和仪器访问。已有 TAP、已有 DFT IP、门级输入和分层设计有不同的加载与配置要求。

![图 3 从项目输入到生产测试的阶段与交付](../figures/03_flow.svg)

| 阶段 | 工程输入 | 生成与复查 |
|---|---|---|
| RTL 第一次插入 | RTL、宏 TCD、pad 模型、引脚与时钟需求 | MemoryBIST/BoundaryScan 与访问 IP。ICL。仪器测试平台 |
| RTL 第二次插入 | 上一设计标识，EDT 通道、OCC 时钟截取点、可选 LBIST | EDT/OCC/LogicBIST 及控制连接。生成 RTL、配套信息 |
| 综合 | 最后阶段的 RTL、生成模块、功能和测试约束 | 映射后的未缝合网表，保留测试端口及命名对应关系 |
| 门级扫描 | 映射网表和先前的 TSDB 描述 | 模式、链、扫描单元、最终门级电路 |
| 图形与仿真 | 扫描配置、故障模型及仪器测试过程 | ATPG 图形、链图形、IJTAG/BIST 图形及仿真结果 |

可在第二次插入后用 `write_design_import_script for_synthesis.tcl -replace` 导出设计加载脚本。检查脚本包含本次 DFT 生成的 RTL、设计源路径和综合所需的库，再在对应的综合环境运行。综合之前先确认是否启用综合工具的扫描单元映射。若最终链由 Tessent 插入，应明确综合是正常映射还是提前替换扫描单元，并将已有扫描结构及约束交给 Tessent。一个阶段保留新增模块和测试信号的加载记录，后续才可以正确提取和连接。

## 2. EDT 的输入解压与响应压缩

一个教学用模 2 线性解压关系为 $v_0=s_0,\ v_1=s_1,\ v_2=s_0\oplus s_1,\ v_3=s_2$。如果测试立方要求 $v_1=1,v_2=0,v_3=1$，方程给出 $s_1=1,s_0=1,s_2=1$，解压结果是 $(1,1,0,1)$。若同时要求 $v_0=0$，就会出现矛盾，因为前三项的线性关系要求 $v_0=1$。可以由 ATPG 调整自由变量、重新安排目标故障、减少同时指定的位或调整压缩资源。工业 EDT 使用随移位持续输入的时序解压结构，这里用一个静态例说明编码可解性。

输出端若对两个链尾做 XOR，正确响应 ((0,0)) 和错误响应 ((1,1)) 都得到 0。若一位是 X，也可能使当前压缩输出无法比较。故障仿真因此要按实际压缩网络、掩码和观察位开展。比较无压缩与 EDT 时，应报告目标故障数、实际覆盖、编码失败、图形数、最长链、数据量与测试时间。

## 3. OCC 如何选择和产生时钟

OCC 通常为每个受控时钟域提供测试脉冲管理。正常模式允许功能时钟通过。移位阶段按测试配置选择低速时钟。快速捕获阶段允许选定功能时钟源提供有限脉冲。在测试平台检查三个问题：开启时钟门控之前的控制是否稳定，扫描使能在捕获边沿前是否完成切换，实际输出脉冲是否正好满足发射与捕获的数量和间隔。

不要把 OCC 生成时钟的 SDC 声明当成硬件已正确工作。要在门级仿真中从时钟源一直查看到受测触发器的时钟，并在测试态 STA 检查脉宽、门控建立与保持、扫描移位保持和高速捕获路径。

## 4. 实际 Tcl 入口

以下为按章节使用的项目模板，和可从独立映射网表启动的平坦脚本分开。先在项目 Shell 初始化变量和对象，再逐阶段运行。

- [30_rtl_pass1.example.tcl](../lab/tcl/30_rtl_pass1.example.tcl) 的 `setup1` 指定设计级别、所需 DFT 能力、时钟、复位、pad 功能和存储器识别。调试时先生成并报告 `DftSpecification`，逐个检查内存接口、TAP 或 IJTAG 主机、控制器和供电条件。
- [31_rtl_pass2.example.tcl](../lab/tcl/31_rtl_pass2.example.tcl) 读取 `rtl1`，`setup2` 补运行时钟与 DFT 信号，`edits2` 根据本机配置语法写入控制器、截取点与通道连接。如果加入 Hybrid，SIB 列表和 wrapper 对象需与启用的 Hybrid 配置匹配。
- [32_edt_scan.example.tcl](../lab/tcl/32_edt_scan.example.tcl) 在综合后导入 `rtl2` 的配套数据，用工程实际的 EDT 实例创建扫描模式，再分析和插入链。

[配套 MBIST 核设置](../lab/tcl/setup_mbist_block.example.tcl) 和 [EDT/OCC 配置](../lab/tcl/edits_edt_occ.example.tcl) 提供可以按项目修改的片段。配置片段示例先建立 OCC 控制器。以下写法适用于支持该 OCC 配置对象的会话。将 `core_clock_node` 替换为已确认的截取点，该对象所处分类和适用的端口形式以工具报告为准：

```tcl
set spec [create_dft_specification -sri_sib_list {occ edt}]
read_config_data -in $spec -from_string {
    OCC {
        ijtag_host_interface : Sib(occ);
    }
}
set c [add_config_element OCC/Controller(core0) -in $spec]
set_config_value clock_intercept_node -in $c $core_clock_node
report_config_data $spec
process_dft_specification -validate_only
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 生成本遍的 DFT 规格并将句柄保存到 `spec`。`-sri_sib_list` 指定 OCC、EDT 所用仪器访问分段。 |
| 2 | 把大括号中的配置文本读入 `spec`。这是工具规格语法，内部的属性行不作为独立 Tcl 命令执行。 |
| 3 | 开始设置 OCC 的配置对象。 |
| 4 | 将 OCC 关联名为 `occ` 的 SIB，可在 IJTAG 网络中访问对应仪器。 |
| 7 | 在 `OCC` 下增加名为 `core0` 的控制器，并保留其配置句柄。 |
| 8 | 把项目中核对过的时钟截取点写入 `clock_intercept_node`。后续验证时从该节点检查实际时钟扇出。 |
| 9 | 输出当前配置，核对访问分段、控制器和时钟节点。 |
| 10 | 仅验证配置，先检查路径与属性，然后再另行处理正式插入。 |

该片段只演示 OCC 配置树。要真正插入 EDT，应补齐 `EDT/Controller` 的链数、最长链范围、输入输出通道及指定连接，核对 `report_config_syntax` 和 `report_config_data`。手册的共享引脚示例使用辅助端口数据，并在第一次插入时建立相应逻辑。专用引脚、核级压缩和 SSN 的连接分别按对应接口配置。确认准确的工艺对象后，再执行 `process_dft_specification`。

## 5. BIST、JTAG 与 IJTAG 的交叉检查

| 对象 | 怎样接入 | 应验证 |
|---|---|---|
| MBIST 控制器及存储器接口 | 访问寄存器或控制接口，宏隔离与时钟 | 宏实例全部识别，按所选算法写读，比较时刻正确 |
| BISR | 失败记录、冗余资源分配及修复加载 | 可修复与不可修复情形，复测，复位后的修复数据 |
| LBIST | 扫描链、PRPG、MISR、时钟和访问控制 | X 来源、屏蔽影响、最终卸载、无故障签名 |
| TAP 和边界扫描 | 器件引脚及边界寄存器，必要时连接 IJTAG | 指令、初态、引脚驱动和读回、退出后的功能行为 |
| IJTAG 网络 | ICL 描述网络，PDL 描述仪器操作，SIB 控制段选择 | 选中段后长度与顺序、寄存器读写及关闭后状态 |

典型仪器验证使用 `extract_icl`、`create_patterns_specification`、`process_patterns_specification` 产生访问和验证图形。仿真需把所有对应单元与存储器模型加入同一次配置，然后运行并检查结果。[仪器仿真 Tcl](../lab/tcl/simulate_ijtag.example.tcl) 给出上述验证调用。ATPG 的测试图形和仪器访问图形覆盖的对象不同，需分别验证。
