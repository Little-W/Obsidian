# Tessent DFT 门级工程流程

本工程流程以 `dft_demo_core` 作为物理块（Physical Block）示例，从 Design Compiler 已完成工艺映射的功能门级网表起步，演示工业界常见的两遍插入流程：第一遍插入存储器内建自测试（MBIST）以及所需的边界扫描（BoundaryScan）逻辑；第二遍联合插入嵌入式确定性测试（EDT）与片上时钟控制器（OCC）逻辑；在每遍插入结束后，都需要分别执行一次 Design Compiler 综合以映射新增的测试逻辑；最后，由 Tessent 完成扫描链插入以及固定型、转换型两类故障的 ATPG 测试向量生成。为了便于维护与排查，各阶段脚本直接编写清晰的 Tessent 命令，所有工程变量统一保存在 `top_setup.tcl` 的 `TVAR` 数组中，并由 `run.sh` 为每个阶段启动独立的工具进程。

## 准备项目输入

在运行主流程前，请按以下顺序完成项目环境准备：

1. 在项目目录中准备好已完成工艺映射的功能门级网表以及功能时序约束文件（SDC），并将它们的路径填入 `TVAR(config,design_netlist)` 和 `TVAR(config,func_sdc)`。
2. 将实际使用的标准单元库、输入输出（IO）单元库、存储器测试核描述文件（Memory TCD）以及 Verilog 仿真模型路径填入 [common_library.tcl](config/common_library.tcl)。随后，根据你自己的项目名称、实际模块实例名、时钟定义和存储器宏接口，更新 [top_setup.tcl](top_setup.tcl)。
3. 结合本机的 Design Compiler 环境准备 `config/dc_setup.tcl`。你可以从模板文件 [dc_setup.example.tcl](config/dc_setup.example.tcl) 起步，替换其中的 `.db` 工艺库路径、启动设置以及综合约束。如果存在芯片级或特定项目的差异配置，可以通过环境变量 `TVAR_OVERLAY` 指定覆盖文件，它会在配置加载的最后阶段覆盖主设置。
4. 确认本机已正确安装 Tessent Shell、Design Compiler 并具备相应的工具许可。本套脚本面向 Linux 环境，依赖 Tcl 8.6、Bash 以及 `sha256sum` 工具；如果本机的 Tessent 启动命令名称不同，可以通过环境变量 `TESSENT_BIN` 进行指定。

## 主流程与各阶段交付

下表列出了从工程根目录出发的完整执行顺序、对应的阶段脚本以及向下游传递的核心产物：

`run.sh` 同时支持**数字编号（1–17）**和**阶段名**两种启动方式（例如 `./run.sh 1` 等同于 `./run.sh mbist_plan`）；直接运行 `./run.sh` 可进入交互式编号选择菜单，运行 `./run.sh list` 可随时打印完整编号表。

| 数字快捷命令 | 等价阶段名命令 | 对应的阶段 Tcl 脚本 | 提供给下一阶段的结果 |
|---|---|---|---|
| `./run.sh 1`、`./run.sh 3` | `./run.sh mbist_plan`、`./run.sh mbist` | [1_bsd_mbist_insert.tcl](block_script/1_bsd_mbist_insert.tcl) | 设计 ID `rtl_mbist`、ICL 描述、MBIST 与所选 BoundaryScan 测试向量、第一遍 DC 综合脚本 |
| `./run.sh 4`（外部综合用 `5`） | `./run.sh dc_mbist`（外部用 `accept_dc_mbist`） | [3_dc_handoff.tcl](block_script/3_dc_handoff.tcl) | 第一遍综合后的完整网表 `TVAR(edt,input_netlist)` 以及综合交接记录 |
| `./run.sh 6`、`./run.sh 7` | `./run.sh edt_plan`、`./run.sh edt` | [2_edt_occ_insert.tcl](block_script/2_edt_occ_insert.tcl) | 设计 ID `rtl_edt`、更新后的 ICL 描述、第二遍 DC 综合脚本 |
| `./run.sh 8`（外部综合用 `9`） | `./run.sh dc_edt`（外部用 `accept_dc_edt`） | [3_dc_handoff.tcl](block_script/3_dc_handoff.tcl) | 第二遍综合后的完整网表 `TVAR(edt,mapped_netlist)` 以及综合交接记录 |
| `./run.sh 10`、`./run.sh 11` | `./run.sh scan_plan`、`./run.sh scan` | [4_scan_atpg.tcl](block_script/4_scan_atpg.tcl) | 设计 ID `gate_scan`、带扫描链的门级网表、扫描链报告和扫描模式 |
| `./run.sh 12`、`./run.sh 13` | `./run.sh atpg_dc`、`./run.sh atpg_ac` | [4_scan_atpg.tcl](block_script/4_scan_atpg.tcl) | 固定型与转换型两组独立的覆盖率报告、串行与并行 Verilog 测试平台以及 STIL 文件 |
| `./run.sh 14` | `./run.sh reta` | [5_retarget_atpg.tcl](block_script/5_retarget_atpg.tcl) | 芯片顶层重定向后的测试向量（Verilog 与 STIL） |
| `./run.sh 15`、`16`、`17` | `./run.sh post_import`、`atpg_post_dc`、`atpg_post_ac` | [6_post_layout_import.tcl](block_script/6_post_layout_import.tcl) / `4_scan_atpg.tcl` | 布线后设计标识 `gate_post` 及布线后固定型/转换型复验向量 |

