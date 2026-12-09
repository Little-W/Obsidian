# 17 Scan 与 ATPG 工程实操

[全书目录](../README.md) · [上一章](16_边界扫描_EDT与OCC联合插入.md) · [下一章](18_层次化重定向与布线后复验.md)

## 1. 从第二遍输出建立扫描设计

这个实验以单物理块和单 EDT 控制器为例。第二遍插入完成后准备 **同一版本的第二遍 TSDB 和包含 EDT、OCC 的门级网表**。随后在 Tessent Scan 中替换或识别扫描单元、分配链并连接到 EDT。ATPG 读取扫描插入后的设计和模式，分别为固定型与转换故障生成图形。

| 会话 | 读取 | 主要输出 |
|---|---|---|
| `scan_plan` | `tsdb_outdir` 中的 `rtl_edt`、`edt,mapped_netlist`、标准单元库、必要的扫描 TCD | `chains.planned.rpt` 和 DRC 摘要 |
| `scan` | 与 `scan_plan` 相同的设计输入 | `gate_scan` 的 TSDB、`*_scan.v`、实际链表、扫描单元表 |
| `atpg_dc` | `tsdb_outdir` 的 `gate_scan` 与保存的扫描模式 | 固定型覆盖统计、串行链测试、串行与并行图形及 STIL |
| `atpg_ac` | 同一 `gate_scan` 与经过验证的 OCC 快速捕获设置 | 转换故障统计、图形及对应捕获波形的核查输入 |

`scan_plan` 和 `scan` 从同一份输入独立运行。计划阶段只提供链分配报告。每次 ATPG 启动新会话，通过 `tsdb_outdir` 读取正式结果并写到自身目录，固定型和转换故障的报告及图形相互独立。

## 2. 设置 TVAR 与执行阶段

运行前检查这些变量。它们位于 [top_setup.tcl](../lab/production/top_setup.tcl)。同一设计的各阶段应使用同一份项目设置文件。

| 字段 | 教学取值 | 作用与检查方法 |
|---|---|---|
| `edt,mapped_netlist` | `results/dft_demo_core.rtl_edt.mapped.v` | 读取第二遍完成后的综合网表。确定顶层名、插入逻辑和工艺库版本 |
| `scan,edt_instance` | `{}` 或一个实例路径 | 留空时查询 ICL 对应的实例。候选结果必须唯一，否则显式填写当前网表中的实例路径 |
| `scan,mode` | `edt_mode` | 保存扫描链及压缩器的组织方式，后续 ATPG 由 `import_scan_mode` 读取 |
| `scan,test_point_num` | 工程默认 `1000`，初次可改为 `0` | 初次运行不插入测试点。大于零时启用测试点分析，并核查额外单元、时序和测试覆盖变化 |
| `scan,mem_tcd_scan` | `{}` | 如果宏或硬核提供预置扫描段，在此列出相应描述。按需要核查链端、长度和使能 |
| `scan,commands_before_drc` | Tcl 文件列表 | 设置当前设计的扫描条件，例如复位的非激活状态和测试时钟选择 |
| `tpi,commands_before_drc` | Tcl 文件列表 | 仅在启用测试点时执行，设置候选测试点或相关约束 |
| `atpg,commands_before_drc`、`atpg_dc,commands_before_drc`、`atpg_ac,commands_before_drc` | 分别填写共同设置和对应模式的专用设置 | 先执行共同设置，再执行当前故障模式的设置。使用与仿真一致的启动过程与静态信号 |
| `atpg,fast_capture_reviewed` | 初始 `no` | 验证 OCC 的波形、时钟来源和捕获条件后才启用转换故障阶段 |

首次运行以单 EDT 和不启用测试点的方案为例。保持转换故障阶段关闭，先完成硬件和低速测试。

```tcl
set TVAR(scan,edt_instance) {}
set TVAR(scan,mode) edt_mode
set TVAR(scan,test_point_num) 0
set TVAR(scan,mem_tcd_scan) {}
set TVAR(atpg,fast_capture_reviewed) no
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 留空时查询当前设计中实际的 EDT 实例。若候选不唯一，填入从当前门级层次中核实的一个实例路径。 |
| 2 | 指定保存的扫描模式名。后续 ATPG 的导入使用同一字段。 |
| 3 | 不启用测试点分析，用于建立扫描实现、链长度与覆盖率的初始结果。 |
| 4 | 当前示例不加载附加的宏扫描段描述。若集成带扫描段的硬核，应填写对应 TCD 文件列表。 |
| 5 | 默认暂不启动转换 ATPG。确认 OCC 仿真和时序后，再将该项设为 `yes`。 |

从 `lab/production/` 启动。先确认 `top_setup.tcl` 选择的设计、模式与第二遍交接记录一致。

```bash
./run.sh scan_plan
./run.sh scan
./run.sh atpg_dc
./run.sh atpg_ac
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 以 `scan_plan` 运行 Scan 与 ATPG 入口，初始化映射网表、验证扫描规则和计算计划链。日志记录该次分析，不写正式扫描设计。 |
| 2 | 以 `scan` 在新会话执行正式插入。保存 `gate_scan`、实际链表和网表。 |
| 3 | 仍使用同一脚本入口，以 `atpg_dc` 加载 `gate_scan`，运行固定型 ATPG。确认串行链测试与基本捕获可用。 |
| 4 | 以 `atpg_ac` 建立独立的快速捕获和转换故障图形。其日志和输出目录有别于固定型测试。 |

