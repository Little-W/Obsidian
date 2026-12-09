# 16 边界扫描接口与 EDT、OCC 联合插入

[全书目录](../README.md) · [上一章](15_两遍DC综合与网表交接.md) · [下一章](17_Scan与ATPG工程实操.md)

## 1. 芯片顶层与物理块的工作分工

| 阶段 | 芯片顶层 | 物理块 |
|---|---|---|
| 第一遍 | 已有 I/O pad 和 TAP 方案，指定端口功能与排除项，集成子核和顶层存储器 | 将本块的宏接入 MBIST 与层次仪器访问，交付核心模型 |
| 第二遍 | 为顶层逻辑及相关核外模式组织 EDT、OCC 和数据交付 | 建立块内部和外部模式需要的压缩器及局部时钟控制 |
| 扫描与图形 | 顶层链、核间互连、顶层重定向。按需加入 SSN | 核内 ATPG、外部模式和 graybox |
| 仿真 | 对完整网表执行访问、初始化、捕获和卸载 | 验证各模式的本核机制与端口，提供可复用结果 |

`design_wrapper` 是团队的角色标签。Tessent 实际使用 `set_design_level chip` 或 `physical_block`，是否生成 BoundaryScan 另由测试需求和真实端口定义决定。普通子块无需重复建立芯片 TAP。若设计已有 TAP，实现选择、指令译码与数据寄存器关系需独立确认。不能将既有 TAP 与自动生成 TAP 简单并联驱动 TDO。

## 2. 功能引脚复用给 EDT

![图 7 共用 pad 的配置分两遍](../figures/07_shared_pads.svg)

本例将 4 个功能引脚用作 EDT 输入，另 4 个用作 EDT 输出，并把 `scan_en`、`test_clock`、`edt_update` 加到辅助输入端口列表。边界扫描里先准备相应的 `AuxiliaryInputOutputPorts`，再在第二遍用 `get_auxiliary_pins` 查询生成对象并接入 `EDT/Controller/Connections`。使用专用 EDT 引脚的方案不依赖复用 pad 的辅助 mux，应直接连接具有正确方向的端口。引脚的顺序就是测试机通道的映射顺序，不能用排序改变 EDT 输入或输出次序。去重/验证只用于确认信号没有重复。

两遍之间的连接必须使用同一组逻辑信号与物理引脚表。第一遍还应处理 TAP、时钟、复位和不允许添加边界单元的端口。对确认不应插入边界扫描单元的端口，可设置 `set_boundary_scan_port_options ... -cell_options dont_touch`。应按项目的数据方向、IO Cell Type、三态控制与标准要求决定 `sample`、`clock` 或保持不修改。排除端口会改变该模式的覆盖和可见性。`max_segment_length_for_logictest=80` 是边界扫描用于逻辑测试相关分段的配置，不能读作每条 EDT 内部扫描链最多 80 个单元。

```tcl
# First pass: use exact configured pads and directions.
read_config_data -in ${dftspec}/BoundaryScan -from_string {
    AuxiliaryInputOutputPorts {
        auxiliary_input_ports : scan_en, scan_clk, edt_update, edt_in0;
        auxiliary_output_ports : edt_out0;
    }
}
# Second pass: resolve the generated auxiliary pin before connecting channel 1.
set ch1 [get_single_name [get_auxiliary_pins {edt_in0} -direction input]]
set_config_value port_pin_name \
    -in_wrapper ${spec}/EDT/Controller(c0)/Connections/EdtChannelsIn(1) $ch1
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 2 | 在第一遍 DFT 规格的 `BoundaryScan` 下读取辅助端口配置文本。 |
| 3 | 声明辅助输入与输出的配置块，使复用 pad 可以连接到测试逻辑。 |
| 4 | 罗列作为 EDT 数据或控制输入的功能引脚。实际项目为所有复用输入填写同样的方向信息。 |
| 5 | 罗列可从内部向外驱动的 EDT 输出复用引脚。检查输出使能和退出测试时的状态。 |
| 9 | 在第二遍按输入方向查询 `edt_in0` 生成的辅助节点，取得唯一名称后保存到 `ch1`。名称与当前设计的端口清单对应。 |
| 10–11 | 在第二遍规格的 `EdtChannelsIn(1)` wrapper 中设置 `port_pin_name`，令 EDT 的第一个输入通道接到查询出的节点。续行中的 `-in_wrapper` 指定属性所属对象。 |

此段是命令示意，`Connections/EdtChannelsIn(1)` 等 wrapper 由第二遍 EDT 规格提供。模板查路径并设置所属对象。对输入、输出、扫描使能和 EDT 更新分别保存映射表。验证时观察功能模式无异常驱动或附加延迟失控，测试模式有正确 OE，退出可恢复功能。

## 3. 400 条内部链与 4+4 条外部通道怎样使用

`scan_chain_count=400` 是 EDT 控制器对应的目标内部链数。4 个输入和 4 个输出通道分别向解压和压缩结构提供接口。400/4=100 是某方向上的数量比，向量实际压缩率由指定比特密度、控制周期、观测掩码、额外图形和时序决定。若有 40,000 个可自由配置、单域的扫描单元，400 条链的最长链下界为 100。多时钟边沿、供电域、固定扫描段、wrapper 和控制器子链都会增加限制。

配套项目给出 `longest_chain_range={85 115}` 的教学配置。先估算时钟域分配与有效候选数，再在 DFT 规格报告、已分配链报告和最终链报告中分别检查。测试点会增加扫描单元或观察路径，改动测试点数量后重新核查 EDT 能力、最长链、覆盖率、面积和时序。

## 4. OCC 截取点和快速捕获

`TVAR(occ,clock_intercepts)` 的每一行是控制器名与真实截取点。例如 `{occ_mem_clk clk_mem}` 是教学对象，实际工程通常用时钟树或生成网络中的已确认节点。选点先区分参考时钟、PLL 输出、功能 mux 出口、ICG 输入和扫描分支，明确 OCC 要控制哪个域。检查同一处插入是否影响旁路时钟、宏接口、时钟域关系和低功耗。

```tcl
set w [add_config_element OCC/Controller(c_core) -in $spec]
set_config_value clock_intercept_node -in $w $clock_intercept
report_config_data $spec
process_dft_specification -validate_only
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 在当前规格中创建 `c_core` OCC 控制器，并保存该 wrapper 的句柄。 |
| 2 | 将已核实的 `$clock_intercept` 写为控制器的时钟截取点。 |
| 3 | 输出完整规格，核查控制器、截取点和其他控制器所选域。 |
| 4 | 仅运行规格校验。正式插入后还需验证 OCC 的移位模式与快速捕获波形。 |

