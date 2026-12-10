# 16 边界扫描接口与 EDT、OCC 联合插入

[全书目录](../README.md) · [上一章](15_两遍DC综合与网表交接.md) · [下一章](17_Scan与ATPG工程实操.md)

## 1. 明确芯片顶层与物理块的分工边界

在多阶段工程中，芯片顶层（Chip Top）和物理块（Physical Block）各自承担不同的测试集成任务。下表梳理了两者在四个主要阶段的工作分工：

| 工程阶段 | 芯片顶层（`chip`）的主要任务 | 物理块（`physical_block`）的主要任务 |
|---|---|---|
| 第一遍插入 | 基于已有 I/O Pad 与 TAP 方案，配置端口功能及排除项，集成子核与顶层存储器 | 将本块内部的存储器宏接入 MBIST 与层次化测试访问网络，交付子核模型 |
| 第二遍插入 | 为顶层逻辑及核外模式规划 EDT、OCC 与顶层测试数据交付路径 | 为本块建立核内与核外模式所需的 EDT 压缩器以及局部 OCC 时钟控制 |
| 扫描与向量生成 | 插入顶层扫描链、覆盖核间互连、执行顶层向量重定向，按需引入 SSN | 生成核内 ATPG 向量、外部模式配置以及供父层使用的灰盒视图（Graybox） |
| 门级仿真验证 | 在完整的芯片集成网表上验证访问、初始化、捕获与响应卸载 | 验证本块各测试模式的独立机制与接口时序，向父层提供可复用的验证结果 |

需要区分的是，`TVAR(config,design_wrapper)` 只是本工程脚本用于分支判断的角色标签，而 Tessent 内部实际通过 `set_design_level chip` 或 `physical_block` 来声明设计层级；至于是否生成边界扫描（BoundaryScan），则取决于具体的测试需求和真实的顶层引脚定义。通常情况下，普通物理子块不需要重复建立芯片级 TAP 控制器；而如果芯片顶层本身已经带有既有 TAP，则必须独立核实其指令译码、模式选择与数据寄存器切换逻辑，切忌将既有 TAP 与工具自动生成的 TAP 简单并联去共同驱动 TDO 引脚。

## 2. 将功能引脚复用为 EDT 扫描通道

![图 7 共用 pad 的配置分两遍](../figures/07_shared_pads.svg)

在芯片封装引脚紧张的情况下，通常会将部分正常功能引脚在测试模式下复用为 EDT 扫描通道。以本例为例：芯片将 4 个功能引脚复用为 EDT 输入通道，另 4 个复用为 EDT 输出通道，同时将 `scan_en`、`test_clock` 和 `edt_update` 加入辅助输入端口列表。

如图 7 所示，这种复用方案需要跨越两遍插入协同完成：首先，在**第一遍**的边界扫描规格中声明对应的 `AuxiliaryInputOutputPorts`，由工具在功能 IO Pad 处建立辅助选择通路；接着，在**第二遍**插入 EDT 时，调用 `get_auxiliary_pins` 查询第一遍生成的辅助节点，并将其连接到 `EDT/Controller/Connections` 上。相反，如果芯片为 EDT 分配了专用引脚，则不依赖复用 Pad 的辅助多路选择器，直接连接对应方向的顶层端口即可。需要特别注意的是，通道列表中引脚的排列顺序直接对应量产测试机（ATE）的通道编号映射，因此严禁对 EDT 输入或输出引脚列表执行字母排序；脚本中的去重与校验仅用于防止同一个引脚被重复填入。

为了保证两遍插入无缝衔接，必须使用同一份逻辑信号与物理引脚对照表。此外，第一遍还应妥善处理 TAP 引脚、时钟引脚、复位引脚以及不允许插入边界扫描单元的特殊端口。对于确认不应添加边界单元的端口，可通过 `set_boundary_scan_port_options ... -cell_options dont_touch` 予以保护；而对于其他普通端口，则应结合信号方向、IO 单元类型（IO Cell Type）、三态输出使能控制及 IEEE 1149.1 标准要求，合理决定采用 `sample`、`clock` 还是保持不修改。需要牢记，将端口排除在边界扫描之外会直接影响边界互连模式的覆盖率与可观察性。另需澄清一个常见误解：边界扫描配置中的 `max_segment_length_for_logictest = 80` 仅用于限制边界扫描参与逻辑测试时的分段长度，绝不能误解为“每条 EDT 内部扫描链最多只能包含 80 个触发器”。

