# LBIST block1 操作手册

**案例：** `work_flow_bottom_up / lbist_block1`  
**设计名称：** `i2c_master_top_0`  
**版本：** v4

## 目录

- [1 使用方式](#usage)
- [2 Makefile](#makefile)
- [3 初始化目录](#setup)
- [4 MBIST 插入与综合](#mbist)
- [5 LBIST 插入与综合](#lbist)
- [6 扫描链插入](#scan-insert)
- [7 CDT ATPG](#atpg-cdt)
- [8 EXT ATPG](#atpg-ext)
- [9 LBIST 向量生成](#gen-lbist)
- [10 CCM 向量生成](#atpg-ccm)
- [11 ATPG 仿真](#sim-atpg)
- [12 LBIST 向量仿真](#sim-lbist)

<a id="usage"></a>

## 1 使用方式

本案例支持两种脚本执行方式：

1. 使用 `make <目标名称>` 运行脚本。对于 MBIST 和 LBIST 插入目标，Makefile 会继续执行相关组件的综合脚本。
2. 使用 `./txscan <脚本路径>` 运行脚本。完成插入后，进入 `txscan_outdir/synthesis` 目录执行相应的综合脚本。

本文使用 `./txscan` 表示 txscan 工具的调用路径。Makefile 中的 `TXSCAN`、标准单元库路径和仿真工具路径应按本机环境填写。

<a id="makefile"></a>

## 2 Makefile

### 2.1 变量、目录创建与清理

```makefile
# Variables
DESIGN_NAME = i2c_master_top_0
TXSCAN = /proot/workareas/pub/tempDir/latest/bin/txscan
LOG_DIR = logs
LOG_BACKUP_DIR = logs_backup
TXSCAN_OUTDIR = txscan_outdir
ATPG_BYPASS_DIR = AtpgBypass
ATPG_COMPRESS_DIR = AtpgCompress
VERILOG_PATTERN = verilogPatterns
# Default target
all: run_all

# Create necessary directories
setup_dirs:
	@mkdir -p $(LOG_DIR)
	@mkdir -p $(ATPG_BYPASS_DIR) $(ATPG_BYPASS_DIR)/patterns
	@mkdir -p $(ATPG_COMPRESS_DIR) $(ATPG_COMPRESS_DIR)/patterns
	@mkdir -p $(LOG_BACKUP_DIR)

# Clean target
clean:
	@echo "Cleaning up..."
	@rm -rf $(TXSCAN_OUTDIR)
	@rm -rf $(ATPG_BYPASS_DIR)
	@rm -rf $(ATPG_COMPRESS_DIR)
	@mv $(LOG_DIR)/* $(LOG_BACKUP_DIR)
```

各变量的用途如下。

| 变量 | 用途 |
| --- | --- |
| `DESIGN_NAME` | 顶层设计名称 |
| `TXSCAN` | txscan 工具的绝对路径 |
| `LOG_DIR` | 本次运行日志目录 |
| `LOG_BACKUP_DIR` | 日志备份目录 |
| `TXSCAN_OUTDIR` | txscan 输出目录 |
| `ATPG_BYPASS_DIR` | bypass 和 EXT 模式的向量及相关输出目录 |
| `ATPG_COMPRESS_DIR` | CDT 压缩测试模式的向量及相关输出目录 |
| `VERILOG_PATTERN` | Verilog 测试平台文件目录 |

`setup_dirs` 创建运行所需目录。`clean` 删除插入结果和 ATPG 输出，并将本次日志移动到 `LOG_BACKUP_DIR`。`clean_all` 还会删除测试平台目录及当前目录下的 `.log`、`.stil`、`.prim` 和 `.v` 文件。

### 2.2 MBIST 和 LBIST 执行目标

```makefile
clean_all:
	@echo "Cleaning all up..."
	@rm -rf $(TXSCAN_OUTDIR)
	@rm -rf $(ATPG_BYPASS_DIR)
	@rm -rf $(ATPG_COMPRESS_DIR)
	@rm -rf $(VERILOG_PATTERN)
	@rm -rf *.log
	@rm -rf *.stil
	@rm -rf *.prim
	@rm -rf *.v
	@mv $(LOG_DIR)/* $(LOG_BACKUP_DIR)

# Step 1: run_mbist
run_mbist:
	@echo "Running MBIST..."
	$(TXSCAN) scripts/*_run_mbist.tcl
	@cd $(TXSCAN_OUTDIR)/synthesis && bash ${DESIGN_NAME}_mbist_synthesis.script && cd -

# Step 2: run_bscan
#run_bscan:
#	@echo "Running bscan..."
#	$(TXSCAN) scripts/2_run_bscan.tcl
#	@cd $(TXSCAN_OUTDIR)/synthesis && bash ${DESIGN_NAME}_bscan_synthesis.script && cd -

# Step 3: run_lbist
run_lbist:
	@echo "Running lbist..."
	$(TXSCAN) scripts/*_run_lbist.tcl
	@cd $(TXSCAN_OUTDIR)/synthesis && bash ${DESIGN_NAME}_lbist_synthesis.script && cd -
```

`run_mbist` 和 `run_lbist` 在 txscan 脚本运行完成后，进入综合目录执行 `${DESIGN_NAME}_mbist_synthesis.script` 或 `${DESIGN_NAME}_lbist_synthesis.script`。

### 2.3 扫描链插入与 ATPG 目标

```makefile
# Step 4: run_scan_insert
run_scan_insert:
	@echo "Running scan insert..."
	$(TXSCAN) scripts/*_run_scan_insert.tcl

## Step 5: run_atpg_eco
#run_atpg_eco:
#	@echo "Running atpg_eco..."
#	$(TXSCAN) scripts/5.1_eco_or.tcl
#	@mv ./$(TXSCAN_OUTDIR)/create_port/$(DESIGN_NAME)_eco_or.v ./$(TXSCAN_OUTDIR)/dftInsert/$(DESIGN_NAME)_rtl5/$(DESIGN_NAME).scan.v

# Step 6: run_atpg_bypass
run_atpg_bypass:
	@echo "Running atpg bypass..."
	$(TXSCAN) scripts/*_run_atpg_bypass.tcl stuckat && $(TXSCAN) scripts/*_run_atpg_bypass.tcl transition

# Step 7: run_atpg_compress
run_atpg_compress:
	@echo "Running atpg compress..."
	$(TXSCAN) scripts/*_run_atpg_cdt.tcl stuckat && $(TXSCAN) scripts/*_run_atpg_cdt.tcl transition

# Step 8: run_atpg_ext
run_atpg_ext:
	@echo "Running atpg_ext..."
	$(TXSCAN) scripts/*_run_atpg_ext.tcl stuckat && $(TXSCAN) scripts/*_run_atpg_ext.tcl transition
```

### 2.4 LBIST、CCM 和默认执行顺序

```makefile
# Step 9: run_gen_lbist
run_gen_lbist:
	@echo "Running atpg lbist..."
	$(TXSCAN) scripts/8_run_gen_lbist.tcl

# Step 10: run_atpg_ccm
run_atpg_ccm:
	@echo "Running atpg_ccm..."
	$(TXSCAN) scripts/10_run_atpg_ccm.tcl

# Top-level target that runs all steps
run_all: setup_dirs run_mbist run_lbist run_scan_insert run_atpg_compress run_atpg_ext run_gen_lbist run_atpg_ccm
	@echo "All steps completed successfully!"

# Phony targets
.PHONY: all setup_dirs clean run_mbist run_lbist run_scan_insert run_atpg_eco run_atpg_bypass run_atpg_compress run_atpg_ext run_gen_lbist run_atpg_ccm run_all
```

常用命令如下。

| 命令 | 操作 |
| --- | --- |
| `make all` | 按 `run_all` 中列出的顺序执行各步骤 |
| `make setup_dirs` | 创建运行目录 |
| `make clean` | 清理插入结果和 ATPG 输出，备份日志 |
| `make clean_all` | 执行更完整的文件清理，备份日志 |
| `make run_mbist` | 运行 MBIST 脚本并综合生成的组件 |
| `make run_lbist` | 运行 LBIST 脚本并综合生成的组件 |
| `make run_scan_insert` | 插入扫描链 |
| `make run_atpg_bypass` | 生成 bypass 的 `stuckat` 和 `transition` 向量 |
| `make run_atpg_compress` | 生成 CDT 的 `stuckat` 和 `transition` 向量 |
| `make run_atpg_ext` | 生成 EXT 的 `stuckat` 和 `transition` 向量 |
| `make run_gen_lbist` | 生成 LBIST 测试向量 |
| `make run_atpg_ccm` | 生成 CCM 测试向量 |

`run_all` 的执行顺序为目录创建、MBIST、LBIST、扫描链插入、CDT ATPG、EXT ATPG、LBIST 向量生成和 CCM 向量生成。需要生成 bypass 向量时，可以单独执行 `make run_atpg_bypass`。

<a id="setup"></a>

## 3 初始化目录

在工程目录中执行：

```bash
make setup_dirs
```

<a id="mbist"></a>

## 4 MBIST 插入与综合

### 4.1 执行命令

在工程目录中执行以下命令。

使用 Makefile：

```bash
make run_mbist
```

直接调用 txscan：

```bash
./txscan scripts/1_run_mbist.tcl
```

### 4.2 设计、单元和输入文件配置

`scripts/1_run_mbist.tcl` 的配置内容如下。

```tcl
set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;
insertion_on
set_output_dir txscan_outdir

set_dft_cell -latch LATNQ_X2M_A12TS_C35 Q D GN;
set_dft_cell -buffer BUFH_X1M_A12TS_C35 Y A;
set_dft_cell -dff DFFQ_X4M_A12TS_C35 Q D CK;
set_dft_cell -mux MX2_X0P5B_A12TS_C35 Y A B S0;
set_dft_cell -inverter INV_X0P5B_A12TS_C35 Y A;
set_dft_cell -and AND2_X0P5B_A12TS_C35 Y A B;
set_dft_cell -nand NAND2B_X0P5M_A12TS_C35 Y AN B;
set_dft_cell -or OR2_X0P5B_A12TS_C35 Y A B;
set_dft_cell -clock_gater PREICG_X0P6B_A12TS_C35 ECK E SE CK
set_context_dft design_id rtl1

#if your block has memory, please uncomment below command, read your own tcd file
#set_design_sources ../src/memories/newrams.memlib

read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v

read_netlist ./netlists/i2c_master_top_0.gv

run_build_model
```

主要设置如下。

| 命令或配置 | 作用 |
| --- | --- |
| `set_current_design i2c_master_top_0` | 指定顶层模块 |
| `set_design_level block` | 指定当前设计为 block 层级 |
| `set_config power VDD`、`set_config ground GND` | 指定电源和地 |
| `insertion_on` | 启用 DFT 插入功能 |
| `set_output_dir txscan_outdir` | 指定输出目录 |
| `set_dft_cell` | 指定 DFT 插入使用的库单元及其端口 |
| `set_context_dft design_id rtl1` | 设置当前 DFT 阶段的标识，用于组织输出文件 |
| `read_netlist -lib` | 读取库文件 |
| `read_netlist ./netlists/i2c_master_top_0.gv` | 读取设计网表 |
| `run_build_model` | 建立展开后的设计模型 |

本案例的 block 不包含存储器，因此 `set_design_sources` 保持注释状态。包含存储器的设计需要读取相应的存储器描述文件。

输出文件按设计名称和当前阶段标识分组。

![输出文件组织示意图](images/output_directories.png)

*图 1 输出文件组织示意。*

### 4.3 DRC、逻辑插入与综合脚本生成

```tcl
check_drc


mbist_insertion
#if your design has memory, please uncomment below command
#mbist_pattern_gen
save_ijtagdb
write_synthesis_script -startup_file ../DC/scripts/dc_setup.tcl -mbist
```

`check_drc` 检查设计规则；`mbist_insertion` 插入相关逻辑，并生成待综合组件；`save_ijtagdb` 保存 IJTAG 网络信息。

`write_synthesis_script` 生成综合脚本。其中，`-startup_file` 指定生成综合脚本所用的启动配置，`-mbist` 指定 MBIST 综合流程。本案例不包含存储器，`mbist_pattern_gen` 保持注释状态。

插入过程中的输出示例如下。

```text
generate txscan_outdir/common.v
generate txscan_outdir/commonRtl.v
generate txscan_outdir/instruments/i2c_master_top_0_rtl1/i2c_master_top_0_sib_1.v
generate txscan_outdir/instruments/i2c_master_top_0_rtl1/i2c_master_top_0_sib_2.v
generate txscan_outdir/instruments/i2c_master_top_0_rtl1/i2c_master_top_0_sri_tdr_ctrl.v
[Info] generate txscan_outdir/instruments/i2c_master_top_0_rtl1/tap.v
generate txscan_outdir/sdc/mbist.sdc
[Info] generate txscan_outdir/dftInsert/i2c_master_top_0_rtl1/i2c_master_top_0.v
gen insertion json txscan_outdir/config/insertion.config.
--------------------------------------------------------------------------------
End of command: 'mbist_insertion'
--------------------------------------------------------------------------------
```

### 4.4 执行综合并检查输出

直接调用 txscan 完成插入后，进入综合目录并执行：

```bash
cd txscan_outdir/synthesis
source i2c_master_top_0_mbist_synthesis.script
```

使用 `make run_mbist` 时，Makefile 会自动执行综合脚本。

综合结束后，日志会出现 `Thank you`。确认日志中没有 `Error`，且以下文件已经生成，再继续后续步骤。

```text
% ll mbist_output
total 12K
drwxrwxr-x 2 jqjiang ae   39 May 27 09:39 .
drwxrwxr-x 5 jqjiang ae  194 May 27 09:39 ..
-rw-rw-r-- 1 jqjiang ae 8.5K May 27 09:39 merged_designs.gv
```

该文件的工程相对路径为：

```text
txscan_outdir/synthesis/mbist_output/merged_designs.gv
```

<a id="lbist"></a>

## 5 LBIST 插入与综合

### 5.1 执行命令

在工程目录中执行以下命令。

使用 Makefile：

```bash
make run_lbist
```

直接调用 txscan：

```bash
./txscan scripts/2_run_lbist.tcl
```

### 5.2 读取 MBIST 阶段的结果

`scripts/2_run_lbist.tcl` 的设计和库单元配置与 MBIST 阶段相同，当前阶段标识为 `rtl2`。

```tcl
set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;
insertion_on
set_output_dir txscan_outdir

set_dft_cell -latch LATNQ_X2M_A12TS_C35 Q D GN;
set_dft_cell -buffer BUFH_X1M_A12TS_C35 Y A;
set_dft_cell -dff DFFQ_X4M_A12TS_C35 Q D CK;
set_dft_cell -mux MX2_X0P5B_A12TS_C35 Y A B S0;
set_dft_cell -inverter INV_X0P5B_A12TS_C35 Y A;
set_dft_cell -and AND2_X0P5B_A12TS_C35 Y A B;
set_dft_cell -nand NAND2B_X0P5M_A12TS_C35 Y AN B;
set_dft_cell -or OR2_X0P5B_A12TS_C35 Y A B;
set_dft_cell -clock_gater PREICG_X0P6B_A12TS_C35 ECK E SE CK

set_context_dft design_id rtl2

read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v

read_netlist ./txscan_outdir/synthesis/mbist_output/merged_designs.gv

read_netlist ./txscan_outdir/dftInsert/i2c_master_top_0_rtl1/i2c_master_top_0.v

run_build_model
```

该脚本读取 MBIST 阶段综合后的 `merged_designs.gv`，再读取 `rtl1` 阶段生成的设计网表，并执行 `run_build_model`。

### 5.3 配置 CDT、OCC 和 LBIST

```tcl
set_codet_scan_en scan_en
set_codet_update cdt_update
set_codet_clk test_clk

set_occ_clk -source wb_clk_i_BUF/Y
set_codet_chain_count 16
set_codet_channel_count 1
set_insert_logic {codet occ lbist}
set_synthesis_script ../DC/scripts/dc_setup.tcl
check_drc
insert_logic
generate_icl_pattern
```

| 命令或配置 | 作用 |
| --- | --- |
| `set_codet_scan_en scan_en` | 指定 CDT 扫描使能信号 |
| `set_codet_update cdt_update` | 指定 CDT 更新信号 |
| `set_codet_clk test_clk` | 指定 CDT 测试时钟 |
| `set_occ_clk -source wb_clk_i_BUF/Y` | 指定 OCC 时钟源引脚 |
| `set_codet_chain_count 16` | 将 `chain_count` 参数设为 16 |
| `set_codet_channel_count 1` | 将 `channel_count` 参数设为 1 |
| `set_insert_logic {codet occ lbist}` | 指定要插入的 CDT、OCC 和 LBIST 逻辑；列表项使用空格分隔 |
| `set_synthesis_script ../DC/scripts/dc_setup.tcl` | 指定综合配置脚本 |
| `check_drc` | 检查设计规则 |
| `insert_logic` | 插入逻辑，生成设计网表和待综合组件 |
| `generate_icl_pattern` | 生成 ICL 相关测试向量 |

使用 `-period` 可以指定时钟周期。配置两个 OCC 时钟的示例如下。

```tcl
set_occ_clk -source wb_clk_i_BUF/Y -period 3ns
set_occ_clk -source eco_clk_i_BUF/Y -period 5ns
```

### 5.4 生成的组件

相关文件位于 `txscan_outdir/instruments/i2c_master_top_0_rtl2/`。

```text
$ ll txscan_outdir/instruments/i2c_master_top_0_rtl2/
codet_1_16_run.tcl
i2c_master_top_0_rtl2_cdt_tdr.v
i2c_master_top_0_rtl2_lbist_cdt_controller.v
i2c_master_top_0_rtl2_lbist_ncp_index_decoder.v
i2c_master_top_0_rtl2_lbist_occ_0.v
i2c_master_top_0_rtl2_lbist_sib_2.v
i2c_master_top_0_rtl2_lbist.v
i2c_master_top_0_rtl2_single_chain_mode_logic.v
i2c_master_top_0_rtl2_srictrl.v
tap.v
```

| 文件或组件名称 | 用途 |
| --- | --- |
| `codet_1_16_run.tcl` | CDT ATPG 所需的配置脚本 |
| `cdt_tdr` | 测试配置寄存器 |
| `cdt_controller` | LBIST 使用的 CDT 控制组件 |
| `ncp_index_decoder` | 将测试路径索引转换为相应的 IJTAG 控制信号 |
| `occ_0` | LBIST 使用的 OCC 控制器 |
| `sib_2` | 控制 LBIST 组件接入 IJTAG 扫描链 |
| `lbist.v` | LBIST 控制器 |
| `single_chain_mode_logic` | 控制扫描链使用多链模式或单链模式 |
| `srictrl` | 测试模式下的时钟、复位和扫描控制组件 |

### 5.5 执行综合并检查输出

直接调用 txscan 完成插入后，进入综合目录执行：

```bash
cd txscan_outdir/synthesis
source i2c_master_top_0_lbist_synthesis.script
```

使用 `make run_lbist` 时，Makefile 会自动执行综合脚本。综合完成的日志示例如下。

```text
Optimization Complete
---------------------
Writing verilog file '/proot/workareas/jqjiang/gitlab/test_golden/tests/work_flow_bottom_up/lbist_block1_two_occ/txscan_outdir/synthesis/lbist_output/i2c_master_top_0_rtl2_lbist_sib_2.gv'.
exit

Memory usage for this session 221 Mbytes.
Memory usage for this session including child processes 221 Mbytes.
CPU usage for this session 28 seconds ( 0.01 hours ).
Elapsed time for this session 31 seconds ( 0.01 hours ).

Thank you...
```

确认日志中没有 `Error`，且以下综合输出文件已经生成，再继续后续步骤。

```text
$ ll lbist_output
merged_designs.gv
```

该文件的工程相对路径为：

```text
txscan_outdir/synthesis/lbist_output/merged_designs.gv
```

<a id="scan-insert"></a>

## 6 扫描链插入

### 6.1 执行命令

在工程目录中执行以下命令。

使用 Makefile：

```bash
make run_scan_insert
```

直接调用 txscan：

```bash
./txscan scripts/4_run_scan_insert.tcl
```

### 6.2 设计与库单元配置

```tcl
set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;
insertion_on
set_output_dir txscan_outdir

set_dft_cell -latch LATNQ_X2M_A12TS_C35 Q D GN;
set_dft_cell -buffer BUFH_X1M_A12TS_C35 Y A;
set_dft_cell -dff DFFQ_X4M_A12TS_C35 Q D CK;
set_dft_cell -mux MX2_X0P5B_A12TS_C35 Y A B S0;
set_dft_cell -inverter INV_X0P5B_A12TS_C35 Y A;
set_dft_cell -and AND2_X0P5B_A12TS_C35 Y A B;
set_dft_cell -nand NAND2B_X0P5M_A12TS_C35 Y AN B;
set_dft_cell -or OR2_X0P5B_A12TS_C35 Y A B;
set_dft_cell -clock_gater PREICG_X0P6B_A12TS_C35 ECK E SE CK
set_dft_cell -scan_dff SDFFQ_X1M_A12TS_C35 Q D SI SE CK

set_context_dft design_id rtl4

read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v

read_lib_config
```

本阶段使用 `rtl4` 作为标识，并通过 `set_dft_cell -scan_dff` 指定扫描触发器。`read_lib_config` 读取此前生成的库配置。

### 6.3 扫描链插入与灰箱模型生成

```tcl
read_netlist ./txscan_outdir/synthesis/lbist_output/merged_designs.gv

read_netlist ./txscan_outdir/dftInsert/i2c_master_top_0_rtl2/i2c_master_top_0.v
set_wrapper_analysis_options -exclude_ports wb_clk_i
#set_insert_logic {insertion}
#set_scan_analysis wrapper_cell
#insert_logic
insert_chain -analysis_wrapper_cell
report_wrapper_cells ./txscan_outdir/dftInsert/i2c_master_top_0_rtl4/wrapper_cells.rpt

generate_greybox
```

脚本先读取 LBIST 综合后的组件和 `rtl2` 阶段的设计网表，再完成以下操作：

- 使用 `set_wrapper_analysis_options -exclude_ports` 指定不参与 wrapper 分析的端口。多个端口可按工具支持的形式使用逗号或空格分隔。
- 使用 `insert_chain -analysis_wrapper_cell` 分析 wrapper cells，并连接扫描链。
- 使用 `report_wrapper_cells` 写出 wrapper cell 报告。
- 使用 `generate_greybox` 生成灰箱模型。

### 6.4 输出文件

扫描链插入结果位于 `txscan_outdir/dftInsert/i2c_master_top_0_rtl4/`。

```text
$ ll txscan_outdir/dftInsert/i2c_master_top_0_rtl4/
autofix.rpt
chain_clock.rpt
i2c_master_top_0.fast_capture.sdc
i2c_master_top_0.greybox.v
i2c_master_top_0.lbist_capture.sdc
i2c_master_top_0.lbist_shift.sdc
i2c_master_top_0.scan.def
i2c_master_top_0.shift.sdc
i2c_master_top_0.slow_capture.sdc
i2c_master_top_0.v
scan_cells.rpt
wrapper_cells.rpt
```

| 文件 | 内容 |
| --- | --- |
| `autofix.rpt` | set、reset 相关单元的自动修复报告 |
| `chain_clock.rpt` | 扫描链上的时钟信息 |
| `i2c_master_top_0.fast_capture.sdc` | 快速捕获的时序约束 |
| `i2c_master_top_0.lbist_capture.sdc` | LBIST 捕获的时序约束 |
| `i2c_master_top_0.lbist_shift.sdc` | LBIST 移位的时序约束 |
| `i2c_master_top_0.shift.sdc` | 扫描移位的时序约束 |
| `i2c_master_top_0.slow_capture.sdc` | 慢速捕获的时序约束 |
| `i2c_master_top_0.v` | 完成扫描链插入后的设计网表 |
| `i2c_master_top_0.greybox.v` | 灰箱模型 |
| `scan_cells.rpt` | 扫描单元统计报告 |
| `wrapper_cells.rpt` | wrapper cell 统计报告 |

<a id="atpg-cdt"></a>

## 7 CDT ATPG

### 7.1 执行命令

在工程目录中执行以下命令。

使用 Makefile 生成两种模式的向量：

```bash
make run_atpg_compress
```

直接调用 txscan 时，分别传入 `transition` 或 `stuckat`：

```bash
./txscan scripts/6_run_atpg_cdt.tcl transition
./txscan scripts/6_run_atpg_cdt.tcl stuckat
```

### 7.2 设计读取与输出设置

以下为脚本中的设计读取和输出设置部分。

```tcl
set_time 1
set_memory 1
set subtest [lindex $argv 0]
set_logfile logs/atpg_cdt_${subtest}.log
set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;

source ./txscan_outdir/instruments/i2c_master_top_0_rtl2/codet_1_16_run.tcl


read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v

read_netlist -keep_undefine ./txscan_outdir/dftInsert/i2c_master_top_0_rtl4/i2c_master_top_0.v

run_build_model
write_image AtpgCompress/i2c_master_top_0.bin

write_patterns -stil AtpgCompress/patterns/i2c_master_top_0_${subtest}.stil -verilog -parallel -ignore_x
#write_faults -dt AtpgCompress/i2c_master_top_0_${subtest}_faults_dt
write_faults -all AtpgCompress/i2c_master_top_0_${subtest}_faults
```

`set_time 1` 和 `set_memory 1` 开启时间、内存信息显示。`set subtest [lindex $argv 0]` 读取第一个脚本参数。脚本随后配置日志、设计名称、设计层级、电源和地，并读取 CDT 配置脚本、库文件及扫描链插入后的网表。

`run_build_model` 建立设计模型，`write_image` 保存模型。后续在网表保持相同的情况下，可使用 `read_image` 读取保存的模型，以减少模型构建时间。

`write_patterns` 和 `write_faults` 设置输出格式和路径。

| 选项 | 用途 |
| --- | --- |
| `-stil <路径>` | 输出 STIL 格式向量 |
| `-verilog -parallel` | 输出并行 Verilog 测试平台 |
| `-verilog -serial` | 输出串行 Verilog 测试平台；该命令放在脚本末尾 |
| `-ignore_x` | 并行仿真时，对期望值为 `x` 的 PO 或 PPO，不因实际输出为 `0` 或 `1` 而报告不匹配 |
| `write_faults -all <路径>` | 输出全部故障信息 |

### 7.3 stuckat 和 transition 分支

以下为模式配置、DRC 和向量生成部分。

```tcl
if { ${subtest} == "stuckat" } {
    report_scan_chains AtpgCompress/scan_cells.rpt
    # add_net_connections sri_cdt_tdr_ctrl_inst/test_mode_latch_reg/Q 1

    import_int_cdt_mode
    force_dft_signal occ_enable 0
    force_dft_signal async_reset_disable 1
    force_dft_signal async_set_disable 1
    force_dft_signal memory_bypass_en 1
    #force_dft_signal dft_signal_1 1

    run_drc -procedure ./txscan_outdir/spf/i2c_master_top_0_cdt.spf

    #    gui_start
    atpg
}
if { ${subtest} == "transition" } {
    import_int_cdt_mode

    force_dft_signal occ_enable 1
    force_dft_signal async_reset_disable 1
    force_dft_signal async_set_disable 1
    force_dft_signal memory_bypass_en 1

    set_occ_file ./txscan_outdir/config/occ_clock.config
    #set_dff C0 sib_sti_inst.occ_ctrl_reg_2_
    #set_dff C0 PROCESSOR_1.clock_module_0.omsp_clock_module_0_U27_control_inst.occ_control.ShiftReg.FF_reg_2_
    run_drc -procedure ./txscan_outdir/spf/i2c_master_top_0_cdt.spf -transition
    #gui_start
    atpg
}
convert_stil2verilog AtpgCompress/patterns/i2c_master_top_0_${subtest}.stil
```

`stuckat` 分支先写出扫描链报告，通过 `import_int_cdt_mode` 设置 CDT 测试模式，再配置测试控制信号。

| 控制信号 | `stuckat` | `transition` | 用途 |
| --- | --- | --- | --- |
| `occ_enable` | `0` | `1` | transition 测试时启用 OCC 的功能时钟控制 |
| `async_reset_disable` | `1` | `1` | 禁用异步复位 |
| `async_set_disable` | `1` | `1` | 禁用异步置位 |
| `memory_bypass_en` | `1` | `1` | 启用 memory bypass |

`import_int_cdt_mode` 使用 txscan 插入流程生成的配置，相关 MBIST、CDT 和 OCC 步骤应已完成。

`run_drc -procedure` 读取 SPF 文件并检查设计规则。SPF 描述测试流程所需的端口和操作信息，由 txscan 插入流程生成。transition 分支还通过 `set_occ_file` 读取 OCC 配置，并为 `run_drc` 添加 `-transition`。

如需查看连接和信号赋值，可以启用 `gui_start`，在图形界面中切换 `shift`、`hold` 和 `capture` 模式。

`atpg` 生成测试向量，常用选项如下。

| 选项 | 用途 |
| --- | --- |
| `-thread X` | 使用 `X` 个线程 |
| `-pattern_num X` | 向量数量达到 `X` 时结束 ATPG |
| `-fault_coverage X` | 故障覆盖率达到 `X` 时结束 ATPG |

`convert_stil2verilog` 将 STIL 文件转换为用于仿真的 Verilog 文件。需要 WGL 格式时，可以使用 `convert_stil2wgl`。

### 7.4 覆盖率示例

以下数据来自本案例的运行报告。

| 模式 | 故障总数 | 向量数量 | Fault Coverage | Test Coverage |
| --- | ---: | ---: | ---: | ---: |
| CDT transition | 4086 | 147 | 62.21% | 88.17% |
| CDT stuckat | 5858 | 89 | 75.74% | 90.74% |

![CDT transition 覆盖率报告](images/cdt_transition_report.png)

*图 2 CDT transition 覆盖率报告。*

![CDT stuckat 覆盖率报告](images/cdt_stuckat_report.png)

*图 3 CDT stuckat 覆盖率报告。*

<a id="atpg-ext"></a>

## 8 EXT ATPG

### 8.1 执行命令

在工程目录中执行以下命令。

使用 Makefile：

```bash
make run_atpg_ext
```

直接调用 txscan：

```bash
./txscan scripts/7_run_atpg_ext.tcl stuckat
./txscan scripts/7_run_atpg_ext.tcl transition
```

### 8.2 读取灰箱模型与设置输出

```tcl
set_time 1
set_memory 1
set subtest [lindex $argv 0]
set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;

read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v
read_netlist -keep_undefine ./txscan_outdir/dftInsert/i2c_master_top_0_rtl4/i2c_master_top_0.greybox.v

run_build_model
write_image AtpgBypass/i2c_master_top_0.bin

write_patterns -stil AtpgBypass/patterns/i2c_master_top_0_ext_${subtest}.stil -verilog -parallel -ignore_x
#load_faults -dt AtpgCompress/i2c_master_top_0_${subtest}_faults_dt
write_faults -all AtpgBypass/i2c_master_top_0_${subtest}_ext_faults
```

EXT ATPG 使用 `i2c_master_top_0.greybox.v`。其设计构建、模型保存、向量输出和故障输出设置与 CDT ATPG 的对应步骤相同。

### 8.3 模式配置与向量生成

```tcl
if { ${subtest} == "stuckat" } {
    report_scan_chains AtpgBypass/scan_cells.rpt
    # add_net_connections sri_cdt_tdr_ctrl_inst/test_mode_latch_reg/Q 1
    import_ext_bypass_mode
    force_dft_signal occ_enable 0
    force_dft_signal async_reset_disable 1
    force_dft_signal async_set_disable 1
    force_dft_signal memory_bypass_en 1

    run_drc -procedure ./txscan_outdir/spf/i2c_master_top_0_bypass_ext.spf

    atpg
}
if { ${subtest} == "transition" } {
    import_ext_bypass_mode
    force_dft_signal occ_enable 1
    force_dft_signal async_reset_disable 1
    force_dft_signal async_set_disable 1
    force_dft_signal memory_bypass_en 1

    set_occ_file ./txscan_outdir/config/occ_clock.config
    #set_dff C0 sib_sti_inst.occ_ctrl_reg_2_
    #set_dff C0 PROCESSOR_1.clock_module_0.omsp_clock_module_0_U27_control_inst.occ_control.ShiftReg.FF_reg_2_
    run_drc -procedure ./txscan_outdir/spf/i2c_master_top_0_bypass_ext.spf -transition
    #gui_start
    atpg
}
convert_stil2verilog AtpgBypass/patterns/i2c_master_top_0_ext_${subtest}.stil
```

`import_ext_bypass_mode` 设置 EXT bypass 测试模式，使用插入流程生成的配置。设计规则检查读取 `i2c_master_top_0_bypass_ext.spf`。transition 分支启用 OCC，并为 `run_drc` 添加 `-transition`。

<a id="gen-lbist"></a>

## 9 LBIST 向量生成

### 9.1 执行命令

在工程目录中执行以下命令。

使用 Makefile：

```bash
make run_gen_lbist
```

直接调用 txscan：

```bash
./txscan scripts/8_run_gen_lbist.tcl
```

### 9.2 设计读取与仿真设置

```tcl
set_time 1
set_memory 1
set subtest lbist
set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;
set_output_dir txscan_outdir

set_context_dft design_id rtl2
add_nofaults -shift_clock
source ./txscan_outdir/instruments/i2c_master_top_0_rtl2/codet_1_16_run.tcl


read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v

read_netlist -keep_undefine ./txscan_outdir/dftInsert/i2c_master_top_0_rtl4/i2c_master_top_0.v

run_build_model
write_image AtpgCompress/i2c_master_top_0.bin

#write_patterns -stil AtpgCompress/i2c_master_top_0_${subtest}.stil -verilog -parallel -ignore_x
#write_faults -dt AtpgCompress/i2c_master_top_0_${subtest}_faults_dt
write_faults -all AtpgCompress/i2c_master_top_0_${subtest}_faults

set_sim_shift_count 6
```

本阶段将 `subtest` 设为 `lbist`，当前 DFT 阶段标识设为 `rtl2`，并读取 CDT 配置脚本、库文件和扫描链插入后的设计网表。

`add_nofaults -shift_clock` 设置与仅使用移位时钟的逻辑相关的故障排除项。`write_image` 保存模型，`write_faults` 指定故障输出路径。

`set_sim_shift_count 6` 设置并行仿真在捕获前执行 6 个移位周期。默认测试平台在一个移位周期后开始捕获；`stuckat` 使用一个捕获周期，`transition` 使用两个捕获周期。增加移位周期数可以观察未知值的传播，所设置的周期数应小于扫描链长度。

### 9.3 故障仿真与向量生成

```tcl
import_int_cdt_mode

force_dft_signal occ_enable 1
force_dft_signal async_reset_disable 1
force_dft_signal async_set_disable 1
force_dft_signal memory_bypass_en 1

set_occ_file ./txscan_outdir/config/occ_clock.config

run_drc -procedure ./txscan_outdir/spf/i2c_master_top_0_lbist.spf -transition -lbist_fsim
#gui_start

set_prpg_file prpg.log

set_warmup_patterns 1
set_random_patterns 211
set_lbist_controller_options -capture_procedure {i2c_master_top_0_rtl2_lbist_occ_0_inst 100}
set_initial_seed 10000111000001011110010100101001

lbist_fault_sim

gen_lbist_vec
```

`import_int_cdt_mode` 配置内部 CDT 模式。脚本将 `occ_enable` 设为 `1`，禁用异步复位和异步置位，并启用 memory bypass。

`set_occ_file` 指定 OCC 配置文件。LBIST 故障仿真的 `run_drc` 同时使用 `-transition` 和 `-lbist_fsim`，捕获阶段执行两个时钟周期。

主要参数如下。

| 命令或参数 | 本例设置 | 作用 |
| --- | --- | --- |
| `set_prpg_file` | `prpg.log` | 记录各周期的 PRPG、MISR 状态，供调试使用 |
| `set_warmup_patterns` | `1` | 设置预热向量数量；默认值为 16 |
| `set_random_patterns` | `211` | 设置随机测试向量数量 |
| `set_lbist_controller_options -capture_procedure` | `i2c_master_top_0_rtl2_lbist_occ_0_inst 100` | 指定 OCC 实例及其使用的向量比例；本例分配 100% |
| `set_initial_seed` | `10000111000001011110010100101001` | 设置 PRPG 的 32 位初始值 |
| `lbist_fault_sim` | 无附加参数 | 执行 LBIST 故障仿真并计算覆盖率 |
| `gen_lbist_vec` | 无附加参数 | 生成 LBIST 测试向量 |

配置多个 OCC 时，实例名称使用 OCC 配置中的实例名称，各实例分配的向量比例之和为 100%。可以调整随机向量数量、各 OCC 的向量比例和 PRPG 初始值，结合 `prpg.log` 分析覆盖率。

### 9.4 覆盖率与生成文件

本案例的 LBIST 报告包含 4428 个故障，使用 211 个测试向量，Fault Coverage 为 70.69%，Test Coverage 为 80.13%。

![LBIST 故障覆盖率报告](images/lbist_report.png)

*图 4 LBIST 故障覆盖率报告。*

向量文件位于 `txscan_outdir/patterns/i2c_master_top_0_rtl2/`。

```text
% ll txscan_outdir/patterns/i2c_master_top_0_rtl2
total 172K
drwxrwxr-x 2 syhan ae 155 Jan  6 14:22 .
drwxrwxr-x 3 syhan ae  43 Dec 23 13:59 ..
-rw-rw-r-- 1 syhan ae 59K Jan  6 09:35 pattern.v
-rw-rw-r-- 1 syhan ae 50K Jan  6 09:35 pattern.v.0.vec
-rw-rw-r-- 1 syhan ae  22 Jan  6 09:35 pattern.v.cfg
-rw-rw-r-- 1 syhan ae 50K Jan  6 09:35 self_test_pattern.v.0.vec
-rw-rw-r-- 1 syhan ae  32 Jan  6 09:35 self_test_pattern.v.cfg
```

其中包含 `pattern.v`、普通测试使用的 `.vec` 和 `.cfg` 文件，以及 `self_test_pattern` 对应的 `.vec` 和 `.cfg` 文件。

<a id="atpg-ccm"></a>

## 10 CCM 向量生成

### 10.1 执行命令

在工程目录中执行以下命令。

使用 Makefile：

```bash
make run_atpg_ccm
```

直接调用 txscan：

```bash
./txscan scripts/10_run_atpg_ccm.tcl
```

### 10.2 脚本内容

```tcl
set_time 1
set_memory 1
set_logfile logs/atpg_ccm.log

set_current_design i2c_master_top_0
set_design_level block
#set_config hier_dot %;

set_config power VDD;
set_config ground GND;

read_netlist -lib ../src/Nangate_pads.txscan.v \
                  ../src/sc12mc_cln28hpm_base_svt_c35.txscan.v
read_netlist -keep_undefine ./txscan_outdir/dftInsert/i2c_master_top_0_rtl4/i2c_master_top_0.v

run_build_model
write_image AtpgBypass/i2c_master_top_0_ccm.bin

write_patterns -stil AtpgBypass/i2c_master_top_0_ccm.stil -verilog -parallel -ignore_x
#load_faults -dt AtpgCompress//i2c_master_top_0_${subtest}_faults_dt
write_faults -all AtpgBypass/i2c_master_top_0_ccm_faults

report_scan_chains AtpgBypass/scan_cells_ccm.rpt
# add_net_connections sri_cdt_tdr_ctrl_inst.test_mode_latch_reg/Q 1
import_ccm_mode
add_pi_cons tmux_channel_in0 0
run_drc -procedure ./txscan_outdir/spf/i2c_master_top_0_ccm.spf

atpg

convert_stil2verilog AtpgBypass/i2c_master_top_0_ccm.stil
```

CCM 模式直接使用上述脚本入口。`import_ccm_mode` 配置 CCM 测试模式，`add_pi_cons tmux_channel_in0 0` 将输入 `tmux_channel_in0` 约束为 `0`。`run_drc` 使用 `i2c_master_top_0_ccm.spf`，随后生成向量并转换为 Verilog 格式。

<a id="sim-atpg"></a>

## 11 ATPG 仿真

### 11.1 准备测试平台文件

ATPG 仿真环境与 top 层级的 ATPG 仿真环境相同，输入文件和 `dump.do` 中的测试平台顶层名称按本 block 设置。

在 ATPG 仿真目录中，根据测试模式执行以下命令之一：

```bash
make copy_bypass_tb
```

```bash
make copy_transition_tb
```

复制目标及清理目标如下。

```makefile
clean:
	@rm -rf ./*/${BIN}
	@rm -rf ./*/${BIN}.Csrc
	@rm -rf ./*/${BIN}.daidir
	@rm -rf ./*/wave*
	@rm -rf ./*/*.log
	@rm -rf ./*/*.key
	@rm -rf ./*/novas.*
	@rm -rf ./*/verdiLog ./*/logs
	@rm -rf ./*/*.v*

copy_bypass_tb:
	@cp ../txscan_outdir/verilogPatterns/*_transition.par.v* ./bypass_AC_par
	@cp ../AtpgBypass/patterns/*_transition.converted.ser.v* ./bypass_AC_ser
	@cp ../txscan_outdir/verilogPatterns/*_stuckat.par.v* ./bypass_DC_par
	@cp ../AtpgBypass/patterns/*_stuckat.converted.ser.v* ./bypass_DC_ser

copy_transition_tb:
	@cp ../txscan_outdir/verilogPatterns/*_transition.txscan.par.v* ./cdt_AC_par
	@cp ../AtpgCompress/patterns/*_transition.converted.ser.v* ./cdt_AC_ser
	@cp ../txscan_outdir/verilogPatterns/*_stuckat.txscan.par.v* ./cdt_DC_par
	@cp ../AtpgCompress/patterns/*_stuckat.converted.ser.v* ./cdt_DC_ser
```

### 11.2 atpg.f 文件

`atpg.f` 文件节选如下，列出库文件、设计网表和 Verilog 测试平台。

```text
-v ../../../src/Nangate_pads.v

../../txscan_outdir/dftInsert/i2c_master_top_0_rtl4/i2c_master_top_0.v

./i2c_master_top_0_transition.txscan.par.v
```

### 11.3 dump.do 文件

```tcl
call {$fsdbAutoSwitchDumpfile} {8000} {"wave.fsdb"} {100}
call {$fsdbDumpvars} {0} {i2c_master_top_0_i2c_master_top_0_transition_txscan_par_v_ctl}
force i2c_master_top_0_i2c_master_top_0_transition_txscan_par_v_ctl.i2c_master_top_0_inst.wb_clk_i_BUF.Y 1 3ns, 0 7ns -repeat 10ns
run
```

`dump.do` 设置波形输出、测试平台层级和时钟激励。测试平台顶层名称与当前使用的 Verilog 测试平台一致。

### 11.4 运行仿真

在对应的仿真目录中执行：

```bash
make vsim
```

<a id="sim-lbist"></a>

## 12 LBIST 向量仿真

### 12.1 准备仿真文件

以下以 VCS 为例。仿真目录中准备以下文件。

```text
-rw-rw-r-- 1 syhan ae 117 Dec 23 13:59 dump.do
-rw-rw-r-- 1 syhan ae 292 Dec 23 13:59 lbist.f
-rw-rw-r-- 1 syhan ae 138 Dec 23 13:59 Makefile
-rw-rw-r-- 1 syhan ae 106 Jan  6 08:55 run_selftest.csh
```

文件列表中的设计文件、库文件和测试平台路径按当前仿真目录填写。

### 12.2 dump.do 文件

`dump.do` 包含波形输出指令，测试平台顶层为 `TB`。

```tcl
call {$fsdbAutoSwitchDumpfile} {8000} {"wave.fsdb"} {100}
call {$fsdbDumpvars} {0} {TB}
call {$fsdbDumpMDA} {TB}
run
```

### 12.3 lbist.f 文件

`lbist.f` 指定库文件、公共 RTL、测试平台、扫描网表和 TAP 文件。

```text
-v ../../src/sc12mc_cln28hpm_base_svt_c35.v
-v ../../src/Nangate_pads.v

../txscan_outdir/commonRtl.v

../txscan_outdir/patterns/i2c_master_top_0_rtl2/pattern.v
../txscan_outdir/dftInsert/i2c_master_top_0_rtl4/i2c_master_top_0.scan.v

../txscan_outdir/instruments/i2c_master_top_0_rtl1/tap.v
```

### 12.4 Makefile 参考

以下为编译和仿真相关的 Makefile 节选。

```makefile
export STILDPV_HOME=/eda/synopsys/dc/dc_2018.06-SP5-5/linux64/stildpv/
syn_lib_path =/eda/synopsys/dc/dc_2022.03-SP5-5/linux64/stildpv/lib
BIN := lbist
VSIMARG := +NEWPATH=../txscan_outdir/patterns/i2c_master_top_0_rtl2
COMPARG := +define+BLOCK_LEVEL

LOG = logs
FILE = ${BIN}.f

COMP_OPTS = -full64 -V \
    $(INC:%=+incdir+%)\
    -picarchive -Mmakep=gmake +v2k +plusarg_save +libverbose -M +nospecify -sverilog \
    +udpsched +alwaystrigger +nowarningTFIPC \
    +notimingchecks +define+functional -timescale=1ns/10ps \
    -notice -Mupdate +delay_mode_zero +define+txscan_serial \
    +define+txscan_msg=1 -cc /usr/bin/gcc \
    -cpp /usr/bin/g++ \
    -debug_acc+all -debug_region+cell+encrypt -debug_region=cell+lib \
    -rpath ${VERDI_HOME}/share/PLI/VCS/LINUXAMD64 \
    -P ${VERDI_HOME}/share/PLI/VCS/linux64/novas.tab ${VERDI_HOME}/share/PLI/VCS/linux64/pli.a \
    -Mdir=${BIN}.Csrc -o ${BIN} \
    -error=noMPD \
    -f ./${FILE} -l ${LOG}/compile.log

${BIN}:
	@mkdir -p ${LOG}
	vcs $(COMP_OPTS) $(COMPARG)
```

仿真、波形查看和清理目标如下。

```makefile
vsim: ${BIN}
	./${BIN} -ucli -do dump.do -l ${LOG}/${BIN}.log ${VSIMARG}

vui:
	verdi $(INC:%=+incdir+%) -f ${BIN}.f ${COMPARG} -ssf ./wave_000.fsdb

.PHONY: ${BIN}

clean:
	@rm -rf ${BIN}
	@rm -rf *.Csrc
	@rm -rf *.daidir
	@rm -rf wave*
	@rm -rf *.log
	@rm -rf *.key
	@rm -rf novas.*
	@rm -rf verdiLog logs
```

`STILDPV_HOME`、`syn_lib_path` 和 `VERDI_HOME` 使用本机工具安装路径。`VSIMARG` 通过 `+NEWPATH` 指定向量目录，`COMPARG` 使用 `+define+BLOCK_LEVEL` 选择 block 层级配置。

### 12.5 运行 LBIST pattern 仿真

在该目录中执行：

```bash
make vsim
```

### 12.6 运行 self_test pattern 仿真

通过 `+CONFIG=self_test_pattern` 选择自测试向量：

```bash
make vsim -B VSIMARG="+NEWPATH=../txscan_outdir/patterns/i2c_master_top_0_rtl2 +CONFIG=self_test_pattern"
```