需用实际捕获过程验证低速移位、高速 LOC、时钟域之间的隔离及切换顺序。若项目配置了向量使用低速 OCC 的调试模式，应保留独立模式名。低速 OCC 调试能够验证控制和连线，但不能充当高频转换检测结果。

## 5. 配置并运行 EDT 与 OCC

在 `lab/production/` 运行。先完成第一遍插入和 `dc_mbist` 网表交接。脚本读取 `TVAR(edt,input_netlist)` 及 `rtl_mbist` 数据，并检查第一遍交接记录。第二遍完成后执行 `dc_edt`，将合并网表交给 Scan。

```bash
./run.sh edt_plan
./run.sh edt
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | `run.sh` 启动当前阶段的 Tessent 会话并记录日志，`edt_plan` 在规格检查后结束。 |
| 2 | 同一入口在 `edt` 模式执行正式插入、提取 ICL 并保存结果。先检查计划报告，再使用独立日志和目录。 |

| 配置项 | 教学值 | 设置依据与检查方法 |
|---|---|---|
| `edt,scan_en`、`edt,test_clock`、`edt,edt_update` | `scan_en`、`scan_clk`、`edt_update` | 分别指定移位使能、移位时钟来源和 EDT 更新控制。检查在当前设计层级能够解析且分别连接到对应 DFT 信号 |
| `edt,channel_in`、`edt,channel_out` | `edt_in0` 至 `edt_in3`、`edt_out0` 至 `edt_out3` 各拆成四个独立元素 | 以测试机引脚分配为准。列表第 1 个元素绑定索引 1，不受总线位号方向影响 |
| `edt,input_channel_count`、`edt,output_channel_count` | 各 4 | 与两个列表分别核对。输入数和输出数可独立设置 |
| `edt,scan_chain_count`、`edt,longest_chain_range` | 400、`{85 115}` | 先清点可扫描单元，再考虑域间限制。配置 400 条链且 115 单元上限，名义上最多容纳 46,000 个链单元，实际可用容量还受分区影响 |
| `edt,shared_pad_channels` | 块级 `no`，芯片复用 `yes` | 设 `yes` 时，第一遍必须已生成辅助连接。对每条通道核查选中的辅助节点与 IO 驱动方向 |
| `occ,clock_intercepts` | `{{occ_mem_clk clk_mem}}` | 每行是控制器 ID 和一个时钟截取点。多域项目中逐项核对正常时钟与测试时钟经过该节点后的扇出 |
| `edt,commands_before_drc` | Tcl 文件列表 | 在顶层设计与 DFT 信号装载之后执行，适合设置经过设计核查的复位、时钟门控和模式条件 |
| `edt,commands_after_dftspec` | Tcl 文件列表 | 在 EDT 通道与 OCC 已配置后执行。脚本中用 `$dftspec` 访问当前规格对象 |
| `config,dc_launcher_edt`、`config,dc_merged_edt` | 可留空 | 当第二遍启动脚本或合并网表的位置不同于默认路径时填写 |

下面是专用 EDT 引脚的配置节选，写入 `top_setup.tcl`。复用功能引脚时按第 2 节准备第一遍辅助接口，再设置 `edt,shared_pad_channels`。

```tcl
set TVAR(edt,shared_pad_channels) no
set TVAR(edt,channel_in) {{edt_in0} {edt_in1} {edt_in2} {edt_in3}}
set TVAR(edt,channel_out) {{edt_out0} {edt_out1} {edt_out2} {edt_out3}}
set TVAR(edt,input_channel_count) 4
set TVAR(edt,output_channel_count) 4
set TVAR(edt,scan_chain_count) 400
set TVAR(edt,longest_chain_range) {85 115}
set TVAR(occ,clock_intercepts) {{occ_mem_clk clk_mem}}
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 告知第二遍使用直接端口连接，无需查询由边界扫描生成的辅助节点。 |
| 2 | 按物理测试接口顺序登记四个输入。列表第一项接 EDT 输入 1。 |
| 3 | 按测试接口顺序登记四个输出。后续以这一顺序确认响应压缩的输出通道映射。 |
| 4 | 声明 EDT 有四个输入通道。项数必须与第 2 行一致。 |
| 5 | 声明 EDT 有四个输出通道。项数必须与第 3 行一致。 |
| 6 | 给这一个 EDT 控制器分配 400 个目标内部扫描通道。在 Scan 阶段检查各域实际接入的链数。 |
| 7 | 提供最长链的设计范围，分别输入下界和上界。分析后对照真实最长链，必要时重新分配各域。 |
| 8 | 为 OCC 登记控制器 `occ_mem_clk` 和时钟截取点 `clk_mem`。应在当前设计中核实该节点与实际受测寄存器的连接。 |

