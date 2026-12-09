# 12 TVAR 项目配置与运行阶段

[全书目录](../README.md) · [工程入口](../lab/production/README.md) · [下一章](13_MBIST输入分组与硬件配置.md)

## 1. 示例工程与阅读顺序

本项目以 `dft_demo_core` 为物理块，以 `dft_demo_chip` 为可选芯片顶层，使用已映射的功能门级网表作为起点。先在顶层规划测试访问、时钟、供电和核接口，再逐个完成物理块，最后在父层集成。前 11 章的四位平坦实验使用 `DFT_PROJECT` 读取自己的配置文件，工程项目使用下面的 `TVAR` 数组。两类实验各自管理库文件、TSDB 和输出目录。

![图 6 门级工程的两遍插入与两次综合](../figures/06_production_flow.svg)

## 2. 设置工程目录和真实输入

| 文件 | 填写内容 | 核对方式 |
|---|---|---|
| [top_setup.tcl](../lab/production/top_setup.tcl) | 主设计名、输入综合网表、宏清单、配置预算、TAP、EDT、OCC 与阶段设置 | 模块、实例路径和端口名应与当前门级网表一致 |
| [common_library.tcl](../lab/production/config/common_library.tcl) | Tessent 标准单元与 IO 测试模型、Memory TCD、宏 Verilog 与仿真库 | 逐个确认文件可读，库中存在网表使用的单元和宏 |
| [dc_setup.example.tcl](../lab/production/config/dc_setup.example.tcl) | 按工程生成自己的 `config/dc_setup.tcl`，配置 DC 的 `target_library`、`link_library` 等环境 | 核对时序库版本，以及宏、IO 等是否能从综合网表链接 |
| [chip_overlay.example.tcl](../lab/production/config/chip_overlay.example.tcl) | 芯片层的 TAP、复用端口、子块数据库和独立输出路径 | 块级生成结束后，再在芯片层使用与核交付相符的视图 |

`TVAR(edt,input_netlist)` 与 `TVAR(edt,mapped_netlist)` 分别指第一、第二遍合并综合网表。`rtl_mbist` 与 `rtl_edt` 是该工程的 design ID，名称中的 `rtl` 不决定网表类型。两遍在门级流程中均使用 `set_context dft -no_rtl`。布线后的输入另由 `TVAR(layout,design_netlist)` 记录。

直接使用项目目录内的 `top_setup.tcl` 时，无须设置 `TVAR_SETUP`。如需切换工程，可用该环境变量指定另一份配置。`TVAR_OVERLAY` 适合保存芯片或项目差异，后读入的值覆盖主设置。读入的配置和各阶段脚本采用 Tcl 8.6，运行环境为 Linux。

## 3. 阅读 TVAR 的 Tcl 示例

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
| 1 | 设置输入网表和 TSDB 使用的顶层模块名。检查 `module dft_demo_core` 声明。 |
| 2 | 选择物理块分支。切换芯片项目时使用 `top`，并配置实际 TAP 和 BoundaryScan 端口。 |
| 3 | 外层列表容纳多条时钟记录。每条依次是节点、带单位周期、报告标签。 |
| 4 | 设置 MBIST 单步骤的估算功耗上限，单位为 mW。检查使用的宏功率模型。 |
| 5 | 按测试机通道顺序列出四个入口，列表首项绑定 EDT 通道 1。 |
| 6 | 声明目标输入通道数，应与第 5 行的元素数一致。 |

数组索引实际是诸如 `mbist,clock_define` 的单个字符串。填写该字段只存入 Tcl 值。阶段脚本读取该值后，才通过 `add_clocks`、`set_config_value` 或其他具体命令应用。列表元素若包含总线方括号，应以 Tcl 列表或花括号保存。

## 4. 阶段与交付

从 `lab/production/` 执行下列主流程。计划阶段适合先生成规格或链报告，确认后才运行相应正式阶段。

```bash
./run.sh mbist_plan
./run.sh mbist
./run.sh dc_mbist
./run.sh edt_plan
./run.sh edt
./run.sh dc_edt
./run.sh scan_plan
./run.sh scan
./run.sh atpg_dc
./run.sh atpg_ac
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 检查第一遍宏、时钟、边界扫描与规格，不写正式设计输出。 |
| 2 | 插入硬件、提取 ICL、生成图形及第一遍 DC 启动文件，登记 `rtl_mbist`。 |
| 3 | 执行第一遍综合并核实完整网表，供 EDT 与 OCC 读取。 |
| 4 | 预览 EDT 通道、OCC 截取点与联合配置。 |
| 5 | 写入 EDT/OCC、第二遍 ICL 和 DC 启动文件，登记 `rtl_edt`。 |
| 6 | 完成并登记第二遍合并网表，供 Scan 使用。 |
| 7 | 从第二遍交付计算计划链，先审核链数、长度和测试点。 |
| 8 | 正式插入扫描，登记 `gate_scan` 及实际链表。 |
| 9 | 另启 ATPG 会话，以固定型模型生成序列，并核对链测试和捕获。 |
| 10 | 在完成 OCC 波形核验并启用 `atpg,fast_capture_reviewed` 后，生成转换故障测试。 |

若 DC 在项目构建系统运行，替换第 3、6 行为对应的 `accept_dc_mbist`、`accept_dc_edt`。如果缺少有效 MBIST 图形路径，在第 2 行前运行 `mbist_pattern_plan` 生成独立的初始图形规格。

| 目录 | 内容 |
|---|---|
| `logfiles/` | 每次调用的阶段日志 |
| `Must_check/<stage>/` | DRC、时钟、宏、扫描链、覆盖率及 DC 交接报告 |
| `output/<stage>/` | 规格文件、图形、网表、预览结果 |
| `tsdb_outdir/` | 第一遍、第二遍、扫描及布线后的 design ID 与相关文件 |
| `block_script/synthesis_outdir/` | 两遍独立的 DC 生成目录 |

## 5. 项目扩展脚本何时运行

| 字段 | 调用位置 |
|---|---|
| `mbist,commands_before_current_design` | 读入父层与设计输入之后，选定当前设计之前 |
| `mbist,eco_before_drc`、`mbist,commands_before_drc` | 分别用于已确认的设计修订和 DRC 前的设置 |
| `mbist,commands_after_dftspec`、`mbist,commands_after_patspec` | 分别修改已建立的 DFT 规格或图形规格 |
| `edt,commands_before_drc`、`edt,commands_after_dftspec` | 定义第二遍控制条件及 EDT/OCC 实例属性 |
| `scan,commands_before_drc`、`tpi,commands_before_drc` | 设置扫描模式与测试点条件 |
| `atpg,commands_before_drc`、`atpg_dc,commands_before_drc`、`atpg_ac,commands_before_drc` | 导入扫描模式后先应用共同条件，再应用对应故障模式的设置 |

在 `flow_io.tcl` 中，`project_hook` 依列表顺序检查并读取实际项目 Tcl，空列表不执行。布局或上游配置变化后，先为受影响结果建立独立目录，再生成新的交接记录，防止旧模式与新网表混合。
