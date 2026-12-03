# 实验与脚本

[返回全书目录](../README.md) · [实验步骤与练习](../docs/10_完整实验与练习.md)

## 无需工艺文件的实验

在本目录执行：

```bash
python3 tools/scan_model.py
python3 tools/check_tcl_driver.py
```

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

随后打开 `scan/chains_post.rpt`、`scan/scan_cells.rpt`、`stuck_at/drc.rpt` 和 `stuck_at/statistics.rpt`。用实际扫描网表和工艺仿真模型运行工具生成的 Verilog 测试平台。图形文件的附加数据、宏定义或编译选项，以生成文件说明及仿真器文档为准。

平坦驱动使用同一 TSDB 传递扫描模式。集成扩展使用 [第一次 RTL 插入](tcl/30_rtl_pass1.example.tcl)、[第二次 RTL 插入](tcl/31_rtl_pass2.example.tcl) 和 [EDT 扫描](tcl/32_edt_scan.example.tcl)。[MBIST 设置片段](tcl/setup_mbist_block.example.tcl) 和 [EDT/OCC 配置片段](tcl/edits_edt_occ.example.tcl) 说明项目变量与配置树如何连接。扩展片段依赖芯片引脚、核路径、库及其配置空间，需要工程化补充。

## 结果范围

`results/` 中的 CSV 和 JSON 来自 Python 实际运行。脚本测试在 Tcl 解释器中执行，模拟了所需商业工具接口以检查调用顺序和参数传递。该环境未使用获许可的 Tessent，也未生成工艺网表、STIL 或商用工具故障覆盖率。本实验的 8/8 指四个明确定义节点的固定型故障模型。
