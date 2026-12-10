# 实验与脚本

[返回全书目录](../README.md) · [实验步骤与练习](../docs/10_完整实验与练习.md)

本目录提供一套简单的平坦扫描示例，专门用于帮助初学者理解扫描链移位、捕获以及 ATPG 测试向量生成的基本原理。如果你需要查看基于 `TVAR` 配置数组的完整门级工程实操流程，请参阅[分阶段工程目录](production/README.md)。

## 无需工艺文件的本地实验

在没有商业 EDA 工具许可和工艺库的情况下，你可以先在本目录下直接运行以下两条 Python 脚本：

```bash
python3 tools/scan_model.py
python3 tools/check_tcl_driver.py
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 枚举教学扫描电路的所有可能状态与单点固定型故障，并输出逐拍移位轨迹及故障检测结果。 |
| 2 | 使用标准 Tcl 解释器配合模拟命令，测试各流程脚本的参数检查与阶段控制逻辑，并保留可重现的测试输出。 |

具体来说，第一条命令会枚举全部 64 种候选输入组合和 8 个固定型故障，通过完整的组合搜索验证两套测试向量即可覆盖全部故障的结论，同时还会检验 256 种“旧状态与新装载目标”组合的移位正确性，并将结果写入 `results/` 目录。第二条命令则利用 Tcl 8.6 和模拟命令（Mock 命令），检查扫描与 ATPG 两个驱动脚本的阶段顺序、参数校验、文件读写以及异常处理逻辑。

| 文件 | 用途说明 |
|---|---|
| [四位功能电路](rtl/dft_demo_top.v) | 基础教学 RTL 设计，需要先综合为目标工艺库映射的门级网表，再提供给 Tessent 使用 |
| [手写扫描参考电路](rtl/scan_reference.v) | 包含两条扫描链的手写参考实现，用于对照理解扫描链结构 |
| [故障字典](results/fault_dictionary.csv) | 记录全部候选输入在无故障与各单点故障情况下的响应输出 |
| [逐周期轨迹](results/cycle_trace.csv) | 展示两条测试向量以及最后一次响应卸载的逐时钟周期状态变化 |
| [模型结果](results/scan_model.json) | 汇总求得的测试向量集合、检出故障数量以及移位装载检查次数 |

## 使用 Tessent 的平坦扫描实验

在具备工艺库与 Tessent 环境后，请按照以下步骤运行完整的平坦扫描与 ATPG 实验：

1. 将 `config/project.example.tcl` 复制一份，并重命名为 `config/project.local.tcl`。
2. 使用目标工艺库对 `rtl/dft_demo_top.v` 进行功能逻辑综合，写出门级映射网表，同时确保顶层端口 `scan_en` 未被优化移除。你可以直接参考[Design Compiler 综合示例](tcl/05_synth_dc.example.tcl)。
3. 将生成的映射网表路径与同版本的 Tessent 单元测试库路径写入 `config/project.local.tcl`，并提前准备好门级仿真器以及对应的工艺库 Verilog 仿真模型。
4. 进入本目录并按顺序执行下列命令。需要注意的是，一个 `run_root` 目录只对应一次扫描插入结果，插入完成后应继续使用同一根目录运行 ATPG；如果后续需要修改输入文件或重新执行扫描插入，请更换一个新的根目录，以免新旧数据混用。

```bash
export DFT_PROJECT="$PWD/config/project.local.tcl"
tclsh tcl/00_environment.tcl
tessent -shell -dofile tcl/10_flat_scan.tcl -log scan_session.log
tessent -shell -dofile tcl/20_flat_atpg.tcl -log atpg_session.log
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 进入实验目录后，将项目配置文件的绝对路径导出为环境变量，确保后续的 Tcl 检查与 Tessent 会话都读取同一份配置。 |
| 2 | 使用普通 Tcl 解释器预检配置文件中声明的文件是否存在、必填字段是否完整。 |
| 3 | 启动一个新的 Tessent 会话执行扫描链插入。其中 `-log` 参数将日志保存到 `scan_session.log`，插入结果则写入项目指定的 TSDB 目录。 |
| 4 | 启动另一个独立的 Tessent 会话，装载上一阶段保存的正式扫描结果，生成固定型故障 ATPG 测试向量，并保留独立的日志文件。 |

上述命令执行完成后，请依次检查 `scan/chains_post.rpt`、`scan/scan_cells.rpt`、`stuck_at/drc.rpt` 和 `stuck_at/statistics.rpt` 四份报告。随后，请使用实际生成的扫描网表和工艺仿真模型，运行工具导出的 Verilog 测试平台（Testbench）进行门级仿真；至于测试向量所需的附加数据文件、宏定义或仿真器编译选项，请以生成文件中的注释说明及所用仿真器的文档为准。

本目录中的平坦扫描驱动脚本通过同一个 TSDB 数据库传递扫描模式。如果你需要进一步了解包含多遍测试 IP 插入的扩展流程，可以参考[第一次 RTL 插入示例](tcl/30_rtl_pass1.example.tcl)、[第二次 RTL 插入示例](tcl/31_rtl_pass2.example.tcl)和[EDT 扫描示例](tcl/32_edt_scan.example.tcl)；此外，[MBIST 设置片段](tcl/setup_mbist_block.example.tcl)和[EDT/OCC 配置片段](tcl/edits_edt_occ.example.tcl)展示了如何将项目变量接入 Tessent 的配置树。由于这些扩展片段依赖于具体芯片的引脚定义、子核层次路径、工艺库及其配置空间，因此在实际项目中需要结合自身设计进行补充。

## 本地验证结果的适用范围

`results/` 目录下的 CSV 和 JSON 文件均由上述 Python 脚本实际运行生成。脚本流程测试在标准 Tcl 解释器中完成，通过模拟商业工具命令接口来验证调用顺序与参数传递逻辑。需要明确的是，该本地验证环境并未调用获许可的商业 Tessent 工具，也未生成实际工艺网表、STIL 文件或商业工具的故障覆盖率报告；因此，本实验记录的 `8/8` 覆盖率仅代表教学电路中四个明确定义节点的单点固定型故障模型结果。