以下代码演示了第一遍声明辅助端口与第二遍查询并绑定 EDT 通道 1 的基本写法：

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
| 2 | 在第一遍 DFT 规格的 `BoundaryScan` 节点下读入辅助端口配置文本。 |
| 3 | 定义 `AuxiliaryInputOutputPorts` 配置块，使复用功能 Pad 能够连接到内部测试逻辑。 |
| 4 | 列出复用为 EDT 数据输入或控制输入的功能引脚；实际工程中需按相同方向列出全部复用输入端口。 |
| 5 | 列出复用为 EDT 数据输出的功能引脚；配置后需重点核查其输出使能（OE）及退出测试模式后的引脚状态。 |
| 9 | 在第二遍会话中，按 `input` 方向查询引脚 `edt_in0` 对应的辅助内部节点，确认唯一名称后存入变量 `ch1`。 |
| 10–11 | 在第二遍规格的 `EdtChannelsIn(1)` 配置块中写入 `port_pin_name`，将 EDT 第 1 个输入通道连接到上述辅助节点；续行中的 `-in_wrapper` 指定属性归属对象。 |

上述代码仅作语法示意，实际工程中的 `Connections/EdtChannelsIn(1)` 等 Wrapper 由第二遍 EDT 规格自动提供。建议为输入通道、输出通道、扫描使能和 EDT 更新信号分别存档清晰的映射表。仿真验证时，不仅要确认测试模式下输出使能（OE）方向正确，还必须确认芯片在正常功能模式下无异常驱动或附加延迟超标，且退出测试后能够完整恢复正常功能。

## 3. 如何规划 400 条内部链与 4+4 条外部通道

在 EDT 架构参数中，`scan_chain_count = 400` 表示该 EDT 控制器内部规划的目标扫描链总数，而 4 个输入通道与 4 个输出通道则分别作为片上解压器和响应压缩器的外部接口。这里的 $400 / 4 = 100$ 仅代表某一方向上的“内部链数与外部通道数之比”；而最终的真实向量数据压缩率，还会受到单条向量中确定比特密度、控制周期、未知态输出掩码、额外向量条数以及时序约束的综合影响。

从容量角度估算：假设芯片有 40,000 个处于单一时钟域且可自由分配的扫描触发器，平均分配到 400 条链上时，最长链的理论下界为 100 个单元。但在实际芯片中，多时钟边沿域、供电域隔离、已有固定扫描段、Wrapper 边界单元以及控制器子链都会限制自由均分，导致真实最长链高于理论下界。因此，本配套工程给出了 `longest_chain_range = {85 115}` 的教学范围。在实施过程中，应先盘点各时钟域的候选触发器数量，再依次在 DFT 规格报告、扫描规划链报告与最终链报告中逐级核对。如果后续启用了测试点插入（TPI），由于测试点会额外增加扫描触发器或观察路径，改动测试点数量后必须重新评估 EDT 编码能力、最长链、覆盖率、面积与时序。

## 4. 正确选择 OCC 时钟截取点与验证快速捕获

在配置数组 `TVAR(occ,clock_intercepts)` 中，每一项都由“OCC 控制器名称”与“真实时钟截取点路径”组成（例如教学示例 `{occ_mem_clk clk_mem}`）。在实际芯片中，截取点通常位于时钟树根节点或时钟生成网络中经过确认的内部节点。选取截取点时，必须先理清参考时钟、PLL 输出、功能时钟多路选择器出口、ICG 输入端以及扫描时钟分支的拓扑关系，明确每个 OCC 控制器具体管辖哪一个时钟域；同时，还要核查在该位置插入 OCC 是否会对时钟旁路路径、存储器宏接口、跨时钟域关系或低功耗门控产生副作用。

下面的代码展示了在第二遍配置树中创建 OCC 控制器并绑定截取点的核心命令：

```tcl
set w [add_config_element OCC/Controller(c_core) -in $spec]
set_config_value clock_intercept_node -in $w $clock_intercept
report_config_data $spec
process_dft_specification -validate_only
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 在当前 DFT 规格中新建名为 `c_core` 的 OCC 控制器，并将其配置句柄保存到变量 `w` 中。 |
| 2 | 将项目核实后的真实时钟节点 `$clock_intercept` 写入该控制器的 `clock_intercept_node` 属性。 |
| 3 | 打印完整的配置树，核查该控制器、时钟截取点与其他控制器所选时钟域是否存在冲突。 |
| 4 | 仅执行配置合法性校验；完成正式插入后，还必须通过门级仿真验证 OCC 的低速移位与高速捕获波形。 |

验证 OCC 时，必须基于真实的捕获过程逐项核对低速移位、高速 LOC 双脉冲、不同时钟域之间的时钟隔离以及模式切换顺序。如果项目为了方便初期调试而专门配置了一套“低速 OCC 捕获模式”，请务必为其分配独立的测试模式名；低速 OCC 调试有助于验证控制逻辑和连线连通性，但绝不能替代高频实速转换故障检测结果。

## 5. 配置 TVAR 并运行第二遍 EDT 与 OCC 插入

在确认第一遍插入和 `dc_mbist` 综合网表交接均已完成后，进入 `lab/production/` 目录执行以下命令。第二遍脚本会自动核查第一遍的交接记录，并同步加载 `TVAR(edt,input_netlist)` 网表和 `rtl_mbist` 数据库；第二遍正式插入完成后，需紧接着执行 `dc_edt`，将第二遍合并网表交接给第 17 章的扫描插入阶段。

```bash
./run.sh edt_plan
./run.sh edt
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 通过 `run.sh` 启动第二遍计划阶段会话并记录日志，在完成规格合法性校验后结束，不修改正式设计。 |
| 2 | 在 `edt` 正式模式下执行硬件插入、提取更新后的 ICL 并保存结果；建议先审阅计划报告，确认无误后再运行本步。 |

