# 13 MBIST 输入、分组与硬件配置

[全书目录](../README.md) · [上一章](12_TVAR项目配置与运行阶段.md) · [下一章](14_MBIST图形保持修复与时序.md)

## 1. 先建立宏清单，再选择控制器

一颗 SoC 可能含双端口 SRAM、不同数据宽度的单端口 SRAM、ROM、寄存器文件以及已插入 MBIST 的子核。先按实例列出：宏类型、深度、字宽、端口角色、地址位次、读延迟、写掩码、有效极性、供电域、时钟、功率数据、物理位置、修复资源和访问方式。供应商的 Memory TCD 描述端口、合法操作、默认算法、修复和选项。Verilog 仿真模型描述行为，接口声明仅供工具解析，并不能验证读延迟或真实比较时刻。

阶段顺序见 [1_bsd_mbist_insert.tcl](../lab/production/block_script/1_bsd_mbist_insert.tcl)。准备好路径后先读取标准单元库和各宏的描述，再读取宏接口及工程顶层。对于当前物理块，`set_design_level physical_block` 或芯片级 `chip` 决定后续集成角色。若父层已有子核的测试 IP，要先载入子核相应视图和数据，识别哪些实例由子核拥有，避免重复插入。硬宏设置保护模块内部结构，功能和测试端口仍须按实际模型连接。

粗略的宏计数不足以验证识别。例如两类宏各两个，工具识别出四个却可能识别了错误的变体。应从 `report_memory_instances` 核对路径、模型名、时钟和是否可修复，并比较当前负责的实例集合。本示例以完全相等的实例集合检查一个物理块。父层含必须保留但不应重复处理的存储器时，按实际工具所返回的范围设置清单，并为子核自测试归属单独生成记录。

## 2. Defaults、实例规格与运行规格的层次

| 层次 | 解决什么问题 | 典型命令 |
|---|---|---|
| `DefaultsSpecification` | 创建规格时采用组织策略和项目覆盖值 | `report_config_syntax`、`set_defaults_value`、`read_config_data` |
| `DftSpecification` | 本设计实际生成哪些控制器、步骤、接口和硬件能力 | `create_dft_specification`、`report_config_data`、`set_config_value` |
| `PatternsSpecification` | 一套图形如何初始化、启动、选择算法并读回 | `create_patterns_specification`、`set_config_value`、`process_patterns_specification` |

使用 `set_defaults_value DftSpecification/...` 设置生成规格时的缺省值。省略此步时，工具沿用当前会话中已生效的默认值。公司、团队、用户和本次显式修改可能同时存在，应查看生效值。若重新设置默认值，使用新会话重新生成规格或按版本支持方式重新创建，静态旧报告不能说明已经更新。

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
| 1 | 显示 MemoryBIST 默认规格的层级和受支持属性，确认当前会话识别下一步的参数。 |
| 2 | 将单步骤功耗预算设置为 `120`。用当前宏模型的估算值核查可并行的实例组合。 |
| 3 | 每步最多安排两颗存储器，限制共享同一步的执行规模。 |
| 4 | 每个控制器最多安排三个步骤。多个步骤通常顺序执行，因此还要单独核查时间预算。 |
| 5 | 将每个控制器的估计测试时间限制为 `250us`。使用已定义的时钟、算法和各宏深度估算。 |
| 6 | 为控制器选用 `per_interface` 比较器布局。用实现报告核查比较逻辑的位置、返回时序和诊断信息。 |
| 8 | 根据当前设计、测试需求和上述默认值生成一个具体 DFT 规格。 |
| 9 | 显示生成的控制器、步骤与内存分配，检查预算是否按预期影响分组。 |
| 10 | 仅执行规格检查。确认分组正确后，再进入正式插入与验证。 |

插入成功后执行 `extract_icl`，从实际连接提取访问网络。规格生成、验证、硬件插入和访问图形生成是不同动作。运行前打印真实 `Controller(c*)` 及 `MemoryInterface(m*)` 名称。若需查看未显式配置项或默认项，用本机 `help report_config_data` 核对 `-show_defaults`、`-show_unspecified` 等选项拼写和含义。插入前后同时保留原始规格和修订后规格。

## 3. 参数对分组、硬件和时间分别有什么影响