### 5.1 加载同一设计的两个组成部分

[EDT 与 OCC 实现脚本](../lab/production/block_script/2_edt_occ_insert.tcl)首先确认第一遍完成记录和 `rtl_mbist` 的 TSDB。随后选择上下文并分别读取模型、设计及 DFT 数据。门级路径使用 `read_verilog $mapped` 和 `read_design $top -design_id rtl_mbist -no_hdl`。前者读入合并后的当前网表，后者读入 ICL、PDL、TCD 等 DFT 数据而不重复载入 HDL。过时网表即使能展开，也可能缺少 ICL 引用的 DFT 寄存器或辅助端口。

`set_current_design $top` 选定当前顶层后，`set_design_level` 应用项目的芯片或物理块角色。`set_dft_specification_requirements -logic_test on` 开启这一遍的逻辑测试需求。`add_dft_signals ... -source_nodes` 按 `scan_en`、`test_clock`、`edt_update` 的顺序建立控制与端口的对应。复用引脚时核查工具报告中的实际辅助连接。执行项目 DRC 设置后，用 `check_design_rules` 检查设计，并将实际信号连接保存在 `dft_signals_edt.rpt`。

### 5.2 在一份规格中配置两类硬件

`create_dft_specification -sri_sib_list {occ edt}` 建立规格并请求两个仪器访问分段。脚本把生成时的树保存为 `DftSpecification_edt.spec.1`。`read_config_data` 写入 OCC 和 EDT 的访问关系，以及 EDT 的链长范围、链数和通道数。每个 OCC 控制器由 `add_config_element` 建立后设置其 `clock_intercept_node`。两个硬件属于同一遍插入，EDT 控制图形数据，OCC 控制时钟，两者分别配置。

EDT 输入、输出按两个方向循环。`incr i` 将 Tcl 列表中的第一个端口映射为配置树中的通道 1。若 wrapper 数为零，脚本在 `Connections` 下添加对应项。`require_cfg` 在写入 `port_pin_name` 前检查路径恰好匹配一个对象。改动端口时，同时比较前一遍辅助引脚、这一遍的规格和后续测试机引脚表。

### 5.3 核查规格、写入硬件并交接

`report_config_data` 将应用后的树写入 `DftSpecification_edt.spec.2`。`process_dft_specification -validate_only` 先检查配置，计划阶段在此结束。正式阶段再执行 `process_dft_specification`，生成并插入硬件，然后执行 `extract_icl`，提取当前设计的 IJTAG 连接描述。保存第二遍输出并进行综合，核查最终映射网表保留 EDT、OCC 与相关控制端口，再把网表路径登记为 `TVAR(edt,mapped_netlist)`。扫描插入使用这个网表，不使用 `edt,input_netlist`。

| 观察结果 | 处理方法 |
|---|---|
| 通道 1 能解析却对应错误总线位 | 对比列表首项、`EdtChannelsIn(1)` 和测试机通道映射，按实际顺序调整列表 |
| 复用引脚查不到辅助节点 | 检查第一遍是否生成相同名称与方向的辅助端口，以及门级网表与 TSDB 是否来自同一次实现 |
| OCC 能插入，但目标域没有捕获脉冲 | 确认参考时钟、截取点、门控使能和捕获选择。逐级观察参考时钟、OCC 输出和寄存器时钟引脚 |
| 规格通过，后续扫描链数量或长度异常 | 检查第二遍合并网表、扫描分区和实际链报告，再决定修改 EDT 数量或链长范围 |

下一步先完成[综合交接](15_两遍DC综合与网表交接.md)，再进入 [Scan 与 ATPG](17_Scan与ATPG工程实操.md)。
