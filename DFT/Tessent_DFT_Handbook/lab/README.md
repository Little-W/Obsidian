# 实验与脚本

[返回全书目录](../README.md) · [实验步骤与练习](../docs/10_完整实验与练习.md)

基于 TVAR 的工程实操见 [分阶段项目](production/README.md)。本目录下的平坦示例用于学习扫描与 ATPG 原理。

## 无需工艺文件的实验

在本目录执行：

```bash
python3 tools/scan_model.py
python3 tools/check_tcl_driver.py
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 枚举教学扫描电路的状态和故障，输出逐拍轨迹及固定型检测结果。 |
| 2 | 用普通 Tcl 测试各脚本的参数和阶段控制，保留可重现的测试输出。 |

第一条命令枚举 64 个候选输入和 8 个故障，通过完整的组合搜索验证两图形解，并检验 256 种旧状态与装载目标组合。结果写入 `results/`。第二条命令使用 Tcl 8.6 和替身命令检查两个驱动的阶段顺序、参数、文件与异常行为。

| 文件 | 用途 |
|---|---|
| [四位功能电路](rtl/dft_demo_top.v) | 需要综合为工艺单元网表后提供给 Tessent |
| [手写扫描参考电路](rtl/scan_reference.v) | 两条链的独立实现 |
| [故障字典](results/fault_dictionary.csv) | 所有候选输入的正、错响应 |
| [逐周期轨迹](results/cycle_trace.csv) | 两个图形和最后一次卸载 |
| [模型结果](results/scan_model.json) | 图形集合、故障数和装载检查数量 |

## 使用 Tessent 的平坦实验

1. 将 `config/project.example.tcl` 复制为 `config/project.local.tcl`。
2. 用目标工艺库对 `rtl/dft_demo_top.v` 进行功能综合，写出映射网表，保留 `scan_en`。可以使用 [Design Compiler 示例](tcl/05_synth_dc.example.tcl)。
3. 将映射网表与同版 Tessent 单元测试库写入项目配置。准备仿真器和工艺 Verilog 模型。
4. 进入本目录并执行下列命令。一个 `run_root` 对应一次插入，插入后继续使用同一根目录运行 ATPG。需要更改输入或重做扫描时，选择新的根目录。

```bash
export DFT_PROJECT="$PWD/config/project.local.tcl"
tclsh tcl/00_environment.tcl
tessent -shell -dofile tcl/10_flat_scan.tcl -log scan_session.log
tessent -shell -dofile tcl/20_flat_atpg.tcl -log atpg_session.log
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | 在进入实验目录后导出项目配置文件的绝对路径，后续 Tcl 和 Tessent 会话读取同一文件。 |
| 2 | 使用普通 Tcl 预检文件是否存在及输入字段是否完整。 |
| 3 | 新启 Tessent 执行扫描插入。`-log` 将日志写到 `scan_session.log`，插入结果保存到项目 TSDB。 |
| 4 | 从另一次 Tessent 会话装载正式扫描结果，生成 ATPG 图形并保留独立日志。 |

随后打开 `scan/chains_post.rpt`、`scan/scan_cells.rpt`、`stuck_at/drc.rpt` 和 `stuck_at/statistics.rpt`。用实际扫描网表和工艺仿真模型运行工具生成的 Verilog 测试平台。图形文件的附加数据、宏定义或编译选项，以生成文件说明及仿真器文档为准。

平坦驱动使用同一 TSDB 传递扫描模式。集成扩展使用 [第一次 RTL 插入](tcl/30_rtl_pass1.example.tcl)、[第二次 RTL 插入](tcl/31_rtl_pass2.example.tcl) 和 [EDT 扫描](tcl/32_edt_scan.example.tcl)。[MBIST 设置片段](tcl/setup_mbist_block.example.tcl) 和 [EDT/OCC 配置片段](tcl/edits_edt_occ.example.tcl) 说明项目变量与配置树如何连接。扩展片段依赖芯片引脚、核路径、库及其配置空间，需要工程化补充。

## 结果范围

`results/` 中的 CSV 和 JSON 来自 Python 实际运行。脚本测试在 Tcl 解释器中执行，模拟了所需商业工具接口以检查调用顺序和参数传递。该环境未使用获许可的 Tessent，也未生成工艺网表、STIL 或商用工具故障覆盖率。本实验的 8/8 指四个明确定义节点的固定型故障模型。