| 参数 | 用途、单位和配置范围 | 工程取值与验证 |
|---|---|---|
| `max_power_per_step` | 单个 Step 的存储器估算功率上限，mW | 使用 TCD 功率数据乘工作频率。与实际 IR drop、峰值电流和跨控制器并行另行核对 |
| `max_memories_per_step` | 单个 Step 同步测试的宏数量上限 | 同时检查总线扇出、数据返回和兼容性 |
| `max_steps_per_controller` | 控制器最多顺序执行多少 Step | 缩小通常增加控制器数与访问资源，重新比较面积和时间 |
| `max_test_time_per_controller` | 单控制器分组时使用的测试时间上限，带单位 | 根据宏容量、算法、操作周期和端口选择估算，读生成的测试时间 |
| `clock_partitioning` | 按时钟域或支持的同步时钟组规划 | 起步采用 `per_clock_domain`，跨域需满足工具对时序和并行的约束 |
| `single_memory_dimension_per_step` | 对同 Step 中存储器尺寸组合施加限制 | 混合尺寸要核对工具实际执行与对比周期 |
| `ControllerOptions/comparator_location` | 比较器放在接口或共享在控制器 | `per_interface` 和 `shared_in_controller` 改变返回数据位宽、面积和物理距离，BIRA 位置还受修复选项影响 |
| `ControllerOptions/algorithm`、`operation_set` | 默认故障激励与宏操作如何转译成时钟周期 | 保留厂商兼容默认值，明确真正存在的算法和操作集合 |
| `MemoryInterfaceOptions/scan_bypass_logic` | 宏在逻辑扫描测试期间的旁路实现选项 | `sync_mux` 等枚举以当前宏和版本为准，检查选择、初始化、X 和 ATPG 覆盖 |

功率字段填入以 mW 表示的数值，例如 `120`。时间字段应带单位，例如 `250us`，也可以写成等值的 `250000ns`。控制器分组预算只约束当前控制器，芯片测试总时间还取决于多控制器调度与访问开销。

工程运行配置默认采用 `500` mW、单步上限 `20` 个宏、控制器时间 `3353988.0ns`。下方四宏算例采用不同预算，以便演示如何计算。

### 四宏算例

![图 8 同一控制器内的 MBIST 分组](../figures/08_mbist_steps.svg)

教学示例采用同一个 100 MHz 时钟域，A 至 D 具有兼容的端口、操作集合及宏接口，各深度分别为 1024、1024、512、512。假设 TCD 功率系数分别为 0.65、0.60、0.45、0.42 mW/MHz，对应 65、60、45、42 mW。每步最多两宏、120 mW，则 A+B 为 125 mW 不可并行，A+C 为 110 mW，B+D 为 102 mW。组合 {A,C}、{B,D} 达到至少两步的数量下界。若工具、接口或项目规则要求不同深度不能并发，就需重新分组，这种情况下该组合仅用于说明预算计算。

为便于估算，假设本例选择 10N 的 March C−，每个基本存储器操作耗 1 个测试周期，无额外流水、装载、等待或 BIRA 成本。两个步骤分别由其最大深度决定，每个约 102.4 μs。单控制器依序执行约 204.8 μs，在 250 μs 教学预算内。若换为实际的两周期读操作，或加入背景和保持阶段，就要按真实 OperationSet、初始化及比较时刻重新计算。多个控制器同时运行时，要额外检查领域内功率总和。120 mW 的单步限制不自动等于两个控制器、边界电路和其它活动的供电预算。

## 4. 从目标故障选择算法后才配置名称

**March C−** 的设计背景是以线性访问量对 SRAM 执行规定的功能故障检测。它用两种背景与双向顺序组织读写，典型目标包括固定值、翻转、地址及给定激励和观测条件下的耦合故障。覆盖范围与位/字组织、宏映射和故障条件相关。

**SMarchCHKB** 将棋盘格及其反相、首地址检查和 March 遍历放进厂商算法。棋盘格的目的在于建立物理邻近单元的反相条件以观察状态相关错误，需检查逻辑位到物理位的映射。例如 A=0 时强迫邻近 B=0，在 A=0、B 应为 1 的背景下读取 B，可观察到错误。选择前按宏支持的背景、位映射、地址遍历和读写条件核对目标故障。

