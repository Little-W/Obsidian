# 17 Scan 与 ATPG 工程实操

[全书目录](../README.md) · [上一章](16_边界扫描_EDT与OCC联合插入.md) · [下一章](18_层次化重定向与布线后复验.md)

## 1. 基于第二遍综合输出建立扫描设计

本章以单个物理块搭配单个 EDT 控制器为例，演示完整的门级扫描链插入与 ATPG 测试向量生成流程。进入本阶段的前提，是准备好**来自同一版本的第二遍 TSDB 数据库以及包含 EDT 与 OCC 硬件的完整门级合并网表**。在此基础上，Tessent Scan 负责识别或替换扫描触发器、规划扫描链并将其无缝连接到 EDT 压缩器；随后，ATPG 会话读取保存好的扫描设计与扫描模式，分别针对固定型故障和转换故障生成测试向量。

下表清晰展示了这四个独立会话各自的输入与产出：

| 会话阶段 | 核心读取输入 | 主要阶段产出 |
|---|---|---|
| `scan_plan` | `tsdb_outdir` 中的 `rtl_edt`、`edt,mapped_netlist`、标准单元库与可选的宏扫描 TCD | 规划扫描链报告（`chains.planned.rpt`）与插入前 DRC 摘要 |
| `scan` | 与 `scan_plan` 完全相同的设计输入 | `gate_scan` 设计标识、`*_scan.v` 扫描网表、实际扫描链报告与扫描单元清单 |
| `atpg_dc` | `tsdb_outdir` 中的 `gate_scan` 及保存的物理扫描模式 | 固定型故障覆盖率报告、串行链测试向量、串行/并行 Verilog 测试平台与 STIL 文件 |
| `atpg_ac` | 同一 `gate_scan` 设计，以及经过波形评审的 OCC 快速捕获配置 | 转换故障覆盖率报告、转换测试向量以及用于捕获波形核查的仿真输入 |

在运行隔离机制上，`scan_plan` 和 `scan` 均基于同一份上游输入独立启动，但 `scan_plan` 只输出链规划报告而不写入正式数据库；随后的 `atpg_dc` 和 `atpg_ac` 则各自启动全新会话，从 `tsdb_outdir` 读取正式扫描结果，并将各自的报告与向量写入相互独立的目录中，确保固定型与转换型结果互不干扰。

## 2. 配置相关 TVAR 参数并按序执行

在启动扫描与 ATPG 之前，请先在 [top_setup.tcl](../lab/production/top_setup.tcl) 中核对以下九组关键参数，并确保同一设计的各个阶段始终读取同一份配置文件：

| TVAR 配置字段 | 本工程教学取值 | 作用说明与核查方法 |
|---|---|---|
| `edt,mapped_netlist` | `results/dft_demo_core.rtl_edt.mapped.v` | 指向第二遍综合完成后的完整门级网表；需核实顶层名、EDT/OCC 逻辑及工艺库版本 |
| `scan,edt_instance` | `{}` 或显式实例路径 | 留空时脚本自动从 ICL 查询唯一的 EDT 实例；如果设计包含多个 EDT 控制器，则必须在此显式填写目标实例路径 |
| `scan,mode` | `edt_mode` | 物理扫描模式名称，用于保存链与压缩器的组织方式，供后续 ATPG 通过 `import_scan_mode` 读取 |
| `scan,test_point_num` | 工程默认 `1000`，首次建议改为 `0` | 设为 `0` 表示暂不插入测试点，便于建立基准；大于 0 时启用测试点分析，需同步评估面积、时序与覆盖率收益 |
| `scan,mem_tcd_scan` | `{}` | 当存储器宏或硬核内部自带预置扫描段时，在此列出对应的 TCD 文件，并核查链端、长度与使能 |
| `scan,commands_before_drc` | Tcl 扩展文件列表 | 用于设置扫描插入前的通用约束，例如异步复位保持无效和测试时钟选择 |
| `tpi,commands_before_drc` | Tcl 扩展文件列表 | 仅在启用测试点插入（`test_point_num > 0`）时加载，用于设置测试点候选范围与相关限制 |
| `atpg,commands_before_drc`、`atpg_dc,commands_before_drc`、`atpg_ac,commands_before_drc` | 分别填写通用约束与各故障模式专用约束 | 先执行通用的 `atpg` 约束，再执行当前模式专用约束；需确保启动过程与静态信号同门级仿真完全一致 |
| `atpg,fast_capture_reviewed` | 初始设为 `no` | 安全门禁开关：只有在完成 OCC 捕获波形、时钟源与时序评审后，才允许设为 `yes` 以开启转换故障阶段 |

