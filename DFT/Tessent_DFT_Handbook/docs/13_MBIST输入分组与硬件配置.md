# 13 MBIST 输入、分组与硬件配置

[全书目录](../README.md) · [上一章](12_TVAR项目配置与运行阶段.md) · [下一章](14_MBIST图形保持修复与时序.md)

## 1. 先梳理存储器宏清单，再规划 MBIST 控制器

一颗实际 SoC 中往往同时包含多种不同类型的片上存储器，例如双端口 SRAM、不同字宽的单端口 SRAM、只读存储器（ROM）、寄存器文件（Register File），以及内部已经插入过 MBIST 的子核。因此，在配置任何控制器参数之前，必须先按实例逐一盘点所有存储器宏，记录以下关键属性：宏类型、存储深度、字宽、端口读写角色、地址位宽、读延迟周期、写掩码、有效电平极性、所属供电域、工作时钟、功耗系数、版图物理位置、冗余修复资源以及访问接口方式。

在输入文件方面，存储器供应商提供的 **Memory TCD（Tessent Core Description）** 文件负责向 Tessent 描述该宏的端口定义、合法操作集、默认测试算法、冗余修复能力及配置选项；而 **Verilog 行为仿真模型** 仅用于在门级仿真中模拟读写行为。需要注意的是，在 MBIST 插入阶段读入的存储器接口声明（`-interface_only`）只用于帮助工具解析端口连接，并不能代替仿真模型来验证真实的读延迟或数据比较时刻。

第一遍插入的完整脚本见 [1_bsd_mbist_insert.tcl](../lab/production/block_script/1_bsd_mbist_insert.tcl)。其基本加载顺序为：先读入标准单元测试库与各类存储器宏的 TCD 描述，再读入宏接口声明和当前工程顶层网表。接着，通过 `set_design_level physical_block`（物理块级）或 `chip`（芯片顶层）声明当前设计的集成角色。如果芯片父层中已经例化了自带测试 IP 的子核，则必须先载入子核对应的数据库视图，以便工具明确区分哪些存储器实例归属子核管理，从而避免重复插入 MBIST。对于设为硬宏（Hard Module）的模块，工具会保护其内部结构不被改动，但其外部的功能端口和测试端口仍必须按实际模型准确连接。

在核查宏识别结果时，切忌只看“识别出的存储器总数”是否对得上。举例来说，如果设计中有两类不同规格的宏各 2 颗，工具虽然报告识别出 4 颗，但有可能将其中某颗错误匹配成了另一个变体。因此，必须仔细核对 `report_memory_instances` 报告中的每一条实例路径、模型名称、时钟连接以及是否支持修复，并与设计清单逐项比对。在本工程示例中，物理块要求识别结果与预期实例集合完全一致；而在包含子核的芯片父层，则应按工具实际负责的范围核对清单，并为子核自测试归属单独归档记录。

## 2. 理解 Defaults、实例规格与向量规格的三个层次

Tessent 采用三层配置树来管理 MBIST 的策略、硬件生成与测试向量生成，初学者需要清楚区分它们的职责：

| 配置层次 | 核心作用 | 常用控制命令 |
|---|---|---|
| `DefaultsSpecification` | 在生成规格前设定团队策略与项目级的默认预算参数 | `report_config_syntax`、`set_defaults_value`、`read_config_data` |
| `DftSpecification` | 描述当前设计具体要生成哪些控制器、测试步骤（Step）、接口与硬件能力 | `create_dft_specification`、`report_config_data`、`set_config_value` |
| `PatternsSpecification` | 描述如何初始化、启动测试、选用哪种算法以及如何读回测试结果 | `create_patterns_specification`、`set_config_value`、`process_patterns_specification` |

使用 `set_defaults_value DftSpecification/...` 可以在生成规格前统一指定默认预算。如果省略该步骤，工具会自动沿用当前会话中已经生效的默认值；由于公司级、团队级、用户级以及本次显式设置的默认值可能同时存在，因此务必打印查看最终生效的数值。此外，一旦修改了默认值，必须在新会话中重新调用生成命令（或按版本支持的方式重建规格），旧报告不会自动刷新。

以下代码演示了如何查询默认配置语法、设定分组预算，并生成和校验 `DftSpecification`：