## 3. Scan 逐条解析

完整实现见 [4_scan_atpg.tcl](../lab/production/block_script/4_scan_atpg.tcl) 的 Scan 分支。本节按脚本执行顺序解释，便于将日志与命令对应。

| 步骤与命令 | 在本项目中的含义 |
|---|---|
| `require_stage dc_edt $previous $mapped` | 核对第二遍完成记录与设计 ID，并取得该阶段的 TSDB 路径。读取第二遍 DC 正式交接 |
| `input_file $TVAR(edt,mapped_netlist)` | 将路径按项目目录解析并检查可读性。它包含第二遍插入后的映射逻辑 |
| `set_context dft -scan ...` | 进入扫描插入上下文。启用测试点时还设置 `-test_points -no_rtl`。结果保存为 `gate_scan` |
| `read_cell_library`、`open_tsdb $tsdb_outdir` | 加载标准单元的测试模型，并打开第二遍的 TSDB。库应能识别综合网表中的功能和扫描单元 |
| `read_core_descriptions` | 逐个读取 `scan,mem_tcd_scan` 中的宏扫描描述，使工具能够识别预先实现的扫描段 |
| `read_verilog $mapped`、`read_design ... -design_id rtl_edt -no_hdl` | 分别读取新的门级网表和匹配的 DFT 数据。`-no_hdl` 避免从 TSDB 再加载第二份 HDL |
| `set_current_design $top`、`project_hook scan,commands_before_drc` | 选定模块，再应用项目的时钟、复位与扫描条件。启用测试点时接着执行 `tpi,commands_before_drc` |
| `check_design_rules`、`report_drc_rules -fails_summary` | 检查候选单元是否可移位和捕获，并输出失败汇总。定位到具体时序单元及其时钟和异步引脚 |
| `set_test_point_analysis -total_number $point_num`、`analyze_test_points`、`report_test_points` | 启用测试点时设置分析目标、选择测试点并报告实际结果。比较控制点与观察点数量及位置 |
| `get_icl_module -filter tessent_instrument_type==mentor::edt` | 若未设置实例路径，先取得设计中 EDT 仪器对应的模块 |
| `get_instance -of_module $module`、`get_name_list` | 逐个模块查找实际实例。脚本只接受一个实例，避免在多 EDT 设计中选择错误控制器 |
| `add_scan_mode ... -edt_instance ...` | 把当前扫描模式绑定到该 EDT 实例，使用实际压缩器接口组织链 |
| `analyze_scan_chains`、`report_scan_chains` | 先计算候选分区、链段和连接，再输出计划链报告。比较各域的实际链数、最短链、最长链和未纳入扫描的单元 |
| `insert_test_logic -write_in_tsdb on` | 正式插入并把设计与模式写入 TSDB。计划阶段不执行此命令 |
| `report_scan_chains`、`report_scan_cells` | 记录实施后的链、单元与次序。若实现与规划不符，使用实际报告进行仿真和交接 |
| `project_hook scan_tpi,commands_after_insert`、`write_design ... -verilog -replace` | 执行插入后查询，再导出网表。此处宜用于查询和报告，避免修改已保存于 TSDB 的电路结构 |
| `flow_record scan $scan_id $export` | 在扫描输出目录写完成记录，为下一阶段提供可核对的输入标识 |

**计算练习。** 假设 40,000 个单元可将其分配到 400 条链，忽略分区时平均链长为 100。如果其中一个供电域有 12,000 个单元且只分到 90 条链，该域最长链至少为 `ceil(12000/90)=134`，超过例中的 115。即使总体预算充足，也应增加该域的链数，或重新评估 EDT 分配和链长预算。修改后重新运行链分析，再以实际报告复核。

## 4. ATPG 逐条解析

[同一实现文件](../lab/production/block_script/4_scan_atpg.tcl)中的 ATPG 分支处理两种故障模型。`atpg_dc` 适合先检查低速移位、复位、输入约束和基本捕获。`atpg_ac` 还需通过 OCC 产生项目定义的发射与捕获时钟。以 LOC 为例，先结束移位并切换扫描使能，再用功能路径发射，最后捕获响应。验证时要在寄存器的实际时钟引脚检查脉冲数、相邻脉冲间隔和跨域关系。

