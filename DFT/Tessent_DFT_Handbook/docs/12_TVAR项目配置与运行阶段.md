# 12 TVAR 项目配置与运行阶段

[全书目录](../README.md) · [工程入口](../lab/production/README.md) · [下一章](13_MBIST输入分组与硬件配置.md)

## 1. 工程示例架构与阅读顺序

从本章开始，手册进入完整的门级工程实操部分。本工程以 `dft_demo_core` 作为标准物理块（Physical Block）示例，同时提供 `dft_demo_chip` 作为可选的芯片顶层示例，整个流程以已完成工艺映射的功能门级网表作为起点。按照层次化设计思路，应先在芯片顶层规划测试访问、时钟、供电和子核接口，再逐个完成各个物理块的 DFT 实现，最后回到父层完成系统集成。

需要注意与前 11 章的区别：前 11 章的四位平坦扫描实验使用环境变量 `DFT_PROJECT` 读取简化的单文件配置；而从本章起的工程主流程则采用集中式的 Tcl 数组 `TVAR` 来管理所有参数。这两套实验各自独立维护工艺库、TSDB 数据库和输出目录，互不干扰。

![图 6 门级工程的两遍插入与两次综合](../figures/06_production_flow.svg)

## 2. 配置工程目录与真实设计输入

在运行任何工程阶段之前，需要先对照下表准备四类核心配置文件，并核实其中的真实路径与模块名称：

| 配置文件 | 需要填写的核心内容 | 上手前的核对方式 |
|---|---|---|
| [top_setup.tcl](../lab/production/top_setup.tcl) | 主设计模块名、输入综合网表、存储器宏清单、功耗与链长预算、TAP、EDT、OCC 以及各阶段参数 | 逐项确认模块名、实例路径和端口名与当前门级网表完全一致 |
| [common_library.tcl](../lab/production/config/common_library.tcl) | Tessent 标准单元库、IO 测试模型、存储器 TCD、宏接口 Verilog 以及门级仿真库 | 逐个检查文件路径可读，且库中包含网表所例化的全部单元和宏 |
| [dc_setup.example.tcl](../lab/production/config/dc_setup.example.tcl) | 复制并改名为 `config/dc_setup.tcl`，配置 Design Compiler 的 `target_library`、`link_library` 等环境 | 核对 `.db` 时序库版本，确保存储器宏和 IO 单元在综合时能够正常链接 |
| [chip_overlay.example.tcl](../lab/production/config/chip_overlay.example.tcl) | 芯片顶层专用的 TAP 定义、复用功能引脚、子块数据库路径以及独立输出目录 | 待物理块级交付物全部生成后，再在芯片顶层引用与之匹配的视图 |

在阅读工程配置时，有两个容易让初学者困惑的命名需要提前说明：第一，`TVAR(edt,input_netlist)` 与 `TVAR(edt,mapped_netlist)` 分别指向第一遍综合后的完整合并网表和第二遍综合后的完整合并网表；第二，虽然第一遍和第二遍的设计标识分别命名为 `rtl_mbist` 和 `rtl_edt`，但名称中的 `rtl` 只是沿用工业界习惯的阶段代号，并不决定输入网表的格式——在本门级工程流程中，这两遍插入实际均运行在 `set_context dft -no_rtl`（门级输入）模式下。至于后端布线完成后的最终网表，则另由 `TVAR(layout,design_netlist)` 字段记录。

在配置文件加载机制方面，如果直接使用项目默认目录下的 `top_setup.tcl`，则无需设置环境变量 `TVAR_SETUP`；只有在需要切换至另一套项目配置时，才通过 `TVAR_SETUP` 指定新路径。此外，环境变量 `TVAR_OVERLAY` 专门用于加载芯片级或特定项目的增量覆盖文件，其中后读入的键值会自动覆盖主配置中的同名字段。全套配置与流程脚本均基于 Linux 环境和 Tcl 8.6 编写。

## 3. 理解 TVAR 配置数组的 Tcl 写法