```tcl
report_config_syntax DefaultsSpecification/DftSpecification/MemoryBist
set_defaults_value DftSpecification/MemoryBist/max_power_per_step 120
set_defaults_value DftSpecification/MemoryBist/max_memories_per_step 2
set_defaults_value DftSpecification/MemoryBist/max_steps_per_controller 3
set_defaults_value DftSpecification/MemoryBist/max_test_time_per_controller 250us
set_defaults_value DftSpecification/MemoryBist/ControllerOptions/comparator_location per_interface

set dftspec [create_dft_specification]
report_config_data $dftspec
process_dft_specification -validate_only
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 打印 `MemoryBist` 默认规格的树状层级与所有支持的属性名，确认当前工具版本识别后续使用的参数。 |
| 2 | 将单个测试步骤（Step）的估算功耗上限设为 `120` mW，工具将据此约束同一 Step 内可并行的存储器组合。 |
| 3 | 限制每个 Step 最多同时测试 2 颗存储器，以控制并发规模与布线扇出。 |
| 4 | 限制单个 MBIST 控制器最多串行安排 3 个 Step；由于多个 Step 通常依次执行，因此仍需结合总测试时间预算复核。 |
| 5 | 将单个控制器的估算测试时间上限设为 `250us`，工具会结合已定义的时钟周期、算法与宏深度自动估算。 |
| 6 | 将数据比较器布局设为 `per_interface`（每个存储器接口就近放置独立比较器），后续可通过实现报告核查比较器位置、返回时序及诊断信息。 |
| 8 | 依据当前设计、测试需求和上述默认值，自动生成具体的 DFT 规格对象。 |
| 9 | 输出生成的控制器列表、Step 划分与存储器分配方案，检查上述预算参数是否按预期生效。 |
| 10 | 仅执行规格合法性校验而不修改网表；确认分组完全合理后，再另行执行正式硬件插入。 |

正式插入成功后，需要立即执行 `extract_icl`，从已连接的实际电路中提取 IJTAG 访问网络描述。初学者应明确：规格生成、规格校验、硬件插入以及测试向量生成是四个彼此独立的动作。在正式生成向量前，建议先打印出工具实际生成的 `Controller(c*)` 与 `MemoryInterface(m*)` 实例名；如果需要查看尚未显式配置或沿用默认值的属性，可以通过本机 `help report_config_data` 核对 `-show_defaults`、`-show_unspecified` 等选项。在工程管理上，建议将插入前后的原始规格与修改后规格一并存档。

## 3. 核心配置参数对分组、硬件与测试时间的影响

下表详细说明了 MBIST 分组与硬件配置中最常用的九个参数，以及它们在工程中的取值依据与验证要点：

| 配置参数 | 作用、单位与约束范围 | 工程取值依据与验证要点 |
|---|---|---|
| `max_power_per_step` | 单个 Step 内并行测试存储器的估算功耗上限（单位：mW） | 按 TCD 功耗系数乘以工作频率估算；签核时仍需另行核对真实电压降（IR Drop）、峰值电流及跨控制器并发功耗 |
| `max_memories_per_step` | 单个 Step 允许同时测试的存储器宏数量上限 | 设置时应同步评估地址/数据总线扇出、读回路径长度以及宏接口兼容性 |
| `max_steps_per_controller` | 单个控制器最多允许串行执行的 Step 数量 | 调小该值通常会迫使工具拆分出更多控制器并增加访问开销，需综合权衡面积与测试时间 |
| `max_test_time_per_controller` | 单控制器分组时的测试时间上限（必须带时间单位） | 结合宏容量、算法复杂度、每步操作周期和端口选择进行估算，并核对工具生成的实际测试时长 |
| `clock_partitioning` | 控制如何按时钟域或同步时钟组划分控制器 | 建议起步采用 `per_clock_domain`（按时钟域独立分组）；若需跨域合并，必须满足工具的时序与并发限制 |
| `single_memory_dimension_per_step` | 限制同一个 Step 中是否只允许放置相同尺寸的存储器 | 如果允许混合不同深度的存储器并行，必须仔细核查工具实际生成的控制与比较周期 |
| `ControllerOptions/comparator_location` | 指定数据比较器放置在接口侧还是由控制器共享 | `per_interface` 与 `shared_in_controller` 会直接影响返回数据总线位宽、面积和物理走线距离；若启用修复，BIRA 位置还受修复选项制约 |
| `ControllerOptions/algorithm`、`operation_set` | 决定默认的故障激励算法，以及如何将算法操作翻译为时钟周期 | 建议优先保留厂商验证过的兼容默认值，确保所填算法与操作集在库中真实存在 |
| `MemoryInterfaceOptions/scan_bypass_logic` | 指定在逻辑扫描 ATPG 期间存储器接口的旁路逻辑实现方式 | 如 `sync_mux` 等枚举值以当前宏与工具版本为准，插入后需检查选择控制、初始化、X 隔离以及 ATPG 覆盖率 |

在填写数值格式时，功耗字段只需填入以 mW 为单位的纯数值（例如 `120`），而时间字段则必须附带时间单位（例如 `250us` 或等价的 `250000ns`）。同时需要记住，控制器级预算只约束单个控制器内部，全芯片的总测试时间还取决于多个控制器之间的并发调度与访问开销。在本手册的默认工程配置中，单步功耗上限为 `500` mW、单步最多 `20` 颗宏、控制器时间上限为 `3353988.0ns`；而下方算例为了便于手工演练，特意采用了更紧凑的教学预算。

### 四宏分组与时间估算算例

![图 8 同一控制器内的 MBIST 分组](../figures/08_mbist_steps.svg)

假设某教学设计在同一个 100 MHz 时钟域下包含 A、B、C、D 四颗端口和操作集均兼容的 SRAM，它们的存储深度分别为 1024、1024、512、512，TCD 给出的单位频率功耗系数分别为 0.65、0.60、0.45、0.42 mW/MHz。由此可算出，在 100 MHz 下四颗宏各自的测试功耗分别为 65 mW、60 mW、45 mW 和 42 mW。

现在设定预算为“每步最多 2 颗宏，且单步总功耗不超过 120 mW”。逐一检查组合可见：A + B 的功耗为 125 mW，超出了 120 mW 上限，因此不能并行；而 A + C 为 110 mW、B + D 为 102 mW，均满足预算要求。于是，分成 `{A, C}` 和 `{B, D}` 两个 Step 即可达到最少两步的理论下界。当然，如果具体工具、接口协议或项目规范禁止不同深度的宏在同一步中并发，就需要重新分组——此处组合仅用于演示预算的核算方法。

进一步估算测试时间。假设本例选用复杂度为 $10N$ 的 March C− 算法，且每个基本存储器读写操作仅消耗 1 个测试周期（暂不计入额外流水线、装载、等待或 BIRA 开销）。由于每个 Step 的耗时由该步内深度最大的宏决定，因此 Step 1（最大深度 1024）耗时约 $10 \times 1024 / 100\,\mathrm{MHz} = 102.4\,\mu\mathrm{s}$，Step 2（最大深度 1024）同样耗时约 $102.4\,\mu\mathrm{s}$；单个控制器顺序执行两步总计约 $204.8\,\mu\mathrm{s}$，完全落在 $250\,\mu\mathrm{s}$ 的教学预算之内。在实际项目中，如果存储器采用两周期读操作，或者额外加入了数据背景与保持等待阶段，就必须严格按照真实的 OperationSet、初始化与比较时刻重新核算。此外，当多个控制器同时运行时，还必须叠加检查同一供电域内的总功耗，切勿将单步 120 mW 的限制误当作全芯片所有活动电路的总供电预算。

## 4. 先明确目标故障类型，再选择测试算法

选择 MBIST 算法时，不能只看算法名称，而应先明确需要检测哪些存储器故障，再确认所选算法是否受当前宏支持：

- **March C−**：这是一种经典的线性复杂度 SRAM 功能测试算法，通过两种互补数据背景和双向地址遍历组织读写操作，主要覆盖固定型故障、翻转故障、地址译码故障以及特定激励与观测条件下的单元间耦合故障。其实际覆盖效果与存储器的位/字组织方式、物理地址映射及故障模型条件密切相关。
- **SMarchCHKB**：该厂商算法将棋盘格（Checkerboard）及其反相数据背景、首地址检查和 March 遍历结合在一起。使用棋盘格背景的目的，是在物理上相邻的存储单元之间建立互补的 0/1 状态，从而有效暴露状态相关的邻近耦合缺陷（例如，当单元 A 写入 0 时强迫物理相邻的单元 B 变为 0，在设定 A=0、B=1 的棋盘格背景下读取 B 即可检出该错误）。选用前必须核实存储器的逻辑位到物理位的映射关系，以及宏所支持的数据背景和地址遍历方式。
- **LVMarchCMinus**：这是 Tessent 内置的 March C− 标准库实现，沿用了经典的故障检测目标，并通过控制器指令与循环编码为六个阶段。使用前应核查目标存储器支持的 OperationSet 以及控制器可编程指令资源，并严格保留库中的精确名称，切忌用名称相近的其他算法随意替代。

在修改算法配置时需要注意一个关键限制：如果硬件阶段生成的控制器只支持某一个硬编码算法，那么在后续向量生成阶段单纯修改 `apply_algorithm` 是无法凭空增加新硬件能力的。正确的做法有两种：一是在生成配置前通过 `ControllerOptions/algorithm` 和 `operation_set` 提前指定；二是先生成初始配置，确认控制器 Wrapper 路径后，在对应的 `AdvancedOptions` 下补充额外算法及必需的 OperationSet，并重新校验配置。如果使用的是支持软件可编程的控制器，则还需检查程序存储容量、操作集和数据资源是否充足。对于用户自定义的算法，必须结合项目文件与供应商宏仿真模型进行严格验证，切勿将数学简写（如 `r0, w1`）直接等同于真实的引脚时序波形。

## 5. ICG、同步器、DEF 与硬宏保护的工程要点

在第一遍插入阶段，除存储器本身外，还有四类关联硬件与物理数据需要妥善处理：

- **集成时钟门控（ICG）：** 核查 MBIST 路径上的时钟是否经过 ICG 门控单元，并明确记录门控在哪些测试阶段打开及其有效电平极性。运行 DRC 后，可通过 `report_dft_clock_enables -post_drc` 查看工具识别出的使能信号及处理方式，并在门级仿真中完整验证功能模式、进入测试、连续运行与退出测试四个阶段。
- **跨时钟域同步器（Synchronizer）：** 同步器的实现涉及 RTL 单元选型、工艺库映射以及是否带复位端。在调整默认设置之前，必须先核实本机规格支持情况、工艺库同步器单元映射、复位需求及跨域时序要求。本工程模板默认保留工艺标准设置，切忌为了勉强通过模型检查而降低同步器的硬件可靠性要求。
- **物理版图交换文件（DEF）：** 读入 DEF 进行物理感知分组时，必须确保 DEF 与当前网表的模块层次名、实例坐标、宏尺寸和长度单位完全一致。在项目早期尚无 DEF 文件时，可以先完成逻辑分组与功能仿真，但物理聚类与走线距离的合理性仍需在后期拿到 DEF 后重新核查。
- **硬宏保护（`is_hard_module`）：** 该属性用于声明哪些模块不允许工具修改内部电路，配置时应严格区分“模块名（Module）”与“实例名（Instance）”。硬宏必须提供准确的测试描述文件和可访问接口；如果因缺少描述而被工具自动设为黑盒，会直接影响周边电路的可控性与可观察性，必须详细记录受影响对象及覆盖率损失。

在任何时候，只要不确定某个配置属性是否适用于当前对象，都应先用 `report_config_syntax` 查询配置树语法，再用 `report_config_data` 核对实际生成的值。

## 6. 对照脚本核查第一遍实施的每一步

进入 `lab/production` 目录后，可先执行 `./run.sh mbist_plan` 预览规格并核对报告，确认无误后再运行 `./run.sh mbist`。计划阶段仅负责校验当前配置，而正式阶段才会完成硬件插入、向量生成并准备第一遍 DC 综合脚本。下表按执行顺序列出了核心命令及其作用：

| 核心命令 | 在第一遍流程中的作用与关键参数 |
|---|---|
| `set_context dft -no_rtl -design_id $id` | 以门级网表作为输入启动 DFT 上下文，并将第一遍输出结果标记为 `rtl_mbist` |
| `set_tsdb_output_directory` | 指定 TSDB 数据库输出路径，供后续所有阶段连续读取 |
| `read_cell_library`、`read_core_descriptions` | 前者加载标准单元的测试模型，后者加载存储器宏的访问接口、时序与修复描述 |
| `read_verilog ... -interface_only -exclude_from_file_dictionary` | 仅读取存储器宏的端口接口用于连通性解析，同时避免将宏行为模型误作待综合源码 |
| `open_tsdb`、`read_design ... -view interface` | 按配置好的设计 ID 与接口视图读取子核，保留父层集成所需的 DFT 数据 |
| `read_verilog`、`set_current_design` | 读入当前工程的门级网表并选定顶层模块（也支持读取由 `pre_dft_id` 标识的前置设计） |
| `set_design_level`、`set_dft_specification_requirements` | 声明芯片顶层或物理块角色，并开启 MBIST、BoundaryScan 及可选修复访问链需求 |
| `read_def`、`set_attribute_value ... is_hard_module` | 读入当前层次的物理布局信息，并标记本阶段禁止修改内部结构的硬宏模块 |
| `add_clocks 0 ... -period ... -label ...` | 声明测试时钟，其中 `0` 为时钟静默电平，周期用于估算测试时间，标签用于在报告中清晰区分各时钟 |
| `add_dft_signals all_test`、`check_design_rules` | 登记测试控制信号并执行 DRC，随后逐项核查时钟使能、控制点、黑盒与存储器宏报告 |
| `set_config_value /DefaultsSpecification(user)/...` | 写入分组预算配置；在生成规格前也可按本机环境选用 `set_defaults_value` 接口 |
| `create_dft_specification`、`report_config_data` | 生成 DFT 规格并分别存档初始规格与修改后规格；芯片顶层分支还在此配置边界扫描与辅助引脚 |
| `process_dft_specification -validate_only` | 仅校验规格合法性；`mbist_plan` 计划阶段到此结束，正式阶段则继续向下执行插入 |
| `process_dft_specification`、`extract_icl` | 正式插入第一遍测试硬件，并从实际网表提取片上测试仪器访问网络（ICL） |