在执行上述流程时，需要注意以下四点工程约定：

- 如果你尚不清楚当前设计中实际的 MBIST 测试向量配置路径，可以在正式运行第一遍插入前先执行 `./run.sh mbist_pattern_plan`。该步骤会在独立的预览 TSDB 中生成初始配置，不会影响正式目录。
- 如果逻辑综合是由项目统一的构建系统（而非本流程脚本）执行的，请等待综合网表及相关 TSDB 文件准备齐全后，再运行 `./run.sh accept_dc_mbist` 或 `./run.sh accept_dc_edt` 将网表正式登记到流程中。
- 在启动转换故障 ATPG（`atpg_ac`）之前，必须先完成 OCC 发射与捕获时钟的波形检查，确认无误后再将 `TVAR(atpg,fast_capture_reviewed)` 设为 `yes`。
- 关于芯片级的子核向量重定向、后端布线后复验以及最终制造测试移交的操作方法，请查阅第 18 章。

除了使用 `run.sh` 之外，你也可以直接进入 `block_script` 目录手动执行对应的阶段 Tcl 脚本。例如，下面两条命令分别用于预览 EDT 与 OCC 的联合配置，以及在已完成扫描插入的设计上生成固定型故障测试向量。其中，环境变量 `DFT_STAGE` 仅对当前命令会话生效，`-dofile` 用于指定要执行的脚本文件，`-log` 则用于指定独立的日志输出文件。

```bash
DFT_STAGE=edt_plan tessent -shell -dofile 2_edt_occ_insert.tcl -log edt_plan.log
DFT_STAGE=atpg_dc tessent -shell -dofile 4_scan_atpg.tcl -log atpg_dc.log
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 通过 `DFT_STAGE=edt_plan` 选择配置预览模式，`-dofile` 读取第二遍插入脚本，`-log` 指定本次预览的日志文件。 |
| 2 | 通过 `DFT_STAGE=atpg_dc` 从已完成的扫描模式出发建立固定型故障测试，并输出相应的测试向量与覆盖率统计。 |

## 分章阅读指南

| 对应章节 | 核心内容 |
|---|---|
| [第 12 章 项目配置与运行阶段](../../docs/12_TVAR项目配置与运行阶段.md) | 工程环境搭建、顶层与物理块配置方式及各阶段运行顺序 |
| [第 13 章 MBIST 输入与硬件](../../docs/13_MBIST输入分组与硬件配置.md) · [第 14 章 图形与时序](../../docs/14_MBIST图形保持修复与时序.md) | 存储器宏识别、默认值设置、测试算法、测试向量、修复机制与多周期时序 |
| [第 15 章 两遍 DC 综合与交接](../../docs/15_两遍DC综合与网表交接.md) · [第 16 章 EDT 与 OCC](../../docs/16_边界扫描_EDT与OCC联合插入.md) | 3 号综合交接脚本、两遍综合核对、EDT 与 OCC 联合插入及通道配置 |
| [第 17 章 Scan 与 ATPG](../../docs/17_Scan与ATPG工程实操.md) · [第 18 章 重定向与布线后复验](../../docs/18_层次化重定向与布线后复验.md) | 扫描链实现、测试向量生成、子核与芯片级交付及布线后复验 |

本工程的目录输出有明确的职责划分：设计数据库写入 `tsdb_outdir`，各阶段的规格文件与测试向量写入 `output`，关键检查报告集中存放在 `Must_check`，运行日志则统一保存在 `logfiles`。当你修改上游设计并准备重新运行时，请务必为新版本分配独立的 TSDB、综合、报告及输出目录，以防止新旧版本的数据相互混用。

此外，在本地环境中可以运行 `python3 tests/test_flow.py`，用来检验各阶段的调用顺序、综合网表交接检查、缺失输入拦截以及异常退出处理；当前的测试记录保存在 [local_test_results.json](validation/local_test_results.json) 中。需要说明的是，该本地测试基于模拟接口运行，实际的测试向量、故障覆盖率、功能等价性、测试模式时序与功耗都必须在真实项目和商业工具环境中逐项验证。
