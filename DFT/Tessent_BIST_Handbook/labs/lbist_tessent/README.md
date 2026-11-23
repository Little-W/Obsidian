# Tessent LBIST 工具实验

本目录提供配置式 Hybrid TK/LBIST 的 Tcl 阶段驱动、工程设置入口、实际配置对象示例和可执行检查。对应正文为 [04 工程准备](../../docs/lbist/04_Tessent工程准备与规则检查.md) 至 [08 完整实验](../../docs/lbist/08_综合实现与完整实验.md)。

## 文件与用途

| 文件 | 用途 |
|---|---|
| `scripts/run_lbist.tcl` | IP、扫描、故障仿真、IJTAG 图形生成与检查阶段 |
| `scripts/site_setup.tcl` | 项目路径、设计标识、参数和设置文件入口 |
| `examples/ip_setup.tcl` | 单时钟捕获方案的 DFT 信号与时钟设置示例 |
| `examples/scan_setup.tcl` | 门级插入前的项目设置示例 |
| `examples/fault_setup.tcl` | 故障仿真前的项目约束入口 |
| `examples/patterns_setup.tcl` | IJTAG 图形阶段的时钟与输入设置示例 |
| `config/hybrid_single_clock.dftspec` | OCC、EDT、LogicBist 配置片段 |
| `config/lbist_256.patterns_fragment` | 已完成故障仿真的 256 图形运行片段 |
| `tools/selftest.py` | 在真实 `tclsh` 中检查驱动、参数和调用顺序 |
| `tools/mock_tessent.tcl` | 检查专用的严格命令替代实现 |
| `tools/engineering_examples.py` | 复算正文明确给出的工程算例 |
| `tools/catalog_generated.py` | 列出生成 Tcl/PDL/SDC 中的过程声明与文件摘要 |
| `command_sources.json` | 实际工具命令与参考手册章节的对应 |
| `results/` | 本地检查和数值复算结果 |

## 先运行本地检查

从本目录执行：

```bash
python tools/selftest.py
python tools/engineering_examples.py
BIST_STAGE=environment tclsh scripts/run_lbist.tcl
```

检查会实际运行 Tcl，验证九个阶段、四个检查阶段的执行范围、BIST 图形源、TCD 导入顺序、参数和文件错误处理及 OST 分支。检查专用命令返回的是明确标记的测试数据。结果不包含商业 Tessent 插入、真实电路故障覆盖率或 HDL 仿真通过的结论。

## 在 Tessent 中使用

复制 `scripts/site_setup.tcl` 到工程目录。填写真实顶层、已有 TSDB、库文件、综合网表和各阶段设置文件。所有相对路径都以项目配置文件所在目录解析。默认配置保留空的必需项目，运行任务时将明确报告缺少哪一项。

```bash
BIST_SITE=/project/dft/site_setup.tcl BIST_STAGE=environment \
    tessent -shell -dofile scripts/run_lbist.tcl
BIST_SITE=/project/dft/site_setup.tcl BIST_STAGE=ip_inspect \
    tessent -shell -dofile scripts/run_lbist.tcl
BIST_SITE=/project/dft/site_setup.tcl BIST_STAGE=ip \
    tessent -shell -dofile scripts/run_lbist.tcl
```

完成外部综合并填写 `gate_files` 后，依次使用 `scan_inspect`、`scan`、`fault_inspect`、`fault`、`patterns_inspect` 和 `patterns`。每一阶段都读取明确的输入设计标识，完成后保存调用记录并退出当前会话。

`run_simulation=1` 时，图形阶段调用真实仿真命令；设置前应提供 `simulation_verilog` 和需要的仿真器选项。`run_simulation=0` 时，阶段停在图形生成完成。

## 工程设置的范围

`ip_setup_hook`、`scan_setup_hook`、`fault_setup_hook` 和 `patterns_setup_hook` 均为必需的项目设置入口。应在文件中保存经过当前安装版本帮助核对的时钟、复位、访问、非扫描对象和黑盒条件。目录内的示例针对正文定义的端口，不会自动适配任意芯片。

`additional_tcd_files` 在 `import_scan_mode` 前读取，供更新的扫描反相或其他 TCD 信息使用。`ncp_setup_dofile` 和 `ncp_testproc` 可指向当前设计生成的文件；不需要显式覆盖 NCP 的工程可以保持为空。NCP 比例必须是名称与整数百分比成对组成的列表，总和为 100。

`edt_module_pattern`、`lbist_module_pattern` 与相应预期数量共同约束真实实例查询。工具返回空集合或数量不符时，驱动停止并输出名称，便于修订工程选择。

`test_point_dofile_form` 选择原厂资料中给出的测试点清单导出形式。`output_file` 使用 2025.1 Hybrid 手册示例中的 `-output_file`，`positional` 使用 2021.3 Reference Manual 的位置参数形式。使用安装版的 `help write_test_point_dofile` 核对并填写该设置。

## 版本与来源

命令和配置对象核对了 Siemens 原厂《Hybrid TK/LBIST Flow User’s Manual》2025.1、Revision 36，以及 Tessent Shell User/Reference Manual 2021.3。公开保存的原厂手册副本用于核查接口；安装版的 `help`、`report_config_syntax` 和实际生成文件用于本机适配。完整来源和页码见正文脚注及 `command_sources.json`。

## 输入与结果保存

主驱动在 `output` 目录保存阶段调用记录。完整工具报告还应保留 Tessent 会话日志。工程结果需同时保存配置文件、输入设计、库版本、实际实例选择、生成结构、NCP、故障集合、PatDB、图形、预期签名及仿真状态。默认目录内不会提供真实芯片设计或工艺库。