下表汇总了第二遍插入涉及的核心 `TVAR` 配置项及其核查方法：

| TVAR 配置项 | 本工程教学取值 | 设置依据与工程核查要点 |
|---|---|---|
| `edt,scan_en`、`edt,test_clock`、`edt,edt_update` | `scan_en`、`scan_clk`、`edt_update` | 分别指定移位使能、移位时钟源和 EDT 更新控制信号；核查它们在当前设计层级均可解析并连至对应 DFT 信号 |
| `edt,channel_in`、`edt,channel_out` | `edt_in0` 至 `edt_in3`、`edt_out0` 至 `edt_out3`（拆分为独立列表元素） | 严格按测试机物理引脚映射顺序排列；列表第 1 项绑定通道索引 1，不受总线高位/低位命名方向影响 |
| `edt,input_channel_count`、`edt,output_channel_count` | 均为 `4` | 分别与输入、输出引脚列表的元素总数保持一致；输入通道数与输出通道数允许按需独立设置 |
| `edt,scan_chain_count`、`edt,longest_chain_range` | `400`、`{85 115}` | 先盘点可扫描触发器总数与时钟分域限制；名义上 400 条链乘以 115 上限最多容纳 46,000 个单元，但实际容量受分域制约 |
| `edt,shared_pad_channels` | 物理块设 `no`，芯片引脚复用设 `yes` | 设为 `yes` 时，第一遍必须已生成对应的辅助端口；需逐条核查查询到的辅助节点与 IO 驱动方向 |
| `occ,clock_intercepts` | `{{occ_mem_clk clk_mem}}` | 每条记录包含控制器 ID 与截取点路径；多时钟域设计需逐项核查正常时钟与测试时钟经该节点后的下游扇出 |
| `edt,commands_before_drc` | Tcl 扩展文件列表 | 在顶层设计与基础 DFT 信号装载完成后执行，适合补充经过核查的复位、时钟门控和模式约束 |
| `edt,commands_after_dftspec` | Tcl 扩展文件列表 | 在 EDT 通道与 OCC 节点配置完成后执行，脚本内可直接通过 `$dftspec` 访问当前规格对象 |
| `config,dc_launcher_edt`、`config,dc_merged_edt` | 默认可留空 | 当第二遍 DC 启动脚本或合并网表路径偏离默认位置时，在此显式登记真实路径 |

以下节选展示了使用专用 EDT 引脚时写入 `top_setup.tcl` 的配置方式（如果采用复用功能引脚方案，则应先按第 2 节完成第一遍辅助接口配置，再将 `edt,shared_pad_channels` 改为 `yes`）：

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
| 1 | 声明第二遍采用专用端口直连，不查询第一遍边界扫描生成的辅助节点。 |
| 2 | 按物理测试接口顺序登记 4 个 EDT 输入端口，列表首项对应 EDT 输入通道 1。 |
| 3 | 按物理测试接口顺序登记 4 个 EDT 输出端口，后续据此核对响应压缩器的输出通道映射。 |
| 4 | 声明 EDT 输入通道数量为 4，必须与第 2 行列表元素数严格一致。 |
| 5 | 声明 EDT 输出通道数量为 4，必须与第 3 行列表元素数严格一致。 |
| 6 | 为当前 EDT 控制器规划 400 条目标内部扫描链；在 Scan 阶段需核查各时钟域实际接入的链数。 |
| 7 | 设定最长扫描链的目标下界（85）与上界（115）；链分析后需对照真实报告，必要时重新调整分域预算。 |
| 8 | 为 OCC 注册控制器 `occ_mem_clk` 及其截取点 `clk_mem`；务必在当前设计中确认该节点确实驱动受测寄存器。 |

