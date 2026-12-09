# Tessent DFT 门级工程流程

以 `dft_demo_core` 为物理块示例，从 Design Compiler 已映射的功能网表开始。第一遍插入 MBIST 与所需的 BoundaryScan，第二遍联合插入 EDT 与 OCC，每遍结束后分别执行 DC 综合。随后由 Tessent 完成扫描链和两类 ATPG。各阶段 Tcl 直接编写 Tessent 命令，`top_setup.tcl` 集中保存 `TVAR` 配置，`run.sh` 为每个阶段启动独立进程。

## 准备项目

1. 在项目目录准备功能映射网表及 SDC，填写 `TVAR(config,design_netlist)` 和 `TVAR(config,func_sdc)`。
2. 将实际标准单元、IO、Memory TCD 和 Verilog 模型填入 [common_library.tcl](config/common_library.tcl)。按项目名称、实际实例、时钟及宏接口更新 [top_setup.tcl](top_setup.tcl)。
3. 根据自己的 DC 环境填写 `config/dc_setup.tcl`。可从 [dc_setup.example.tcl](config/dc_setup.example.tcl) 开始，替换 `.db` 路径、启动设置和综合约束。项目自用配置可由 `TVAR_OVERLAY` 指定，作为最后一层覆盖。
4. 确认 Tessent Shell、DC 及对应许可。脚本在 Linux 上运行，使用 Tcl 8.6、Bash 和 `sha256sum`。安装命令不同可设置 `TESSENT_BIN`。

## 主流程

| 从工程根目录执行 | 阶段 Tcl | 提供给下一阶段的结果 |
|---|---|---|
| `./run.sh mbist_plan`、`./run.sh mbist` | [1_bsd_mbist_insert.tcl](block_script/1_bsd_mbist_insert.tcl) | `rtl_mbist`、ICL、MBIST 与所选 BoundaryScan 图形、第一遍 DC 脚本 |
| `./run.sh dc_mbist` | [3_dc_handoff.tcl](block_script/3_dc_handoff.tcl) | `TVAR(edt,input_netlist)` 和第一遍综合记录 |
| `./run.sh edt_plan`、`./run.sh edt` | [2_edt_occ_insert.tcl](block_script/2_edt_occ_insert.tcl) | `rtl_edt`、ICL、第二遍 DC 脚本 |
| `./run.sh dc_edt` | [3_dc_handoff.tcl](block_script/3_dc_handoff.tcl) | `TVAR(edt,mapped_netlist)` 和第二遍综合记录 |
| `./run.sh scan_plan`、`./run.sh scan` | [4_scan_atpg.tcl](block_script/4_scan_atpg.tcl) | `gate_scan`、扫描网表、链报告和模式 |
| `./run.sh atpg_dc`、`./run.sh atpg_ac` | [4_scan_atpg.tcl](block_script/4_scan_atpg.tcl) | 两组独立的覆盖报告、串行与并行 Verilog、STIL |

- 不知道实际 MBIST 图形配置路径时，在正式第一遍之前执行 `./run.sh mbist_pattern_plan`。该步骤使用单独的预览 TSDB。
- 综合由项目构建系统执行时，待实际综合网表及相关 TSDB 文件齐备，再以 `./run.sh accept_dc_mbist` 或 `./run.sh accept_dc_edt` 登记网表。
- 转换故障 ATPG 须完成 OCC 发射和捕获时钟检查后，才将 `TVAR(atpg,fast_capture_reviewed)` 设为 `yes`。
- 芯片级核图形重定向、布线后复验和制造测试移交见第 18 章。

也可以在 `block_script` 目录直接执行阶段 Tcl。例如下列两行分别预览 EDT 与 OCC，以及在已完成的扫描设计上生成固定型图形。`DFT_STAGE` 只对当前会话生效，`-dofile` 选择阶段文件，`-log` 指定独立日志。

```bash
DFT_STAGE=edt_plan tessent -shell -dofile 2_edt_occ_insert.tcl -log edt_plan.log
DFT_STAGE=atpg_dc tessent -shell -dofile 4_scan_atpg.tcl -log atpg_dc.log
```

**逐条解析**（行号从本代码块第一行开始）

| 行 | 作用与检查方法 |
|---|---|
| 1 | `DFT_STAGE=edt_plan` 选择配置检查。`-dofile` 读取第二遍实际实现，`-log` 指定本次日志。 |
| 2 | `DFT_STAGE=atpg_dc` 从已完成的扫描模式建立固定型测试，输出图形和覆盖统计。 |

## 分章阅读

| 章节 | 内容 |
|---|---|
| [12 项目配置与运行阶段](../../docs/12_TVAR项目配置与运行阶段.md) | 环境设置、顶层和块级配置 |
| [13 MBIST 输入与硬件](../../docs/13_MBIST输入分组与硬件配置.md) · [14 图形与时序](../../docs/14_MBIST图形保持修复与时序.md) | 宏识别、默认值、算法、图形与修复 |
| [15 两遍 DC 综合与交接](../../docs/15_两遍DC综合与网表交接.md) · [16 EDT 与 OCC](../../docs/16_边界扫描_EDT与OCC联合插入.md) | 3 号脚本、联合插入及通道配置 |
| [17 Scan 与 ATPG](../../docs/17_Scan与ATPG工程实操.md) · [18 重定向与布线后复验](../../docs/18_层次化重定向与布线后复验.md) | 扫描实现、图形、核与芯片交付 |

设计数据写入 `tsdb_outdir`，阶段规格和图形写入 `output`，检查报告写入 `Must_check`，日志写入 `logfiles`。重新运行或修改上游设计时，为工程设置新的 TSDB、综合、报告及输出目录，避免将新版本与旧结果混用。

运行 `python3 tests/test_flow.py` 可以检查阶段调用顺序、综合网表交接、缺少输入和失败处理。当前结果见 [local_test_results.json](validation/local_test_results.json)。本地测试使用模拟接口。图形、故障覆盖、功能等价性、测试时序与功耗均需在实际项目上验证。