| 步骤与命令 | 在本项目中的含义 |
|---|---|
| `string match *_ac $stage` | 从阶段名判断是否配置快速捕获，随后核查转换测试是否已完成时钟方案评审 |
| `require_stage scan $scan_id $export`、`prepare_stage $stage` | 查找同一工程的扫描结果，再创建当前 ATPG 目录。目录已存在时保留原结果并终止启动 |
| `set_context patterns -scan` | 选择扫描图形生成上下文。第二遍配置和扫描插入已完成，此处建立故障测试 |
| `read_cell_library`、`open_tsdb`、`read_design ... -design_id gate_scan` | 读取标准单元模型、必要的附加单元模型、最终扫描设计及其扫描模式数据 |
| `set_current_design $top`、`set_current_mode $stage` | 选定当前设计，并以阶段名建立独立的 ATPG 模式 |
| `import_scan_mode ...` | 导入 Scan 阶段保存的链和 EDT/OCC 配置。转换阶段追加 `-fast_capture_mode on`，固定型不启用该选项 |
| `project_hook atpg,commands_before_drc`、`project_hook $variant,commands_before_drc` | 先运行共同设置，再运行模式设置。适合分别处理通用复位与 PLL/OCC 捕获条件 |
| `set_system_mode analysis`、`report_drc_rules -fails_summary` | 展开测试模型并进入分析状态。查看无法移位、捕获或观测的对象，优先修正时钟与模型问题 |
| `set_fault_type ...`、`add_faults -all` | 固定型选 `stuck`，转换型选 `transition`。在当前模型范围内建立故障集合 |
| `create_patterns`、`report_statistics -detailed_analysis` | 生成测试图形，再查看故障总数、已检测、不可测试、未检测和中止类别。按项目所用覆盖率定义解读结果 |
| `write_tsdb_data -replace` | 保存当前模式下可后续读取的 ATPG 数据。不同阶段的输出目录使两种故障结果可以独立使用 |
| `write_patterns ... -verilog -serial -pattern_sets chain -replace` | 导出仅供串行链测试的图形，查找压缩通道、实际扫描连接和移位控制问题 |
| `write_patterns ... -verilog -serial -replace` | 导出串行 Verilog 图形，按实际外部访问顺序执行装载、捕获和卸载 |
| `write_patterns ... -verilog -parallel -pattern_sets scan -replace` | 导出并行扫描测试图形，可较快检查捕获和预期响应 |
| `write_patterns ... -stil -replace`、`flow_record $stage $input_id` | 导出 STIL，再写阶段完成记录。交付测试程序前还需核对测试机时序、波形表、引脚次序和图形仿真 |

## 5. 按症状复查

| 现象 | 先查 | 验证动作 |
|---|---|---|
| Scan 找不到 EDT 实例 | `rtl_edt` 的 ICL 数据、门级网表及实例路径 | 输出 ICL 模块类型和当前层次名，检查综合网表中是否仍保留压缩器 |
| Scan 计划能生成，但候选链明显短缺 | 扫描库、分区、保护属性和复位/时钟规则 | 统计 DRC 涉及的单元，核查其库定义与每个测试时钟域 |
| ATPG 无法导入模式 | 当前 TSDB、`gate_scan` 设计 ID、`scan,mode` | 从正式的 `scan` 目录读取，比较模式名与链报告 |
| 并行捕获通过，串行链测试失败 | EDT 通道次序、扫描等效模型、链重排及边沿 | 从第一条失配链开始，比对逐拍移位的输入、输出和时钟边沿 |
| 固定型通过，转换检测量明显偏低 | 快速捕获设置、时钟约束及转换故障分类 | 在目标域检查发射和捕获两次脉冲，分别统计受约束、未检测与已检测故障 |
| 修改约束后覆盖率上升 | 分母和故障分类是否变化 | 用同一故障模型、同一设计和同一排除范围重算，检查已检测故障数与覆盖率 |

在层次化设计中，用核的内部模式生成可重定向图形，核外模式覆盖核边界和互连。每个核的 EDT 实例、内部模式及其捕获条件应独立记录。芯片级重定向与布线后的复核见[第 18 章](18_层次化重定向与布线后复验.md)。

## 6. 添加项目的复位设置

[复位扩展示例](../lab/production/hooks/reset_inactive.example.tcl)包含一条 `add_input_constraints -c1 rst_n`。`-c1` 将 `rst_n` 在相应测试模型中视为常量 1，适用于该信号在测试期间一直保持非激活的低有效输入复位。采纳这个条件时，将文件复制到项目目录的 `hooks` 子目录，再把路径加入 `TVAR(scan,commands_before_drc)` 和 `TVAR(atpg,commands_before_drc)`。前者在扫描 DRC 前执行，后者在扫描模式导入后、ATPG 分析前执行。若启动过程确实需要复位脉冲，应使用对应测试过程描述启动和退复位顺序，按实际测试阶段设置约束。

测试点分析建议安排为一个独立实验。先以 `scan,test_point_num=0` 获取当前配置的链表、覆盖统计和图形数。再用相同网表、库和故障模型启用测试点，对照新增单元、最长链、功能与测试时序、已检测故障数以及图形数。控制点改变测试模式下的可控性，观察点提供额外响应位置。用功能等价检查确认关闭相应测试功能时保持原有行为。