对于初次运行，建议采用“单 EDT + 关闭测试点 + 先关闭转换故障阶段”的稳妥策略，优先跑通硬件链结构与低速固定型测试：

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
| 1 | 留空表示由脚本自动检索当前设计中唯一的 EDT 控制器实例；若存在多个候选实例，需手动填入核实后的精确路径。 |
| 2 | 设定物理扫描模式名为 `edt_mode`，后续 ATPG 阶段将读取同一个字段名。 |
| 3 | 关闭测试点分析（设为 0），用来获取不加测试点时的扫描链长度与覆盖率基准数据。 |
| 4 | 本示例不加载额外的宏扫描段描述；如果设计集成了带预置扫描段的硬核，需在此补充对应 TCD 列表。 |
| 5 | 默认保持转换故障门禁关闭；待完成 OCC 高速脉冲仿真与时序签核后，再改为 `yes`。 |

确认 `top_setup.tcl` 中的设计名、模式名与第二遍交接记录一致后，即可在 `lab/production/` 目录下依次执行以下四个阶段：

```bash
./run.sh scan_plan
./run.sh scan
./run.sh atpg_dc
./run.sh atpg_ac
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 启动 `scan_plan` 计划阶段：加载映射网表、检查扫描规则并计算规划扫描链；日志记录完整分析过程，但不写出正式设计。 |
| 2 | 启动新会话执行正式 `scan` 插入，并将 `gate_scan`、实际扫描链报告和扫描网表保存至目标目录。 |
| 3 | 调用同一入口脚本的 `atpg_dc` 分支，读取 `gate_scan` 并生成固定型故障测试向量，优先验证串行链连通性与基本捕获。 |
| 4 | 在满足快速捕获评审条件后运行 `atpg_ac`，生成独立的转换故障测试向量，其日志与产物与固定型阶段完全隔离。 |

## 3. Scan 阶段核心命令逐条解析

完整的扫描插入代码位于 [4_scan_atpg.tcl](../lab/production/block_script/4_scan_atpg.tcl) 的 Scan 分支。下表按脚本实际执行顺序列出了每一步的作用，方便你在阅读日志时逐行对照：

| 执行步骤与核心命令 | 在本工程中的具体作用 |
|---|---|
| `require_stage dc_edt $previous $mapped` | 校验第二遍 DC 综合交接记录、设计 ID 与合并网表完整性，并获取对应的 TSDB 路径 |
| `input_file $TVAR(edt,mapped_netlist)` | 解析第二遍综合网表的路径并检查文件可读性 |
| `set_context dft -scan ...` | 进入扫描插入上下文（启用测试点时会自动追加 `-test_points -no_rtl`），并将本阶段设计标识设为 `gate_scan` |
| `read_cell_library`、`open_tsdb $tsdb_outdir` | 读入标准单元的 Tessent 测试模型并打开第二遍 TSDB；库文件必须能完整识别网表中的功能与扫描单元 |
| `read_core_descriptions` | 遍历读取 `scan,mem_tcd_scan` 中的存储器宏扫描描述，帮助工具识别硬核内部预先构建的扫描段 |
| `read_verilog $mapped`、`read_design ... -design_id rtl_edt -no_hdl` | 分别加载第二遍综合后的门级网表以及匹配的 DFT 配套数据；`-no_hdl` 防止从 TSDB 重复加载旧 HDL |
| `set_current_design $top`、`project_hook scan,commands_before_drc` | 选定当前顶层模块并加载项目的时钟、复位与扫描约束；若启用测试点，接着加载 `tpi,commands_before_drc` |
| `check_design_rules`、`report_drc_rules -fails_summary` | 检查所有候选触发器是否满足移位和捕获条件并输出违规汇总；若有报错，先定位具体触发器及其时钟/复位引脚 |
| `set_test_point_analysis -total_number $point_num`、`analyze_test_points`、`report_test_points` | 启用测试点时，设定目标总数、分析最佳插入位置并报告实际选出的控制点与观察点数量及位置 |
| `get_icl_module -filter tessent_instrument_type==mentor::edt` | 当用户未显式指定 EDT 实例路径时，先通过 ICL 过滤查出设计中 EDT 仪器对应的模块类型 |
| `get_instance -of_module $module`、`get_name_list` | 依据模块类型查找网表中的具体实例路径；脚本强制要求结果唯一，避免在多 EDT 设计中误连控制器 |
| `add_scan_mode ... -edt_instance ...` | 创建物理扫描模式并将其绑定到上述 EDT 实例，按实际压缩器接口组织扫描链 |
| `analyze_scan_chains`、`report_scan_chains` | 计算各时钟/电源域的候选分区、链段与连线，并输出规划链报告；重点核对各域链数、最短链、最长链及未扫描单元 |
| `insert_test_logic -write_in_tsdb on` | 正式执行扫描单元替换与连线缝合，并将设计与模式写回 TSDB（计划阶段 `scan_plan` 不执行此步） |
| `report_scan_chains`、`report_scan_cells` | 输出插入完成后的正式扫描链与扫描单元清单；如果实际结果与规划有细微差异，后续仿真与交接一律以正式报告为准 |
| `project_hook scan_tpi,commands_after_insert`、`write_design ... -verilog -replace` | 运行插入后自定义查询并导出最终扫描网表；此扩展点应仅用于查询和报告，切勿修改已写入 TSDB 的电路结构 |
| `flow_record scan $scan_id $export` | 在扫描输出目录写入正式完成记录，为下游 ATPG 阶段提供可校验的输入凭据 |

**分域链长核算练习：** 假设设计共有 40,000 个扫描触发器并计划分配到 400 条链中，在不考虑分域的情况下平均链长为 100。但是，如果其中一个独立供电域包含 12,000 个触发器却只分到了 90 条链，那么该供电域的最长链至少为 $\lceil 12000 / 90 
ceil = 134$，已经明显超出了前文设定的 115 上限。这说明即便总体链数预算充足，局部域分配不均仍会导致最长链超标；遇到这种情况，应当增加该供电域的链数配额，或重新评估 EDT 通道分配与链长预算，修改后重新运行 `analyze_scan_chains` 并以实际报告复核。

## 4. ATPG 阶段核心命令逐条解析

[4_scan_atpg.tcl](../lab/production/block_script/4_scan_atpg.tcl) 中的 ATPG 分支统一支持固定型与转换型两种故障模型。在工程顺序上，应先通过 `atpg_dc` 验证低速移位、异步复位、输入约束和基础捕获；待全部通过后再启动 `atpg_ac`，借助 OCC 产生项目定义的高速发射与捕获时钟脉冲。以 LOC 模式为例，移位结束后先切换 `scan_en` 为 0，再由 OCC 发出两个高速脉冲依次驱动功能路径发射跳变和捕获响应。验证时必须在触发器的真实时钟引脚处检查脉冲数量、脉冲间隔以及跨时钟域隔离关系。

| 执行步骤与核心命令 | 在本工程中的具体作用 |
|---|---|
| `string match *_ac $stage` | 依据阶段名判断是否属于快速捕获转换测试，并强制校验 `atpg,fast_capture_reviewed` 门禁开关 |
| `require_stage scan $scan_id $export`、`prepare_stage $stage` | 核对同一工程的正式扫描记录，再创建当前 ATPG 独立输出目录（若目录已存在则报错终止，防止误覆旧数据） |
| `set_context patterns -scan` | 切换到面向扫描结构的测试向量生成上下文，基于已完成的扫描设计建立故障测试 |
| `read_cell_library`、`open_tsdb`、`read_design ... -design_id gate_scan` | 依次加载标准单元库、附加单元模型、正式扫描网表（`gate_scan`）及扫描模式数据 |
| `set_current_design $top`、`set_current_mode $stage` | 选定当前测试顶层，并以阶段名创建独立的 ATPG 模式，避免覆盖另一故障模型的模式数据 |
| `import_scan_mode ...` | 导入 Scan 阶段保存的扫描链与 EDT/OCC 配置；转换故障阶段会自动追加 `-fast_capture_mode on`，固定型阶段不启用 |
| `project_hook atpg,commands_before_drc`、`project_hook $variant,commands_before_drc` | 先应用通用 ATPG 约束（如复位），再应用当前模式专用约束（如 PLL/OCC 快速捕获条件） |
| `set_system_mode analysis`、`report_drc_rules -fails_summary` | 展开测试模型进入分析状态并输出 DRC 摘要；若存在无法移位、捕获或观测的报错，优先修正时钟与模型配置 |
| `set_fault_type ...`、`add_faults -all` | 固定型阶段选用 `stuck`，转换型阶段选用 `transition`，并在当前设计范围内建立完整故障集合 |
| `create_patterns`、`report_statistics -detailed_analysis` | 生成测试向量并输出详尽统计，包括故障总数、已检出、不可测、未检出及中止（Abort）数，按项目覆盖率口径核对 |
| `write_tsdb_data -replace` | 将当前 ATPG 模式的向量与故障数据写回 TSDB；不同阶段分离保存，便于各自独立调用或向上重定向 |
| `write_patterns ... -verilog -serial -pattern_sets chain -replace` | 专门导出串行链连通性测试向量，用于第一时间定位压缩通道映射、扫描连接和移位控制问题 |
| `write_patterns ... -verilog -serial -replace` | 导出完整的串行 Verilog 测试向量，按真实外部引脚顺序逐拍仿真装载、捕获和卸载过程 |
| `write_patterns ... -verilog -parallel -pattern_sets scan -replace` | 导出并行扫描 Verilog 测试向量，用于以较高仿真速度批量检查捕获逻辑与预期响应 |
| `write_patterns ... -stil -replace`、`flow_record $stage $input_id` | 导出 STIL 文件并写入本阶段完成记录；正式交付量产测试机前，还需核对时序表、波形、引脚顺序与仿真结果 |

## 5. 按典型症状快速排查 Scan 与 ATPG 问题

| 遇到的异常现象 | 首先核查的对象 | 推荐的验证与定位动作 |
|---|---|---|
| Scan 阶段找不到 EDT 控制器实例 | `rtl_edt` 的 ICL 数据、第二遍门级网表及实例路径 | 打印 ICL 查到的模块类型与当前网表层次名，核查综合过程中是否误优化或重命名了压缩器 |
| 规划链能够生成，但候选扫描单元明显偏少 | 工艺扫描库、分域约束、保护属性及复位/时钟 DRC | 统计未进入扫描链的触发器数量及其对应的 DRC 规则号，逐项检查库定义与各时钟域可达性 |
| ATPG 阶段无法导入物理扫描模式 | 当前打开的 TSDB 路径、`gate_scan` 设计 ID 与 `scan,mode` | 确认读取的是正式 `scan` 阶段的输出目录，并比对两次使用的模式名称和扫描链报告 |
| 并行捕获仿真通过，但串行链测试失败 | EDT 通道顺序、扫描等价单元模型、后端重排与时钟边沿 | 从第一条报失配的扫描链入手，逐拍比对移位输入、链尾输出与采样时钟沿 |
| 固定型测试正常，但转换故障覆盖率偏低 | 快速捕获配置、OCC 时钟约束与转换故障未检出分类 | 在目标时钟域触发器引脚处核对高速发射与捕获双脉冲，分别统计受约束、不可测与未检出故障 |
| 修改约束后报告中的覆盖率突然升高 | 故障总数分母与排除类别是否发生了变化 | 固定同一版网表、同一故障模型和同一排除范围重新核算，同时对比“绝对检出故障数”与百分比 |

在层次化 SoC 工程中，物理块内部采用核内模式生成可重定向的测试向量，而核外模式则用于覆盖核边界与顶层互连；每个子核的 EDT 实例路径、内部模式名及捕获条件都应独立建档。关于芯片顶层重定向和布线后复验的完整做法，请参阅[第 18 章 层次化重定向与布线后复验](18_层次化重定向与布线后复验.md)。

## 6. 为项目添加复位约束与规划测试点对比实验

在配套目录中，[复位扩展示例](../lab/production/hooks/reset_inactive.example.tcl) 仅包含一条 `add_input_constraints -c1 rst_n` 命令。其中 `-c1` 表示在测试模型中将 `rst_n` 固定为常量 1，适用于低电平有效且在整个扫描测试期间始终保持无效的异步复位端口。要在真实项目中启用该约束，可将其复制到项目自身的 `hooks` 目录，并将路径同时填入 `TVAR(scan,commands_before_drc)` 与 `TVAR(atpg,commands_before_drc)`——前者在扫描插入 DRC 前生效，后者在导入扫描模式后、ATPG 分析前生效。需要提醒的是，如果芯片测试初始化确实需要施加一次复位脉冲，则不能使用静态常量约束，而必须在测试过程中明确描述复位激活与释放的时序步骤。

至于**测试点插入（TPI，Test Point Insertion）**，建议将其安排为一次严格控制变量的对照实验：首先，将 `scan,test_point_num` 设为 `0` 跑完一轮扫描与 ATPG，记录基准扫描链长、覆盖率统计和向量条数；其次，保持网表、工艺库与故障模型完全不变，仅开启测试点并重跑流程；最后，逐项对比新增单元面积、最长链变化、功能与测试模式时序、绝对检出故障数以及向量总数。原理上，控制点（Control Point）用于改善测试模式下的内部可控性，观察点（Observation Point）则用于增加内部节点的响应观测路径；无论插入哪种测试点，完成后都必须执行功能等价性验证，确保关闭测试使能后电路的正常功能行为完全不变。