### 5.1 同步加载同一设计的门级网表与 TSDB 数据

查看 [2_edt_occ_insert.tcl](../lab/production/block_script/2_edt_occ_insert.tcl) 可以发现，脚本启动后首先核验第一遍完成记录和 `rtl_mbist` 数据库，随后设置上下文并分别加载工艺模型、门级网表与 DFT 配套数据。具体采用 `read_verilog $mapped` 配合 `read_design $top -design_id rtl_mbist -no_hdl`：前者读入第一遍综合后的完整合并网表，后者则从 TSDB 中提取 ICL、PDL、TCD 等描述信息而不重复加载旧版 HDL。如果误用了过时的网表，即便设计勉强展开，也往往会因为缺少 ICL 引用的 DFT 寄存器或辅助端口而导致后续报错。

通过 `set_current_design $top` 选定顶层后，脚本依次执行 `set_design_level` 设定设计层级、通过 `set_dft_specification_requirements -logic_test on` 开启逻辑测试需求，并调用 `add_dft_signals ... -source_nodes` 按顺序绑定 `scan_en`、`test_clock` 与 `edt_update`（复用引脚模式下需核对报告中的实际辅助连接）。随后加载项目自定义 DRC 约束，运行 `check_design_rules`，并将实际信号连接报告存档为 `dft_signals_edt.rpt`。

### 5.2 在同一份 DFT 规格中联合配置 EDT 与 OCC

接下来，脚本调用 `create_dft_specification -sri_sib_list {occ edt}` 创建第二遍规格，同时在 IJTAG 访问网络中申请 `occ` 和 `edt` 两个独立分段，并将初始规格树保存为 `DftSpecification_edt.spec.1`。随后，通过 `read_config_data` 写入 OCC 与 EDT 的访问接口以及 EDT 的链长范围、链数与通道数，并循环调用 `add_config_element` 为每个 OCC 控制器绑定各自的 `clock_intercept_node`。虽然 EDT 和 OCC 在同一遍中联合插入，但二者职责完全独立：EDT 管理扫描数据压缩，OCC 管理测试时钟脉冲，配置时互不混淆。

对于 EDT 的输入与输出通道，脚本分别沿两个方向遍历引脚列表：利用 `incr i` 将列表中的第 1 个端口精确绑定到配置树的通道 1；若目标 `Connections` 节点下尚无对应子项，则自动创建；在调用 `set_config_value port_pin_name` 之前，还会通过 `require_cfg` 确认目标路径恰好匹配唯一对象。每次调整引脚顺序时，都应同步对照第一遍辅助引脚表、第二遍规格报告以及测试机引脚表。

### 5.3 校验规格、正式插入硬件与下游交接

配置应用完毕后，`report_config_data` 会将更新后的规格树输出至 `DftSpecification_edt.spec.2`，接着运行 `process_dft_specification -validate_only` 执行预检——计划阶段（`edt_plan`）到此即告结束。在正式阶段（`edt`），脚本会继续执行 `process_dft_specification` 插入实际硬件，再运行 `extract_icl` 提取更新后的 IJTAG 拓扑描述，并生成第二遍 DC 启动脚本。待第二遍综合完成后，需确认合并网表完整保留了 EDT、OCC 及相关控制端口，并将其路径登记为 `TVAR(edt,mapped_netlist)`。请务必留意：后续扫描插入阶段读取的是第二遍综合后的 `edt,mapped_netlist`，绝不能误读第一遍的 `edt,input_netlist`。

下表总结了第二遍插入与验证中的典型异常及处理办法：

| 观察到的异常现象 | 建议排查与处理方法 |
|---|---|
| 通道 1 能正常解析，但实际连错了总线位号 | 对照 `TVAR` 列表首项、`EdtChannelsIn(1)` 配置与测试机通道映射表，按真实引脚顺序重排列表 |
| 复用引脚模式下查询不到辅助节点 | 检查第一遍是否生成了同名且同方向的辅助端口，并核对门级网表与 TSDB 是否来自同一次正式实现 |
| OCC 插入成功，但目标时钟域没有捕获脉冲 | 依次核查参考时钟、截取点位置、门控使能与捕获模式选择，并在波形中逐级追踪参考时钟、OCC 输出至触发器时钟引脚 |
| 规格校验通过，但后续扫描链数量或长度异常 | 核查第二遍合并网表完整性、扫描分域约束与实际链报告，再决定是否调整 EDT 链数或最长链范围 |

完成本遍插入后，下一步请先按照[第 15 章 两遍 DC 综合与网表交接](15_两遍DC综合与网表交接.md)完成第二遍综合，然后再进入[第 17 章 Scan 与 ATPG 工程实操](17_Scan与ATPG工程实操.md)。