**LVMarchCMinus** 是 Tessent 中的 March C− 库实现，沿用其经典故障目标，用指令与循环编码六个阶段。判断可用性时检查宏支持的 OperationSet 和可编程指令资源，保留库内精确名称。不要以名称相近替代它。

例如修改默认算法可能改变新生成控制器需要的能力。如果已有控制器只支持一个硬编码算法，填写 `apply_algorithm` 不能加入新的硬件。可在创建配置之前设置 `ControllerOptions/algorithm` 和 `operation_set`，或先建立初始配置，确认控制器 wrapper 后在相应 `AdvancedOptions` 中加入额外算法及必要的 OperationSet，验证生成配置。软编程控制器要检查程序容量、操作及数据资源。用户自定义 Algorithm 要用项目文件及供应商宏仿真验证，不把数学的 `r0,w1` 直接当成引脚波形。

## 5. ICG、同步器、DEF 与宏保护

- **ICG。** 检查 MemoryBIST 的时钟是否通过门控，记录门控打开的测试阶段和极性。DRC 后用 `report_dft_clock_enables -post_drc` 查看工具识别的使能和处理结果，同时在门级仿真检查功能、进入测试、连续运行和退出四个阶段。
- **同步器。** 同步器的实现涉及 RTL 单元选择、工艺映射和是否使用带复位的单元。更改前先查本机规格支持、工艺同步器映射、复位需求和跨域时序。模板保持工艺默认。不能为了通过模型检查直接降低同步器实现要求。
- **DEF。** 使用同版层次实例名、坐标、尺寸和单位。无 DEF 可以先完成逻辑分组与仿真，物理分组的结论仍须后续核查宏位置和连接距离。
- **硬宏。** `is_hard_module` 管理对象是否允许内部修改，应区分模块与实例。硬宏用适合的宏测试描述和可访问端口。自动 black box 会改变可控性和观察范围，要记录对象和覆盖影响。

需要确认属性是否适用于当前对象时，先用 `report_config_syntax` 检查配置层，再用 `report_config_data` 查看生成值。

## 6. 沿脚本核查第一遍实施

从 `lab/production` 执行 `./run.sh mbist_plan` 查看规格，核对报告后执行 `./run.sh mbist`。计划阶段只验证当前规格，正式阶段插入硬件、生成图形并准备 DC 综合。

| 命令 | 作用和参数 |
|---|---|
| `set_context dft -no_rtl -design_id $id` | 以门级设计为输入，第一遍结果标识为 `rtl_mbist` |
| `set_tsdb_output_directory` | 为后续各个会话建立可继续读取的 TSDB 位置 |
| `read_cell_library`、`read_core_descriptions` | 前者提供标准单元测试模型，后者提供宏的访问、时序与修复描述 |
| `read_verilog ... -interface_only -exclude_from_file_dictionary` | 读取存储器接口，避免将宏行为模型作为待综合设计源 |
| `open_tsdb`、`read_design ... -view interface` | 按已配置的设计 ID 和视图读取子核，并保留其在父层需要的 DFT 数据 |
| `read_verilog`、`set_current_design` | 读取网表并选定顶层。也可使用以 `pre_dft_id` 标识的前置设计 |
| `set_design_level`、`set_dft_specification_requirements` | 选择芯片或物理块，启用 MemoryBIST、BoundaryScan 和可用的修复访问链 |
| `read_def`、`set_attribute_value ... is_hard_module` | 读取当前层次的物理信息，明确本阶段不可修改的模块 |
| `add_clocks 0 ... -period ... -label ...` | `0` 是时钟关断值。周期用于预算测试时间，标签用于区分报告中的时钟 |
| `add_dft_signals all_test`、`check_design_rules` | 登记测试控制并检查设计。比较时钟使能、控制点、黑盒和宏报告 |
| `set_config_value /DefaultsSpecification(user)/...` | 应用分组配置。生成规格之前可以按安装环境选择 `set_defaults_value` 接口 |
| `create_dft_specification`、`report_config_data` | 分别保存初始与修改后的规格。芯片分支在此设置边界扫描和辅助引脚 |
| `process_dft_specification -validate_only` | 仅检查规格。`mbist_plan` 在此结束，正式阶段再插入硬件 |
| `process_dft_specification`、`extract_icl` | 写入当前设计，提取实际仪器访问网络 |