下面节选了 `top_setup.tcl` 中的几行典型配置，用于说明 `TVAR` 数组的命名规则与数据结构：

```tcl
set TVAR(config,design_name) dft_demo_core
set TVAR(config,design_wrapper) block
set TVAR(mbist,clock_define) {{clk_mem 10ns mem_clk}}
set TVAR(mbist,max_power_per_step) 500
set TVAR(edt,channel_in) {edt_in0 edt_in1 edt_in2 edt_in3}
set TVAR(edt,input_channel_count) 4
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 指定输入网表和 TSDB 使用的顶层模块名；配置前应核对网表中的 `module dft_demo_core` 声明。 |
| 2 | 指定当前工程角色为物理块（`block`）；切换至芯片顶层项目时应改为 `top`，并同步配置真实的 TAP 和 BoundaryScan 端口。 |
| 3 | 定义 MBIST 使用的时钟列表。外层花括号可容纳多条记录，每条记录依次包含时钟节点名、带时间单位的周期以及报告标签。 |
| 4 | 设置 MBIST 单个测试步骤（Step）的估算功耗上限，单位为 mW；核查时应结合当前存储器宏的功率模型。 |
| 5 | 按测试机通道映射顺序列出四个 EDT 输入引脚；列表中的第 1 项固定绑定到 EDT 通道 1。 |
| 6 | 声明目标输入通道总数，其数值必须与第 5 行列表中的元素个数严格一致。 |

从 Tcl 语法上看，`TVAR` 数组的索引（例如 `mbist,clock_define`）本质上就是一个包含逗号的普通字符串。需要注意的是，在 `top_setup.tcl` 中给 `TVAR` 赋值仅仅是在内存中保存参数，并不会立刻修改设计；只有当对应的阶段脚本被执行并读取该键值后，才会将其转化为具体的 `add_clocks`、`set_config_value` 等 Tessent 命令。如果列表元素中包含带方括号的总线位号，务必使用 Tcl 列表或花括号妥善包裹。

## 4. 主流程运行阶段与目录产物划分

进入 `lab/production/` 目录后，即可按以下顺序依次推进全流程。为了方便命令行操作，`run.sh` 支持直接传入**数字编号（1–17）**作为阶段选择（同时完全兼容原有阶段名）；直接运行 `./run.sh` 可进入交互式编号菜单，运行 `./run.sh list` 可打印完整编号列表。建议在执行正式插入前，先运行对应的预览阶段，确认无误后再运行正式阶段：

```bash
./run.sh 1
./run.sh 3
./run.sh 4
./run.sh 6
./run.sh 7
./run.sh 8
./run.sh 10
./run.sh 11
./run.sh 12
./run.sh 13
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 对应 `mbist_plan`，预览第一遍插入：检查存储器宏识别、时钟定义、边界扫描配置与 DFT 规格，不写入正式设计输出。 |
| 2 | 对应 `mbist`，正式执行第一遍插入：插入 MBIST 与边界扫描硬件、提取 ICL、生成向量及第一遍 DC 启动脚本，并登记 `rtl_mbist`。 |
| 3 | 对应 `dc_mbist`，执行第一遍 Design Compiler 综合，并校验输出的完整门级网表，供第二遍 EDT 与 OCC 插入使用。 |
| 4 | 对应 `edt_plan`，预览第二遍插入：检查 EDT 通道映射、OCC 时钟截取点以及联合规格配置。 |
| 5 | 对应 `edt`，正式执行第二遍插入：写入 EDT/OCC 硬件、更新 ICL、生成第二遍 DC 启动脚本，并登记 `rtl_edt`。 |
| 6 | 对应 `dc_edt`，执行第二遍 Design Compiler 综合，并登记合并后的完整门级网表，供后续扫描插入使用。 |
| 7 | 对应 `scan_plan`，预览扫描插入：基于第二遍交付网表计算规划扫描链，便于提前审核链数、链长与测试点方案。 |
| 8 | 对应 `scan`，正式执行扫描链插入，保存 `gate_scan` 设计标识、扫描网表与实际扫描链报告。 |
| 9 | 对应 `atpg_dc`，启动独立 ATPG 会话，生成固定型故障测试向量，并核对链连通性测试与基本捕获。 |
| 10 | 对应 `atpg_ac`，在完成 OCC 高速波形核验并将 `atpg,fast_capture_reviewed` 设为 `yes` 后，生成转换故障测试向量。 |

其余辅助与后端阶段同样对应固定编号：`2` 为 `mbist_pattern_plan`（预览 MBIST 向量路径），`5` 与 `9` 分别为 `accept_dc_mbist` 与 `accept_dc_edt`（登记外部构建系统综合网表），`14` 为 `reta`（芯片级向量重定向），`15`–`17` 分别为 `post_import`、`atpg_post_dc` 与 `atpg_post_ac`（布线后导入与复验）。

如果所在团队的逻辑综合由独立的项目构建系统统一执行，则可以将上述第 3 行和第 6 行分别替换为 `./run.sh accept_dc_mbist` 和 `./run.sh accept_dc_edt`，用于直接登记外部综合生成的合并网表。另外，如果你在正式运行第 2 行前还不清楚实际的 MBIST 图形配置路径，可以先运行一次 `./run.sh mbist_pattern_plan`，在独立目录中生成初始的图形规格以供查阅。

整个工程运行过程中产生的各类文件会按职责自动归档到以下五个目录中：

| 工程输出目录 | 存放的具体内容 |
|---|---|
| `logfiles/` | 每次阶段调用的完整工具运行日志 |
| `Must_check/<stage>/` | 各阶段必须人工核查的关键报告，包括 DRC、时钟、宏清单、扫描链、覆盖率及 DC 交接记录 |
| `output/<stage>/` | 生成的 DFT 规格文件、测试向量、导出网表以及计划阶段预览结果 |
| `tsdb_outdir/` | 统一存放第一遍、第二遍、扫描插入及布线后的各阶段 design ID 与配套数据库文件 |
| `block_script/synthesis_outdir/` | 两遍 Design Compiler 综合各自独立的工作与构建目录 |

## 5. 项目扩展脚本（Hook）的执行时机

不同芯片项目的时钟、复位与约束条件千差万别。为了避免直接改动核心流程脚本，本工程通过 `TVAR` 提供了一系列扩展脚本接口（Hook），各字段在流程中的精确调用位置如下表所示：

| TVAR 扩展字段 | 在流程中的调用时机 |
|---|---|
| `mbist,commands_before_current_design` | 在读入父层视图与设计文件之后、执行 `set_current_design` 选定顶层之前 |
| `mbist,eco_before_drc`、`mbist,commands_before_drc` | 分别用于在 DRC 之前加载已确认的网表修订（ECO）以及补充第一遍 DRC 前置约束 |
| `mbist,commands_after_dftspec`、`mbist,commands_after_patspec` | 分别用于在生成第一遍 DFT 规格或测试向量规格之后，对配置树进行定制化修改 |
| `edt,commands_before_drc`、`edt,commands_after_dftspec` | 分别用于设置第二遍 DRC 前的控制条件，以及微调已生成的 EDT/OCC 实例属性 |
| `scan,commands_before_drc`、`tpi,commands_before_drc` | 分别用于设置扫描插入前的约束条件，以及启用测试点插入（TPI）时的专用约束 |
| `atpg,commands_before_drc`、`atpg_dc,commands_before_drc`、`atpg_ac,commands_before_drc` | 导入扫描模式后，先执行通用的 `atpg` 约束，再分别执行固定型（`atpg_dc`）或转换型（`atpg_ac`）专用约束 |

在公共库脚本 `flow_io.tcl` 中，辅助函数 `project_hook` 会按照列表顺序依次检查并加载上述配置中填写的 Tcl 文件；如果字段为空列表，则自动跳过。最后提醒一点：每当上游网表或架构配置发生变更时，请务必为受影响的下游阶段创建新的独立输出目录并重新生成交接记录，防止旧版本的模式描述与新版网表混用。
