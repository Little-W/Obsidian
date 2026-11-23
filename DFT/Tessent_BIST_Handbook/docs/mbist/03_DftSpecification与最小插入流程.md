---
title: "MBIST 03 DftSpecification与最小插入流程"
reference_version: "Tessent MemoryBIST 2025.1, Revision 36"
updated: 2026-11-20
---

# MBIST 03 DftSpecification与最小插入流程

[大手册总目录](../../README.md) · [MBIST 导读](README.md) · [上一篇：工程输入与存储器识别](02_工程输入与存储器识别.md) · [下一篇：March算法与硬编码UDA](04_March算法与硬编码UDA.md)

生成可检查的 DftSpecification，并用分阶段脚本完成规划、插入和测试生成。

| 本章工作 | 内容 |
|---|---|
| 输入 | 已识别的设计与 Memory TCD、时钟、测试访问与分组参数 |
| 输出 | 初始及最终配置、TSDB、ICL、Patterns 配置和阶段日志 |
| 配套文件 | [MBIST 实验目录](../../labs/mbist_tessent/README.md) |

本章命令以 `labs/mbist_tessent/` 为当前目录。Tessent 配置与 Tcl 接口采用 2025.1 Revision 36。

## 1. 四类配置对象

### 1.1 配置树与命令执行顺序

Tessent 配置文件由专用配置语法解释花括号中的 wrapper、属性和值。以下四类对象应分别保存和审查。

| 对象 | 解决的问题 | 主要阶段 |
|---|---|---|
| `DefaultsSpecification` | 自动规划时采用什么默认限制 | 创建 DFT 配置之前 |
| `DftSpecification` | 生成哪些控制器、接口和硬件能力 | 硬件生成之前 |
| `MemoryOperationsSpecification` | 自定义 Algorithm 与 OperationSet 的内容 | 硬编码生成前或软算法加载时 |
| `PatternsSpecification` | 本次如何配置、启动和检查已存在的测试硬件 | 测试激励生成阶段 |

`extra_algorithms` 定义增加的硬件算法支持，Patterns 则选择本次运行的算法。运行选择必须满足已经生成的硬件能力或软加载资源，因此两类配置应共同检查。[^MB03_MANUAL]

### 1.2 查询语法与实际值

```tcl
help set_memory_instance_options
help set_config_value
report_config_syntax DefaultsSpecification/DftSpecification/MemoryBist

set spec [create_dft_specification]
report_config_data $spec
report_config_data ${spec}/MemoryBist/Controller(c1) -show_unspecified
```

`report_config_syntax` 用来查看当前版本支持的结构与参数；`report_config_data` 查看当前对象内容。`-show_unspecified` 有助于看到未显式写入文件的默认项。对某个属性，进一步使用 `get_config_value` 查询。保存实际报告，比仅保存一份输入 Tcl 更有助于复现。[^MB03_MANUAL]

### 1.3 微程序指令、控制器批次与测试阶段

`MicroProgram/Instruction` 是 March 微程序的一条指令；`DftSpecification/.../Controller/Step` 是控制器内的一批存储器；`PatternsSpecification/.../TestStep` 则是测试图形中的一次执行阶段。它们分别描述指令、同时测试的成员和运行阶段。

![图 3 微程序、控制器步骤与测试图形](../../assets/mbist/03_levels.svg)

例如，Controller(c1) 的第一个 Step 可以包含两个 SRAM，每个 SRAM 都执行完整的六阶段 March C−。两个 SRAM 都完成该 Step 所选择的完整算法。一个 Patterns 的 TestStep 又可能同时启动多个 Controller。

### 1.4 导出、修改与重新导入

```tcl
write_config_data reports/auto.dft_spec -wrappers $spec
```

导出的完整 DFT 配置中还包括 IJTAG、时钟和其他相关对象。外部编辑时应保留这些信息。[外部优化与精确配置导入](07_外部优化与精确配置导入.md)提供一种保守方法：只改现有控制器内的 Step 归属，完整保留每个 MemoryInterface 的原有配置；然后在一个重新加载相同设计和库的干净会话中直接读入完整配置。

```tcl
# 已加载相同设计、TCD、时钟和约束，且 check_design_rules 已通过。
# 此分支不再调用 create_dft_specification。
read_config_data reports/edited.dft_spec
set spec [get_config_elements DftSpecification]
process_dft_specification -validate_only
```

避免“导入外部结果以后又调用自动规划”而覆盖自己的调整。编辑后通过校验，也不表示功率和时序都已完成验证；它首先证明工具配置结构和适用规则可以接受。

---

## 2. 最小插入流程

### 2.1 主流程代码

下面是便于阅读的主流程，不包含具体 PDK 和项目库路径。`site_load_design.tcl`、`site_access_setup.tcl` 是本例要求工程自行提供的脚本，不是 Tessent 内置命令。

```tcl
set_context dft -rtl
set_tsdb_output_directory ./work/baseline/tsdb

# 现场脚本：读取 Tessent 单元库、Memory TCD 与完整 RTL。
source site_load_design.tcl
set_current_design mbist_lab
set_design_level physical_block
set_dft_specification_requirements -memory_test on
add_clocks CLK -period 10ns -label clka

# 现场脚本：测试模式、复位、门控与块级测试访问安排。
source site_access_setup.tcl

# 规划参数在 create_dft_specification 之前设置。
set_defaults_value DftSpecification/MemoryBist/max_steps_per_controller 4
set_defaults_value DftSpecification/MemoryBist/max_memories_per_step 4
set_defaults_value DftSpecification/MemoryBist/max_power_per_step 60

report_memory_instances
check_design_rules
set spec [create_dft_specification]
report_config_data ${spec}/MemoryBist
write_config_data ./work/baseline/auto.dft_spec -wrappers $spec

# 在此处调整算法、软微程序资源或精确分组。
process_dft_specification -validate_only
process_dft_specification
extract_icl

set pat_spec [create_patterns_specification]
report_config_data $pat_spec

# 在此处选择实际执行算法和全地址测试范围。
process_patterns_specification

# 仿真库与仿真器选项按工程环境配置。
set_simulation_library_sources -v ./models/sram_sim.v -v ./models/stdcells.v
run_testbench_simulations
check_testbench_simulations
```

各命令构成的阶段顺序依据原厂流程；库、访问、时钟与仿真设置必须由实际工程补全。[^MB03_MANUAL]

### 2.2 每一阶段的作用与输出

**设计加载。** 工具必须看到正确的顶层、子模块及存储器测试描述。在这一阶段完成模块解析、库模型和层次检查，再将明确的实例清单交给分组程序。

**规则检查。** `check_design_rules` 分析测试时钟、存储器可访问性等条件，并进入后续规划所需状态。对每个 DRC，先理解电路含义和工具建议，再决定修改设计、补充约束或使用适用的自动修复，不以“减少告警数量”为唯一目标。

**创建配置。** `create_dft_specification` 产生可检查的结构方案。这是分组算法与工具实现之间最重要的边界：此时能看到实际 Controller/Step/MemoryInterface 归属，但尚未等同于完成所有硬件生成。

**配置校验。** `process_dft_specification -validate_only` 检查配置，不生成测试 RTL、不修改设计。尤其在手工移动接口或替换算法后，应单独运行并保存日志。[^MB03_MANUAL]

**生成与插入。** `process_dft_specification` 根据最终配置生成测试逻辑并连接到设计。TSDB 中保存生成的测试部件及修改后的设计；实际文件位置以运行日志为准。`-no_insertion` 用于只生成测试逻辑；需要连接到设计时，采用本例的正式插入过程并检查修改后的设计。[^MB03_MANUAL]

**访问描述与激励。** `extract_icl` 提取测试访问结构。之后生成 PatternsSpecification，选择测试行为，再生成测试激励与仿真平台。读写比较逻辑正确和测试访问网络正确都需要检查。

**验证与交付。** `run_testbench_simulations` 启动仿真，`check_testbench_simulations` 检查状态。还需要检查哪些测试真正运行、是否采用完整地址、是否包含故障案例，以及是否具有正确的宏行为模型。

### 2.3 阶段性检查点

| 检查点 | 应保存的检查结果 |
|---|---|
| 设计可识别 | 目标宏全部在清单中，端口与时钟信息正确 |
| 方案合法 | DFT 配置校验通过，实际分组与预期一致 |
| 硬件已插入 | 生成日志、修改后的 RTL/网表、访问结构 |
| 算法实际运行 | Patterns 中的算法选择和宏端口波形一致 |
| 验证完成 | 明确仿真类型、地址范围、测试集合与结果 |

---

## 3. 可移植的工程脚本

### 3.1 工程目录

```text
Tessent_BIST_Handbook/
  docs/mbist/                  本部分十个章节与导读
  assets/mbist/                十幅 SVG 与 PNG 图示
  labs/mbist_tessent/
    scripts/
      site_setup.tcl          现场配置模板
      grouping_defaults.tcl   自动规划参数
      run_mbist.tcl           分阶段主流程
      inspect_environment.tcl 命令与配置语法查询
    algorithms/
      lab_march_cminus.tcd_mem_lib
    examples/
      memories.csv            分组输入
      auto_synthetic.dft_spec 配置编辑教学输入
    tools/
      march_reference.py      操作级模型
      grouping_demo.py        贪心与精确划分
      config_steps.py         Step 配置编辑
      handbook_calculations.py 正文数值核算
      selftest.py             程序自测
      run_local_checks.py     本地检查入口
      check_tcl.tcl           Tcl 文本完整性
    results/                  算法与分组输出
    checks/                   运行日志与汇总
```

### 3.2 现场配置文件

将 `scripts/site_setup.tcl` 复制为 `scripts/site_local.tcl`。路径采用当前机器上的真实文件，不附带或假设存在工艺厂商业 IP。

```tcl
# Copy to site_local.tcl and fill real project inputs. No foundry IP is included.
set TOP mbist_lab
set DESIGN_LEVEL physical_block
set TESSENT_CELL_LIBS {}
set RTL_FILES {}
set MEMORY_TCD_FILES {}
set SIM_VERILOG_FILES {}
set CLOCKS {{CLK 10ns clka}}
set FLOORPLAN_DEF ""
set POWER_UPF ""
set SITE_EXTRA_SETUP ""
set SITE_SIM_SETUP ""

# plan | insert | patterns | simulate
set RUN_STAGE plan
# preserve | builtin_default | builtin_extra | uda_default | uda_extra | soft
set ALGO_MODE preserve
set ALGORITHM LabMarchCMinus
set OPERATION_SET SyncWR
set CONTROLLERS {c1}
set SOFT_INSTRUCTIONS 16

# Empty = automatic planning. Full exported DftSpecification = exact-plan import.
set MANUAL_DFT_SPEC ""
set GROUPING_TAGS ""
set PHYSICAL_CLUSTER_RATIO ""

# Read names from the generated pattern specification, not from this example.
set PATTERN_MBIST_SCOPES {
    Patterns(MemoryBist_P1)/TestStep(run_time_prog)/MemoryBist
}
set PATTERN_CONTROLLER_TARGETS {}
# Example only; replace with the real generated instance path:
# set PATTERN_CONTROLLER_TARGETS {
#   Patterns(MemoryBist_P1)/TestStep(run_time_prog)/MemoryBist/Controller(mbist_lab_rtl_tessent_mbist_c1_controller_inst)
# }
set FULL_ADDRESS_TEST 1
```


`CONTROLLERS` 是 DFT 配置中的控制器标识；`PATTERN_CONTROLLER_TARGETS` 是生成后 Patterns 配置中的完整控制器对象路径。这两个字段分别使用配置标识和生成对象路径。第一次运行可以先用 `RUN_STAGE plan` 检查前者；需要 Patterns 对象时，生成初始配置后查看 `02_initial.pat_spec`。

`ALGO_MODE` 的含义如下。切换到内置算法模式时，还必须把 `ALGORITHM` 改成实际存在、经过库兼容性确认的名称；模板里的 `LabMarchCMinus` 是本教材提供的 UDA。

| 模式 | 生成阶段 | 运行阶段 |
|---|---|---|
| `preserve` | 保留库默认配置 | 使用生成的默认测试计划 |
| `builtin_default` | 覆盖默认内置算法 | 显式选择该算法以便审查 |
| `builtin_extra` | 增加一个内置算法 | 显式选择新增算法 |
| `uda_default` | 自定义算法作为默认硬编码算法 | 显式选择自定义算法 |
| `uda_extra` | 保留默认算法并增加 UDA | 显式选择 UDA |
| `soft` | 预留软微程序资源和所需 OperationSet | 加载 UDA，生成下载和执行序列 |

### 3.3 主流程脚本

主脚本检查输入文件，并为每次运行使用独立 TSDB。日志与配置保存在相应工作目录。`require_config` 和 `ensure_wrapper` 是脚本中定义的普通 Tcl 辅助过程。

```tcl
# Entry: tessent -shell -dofile scripts/run_mbist.tcl
# Requires a project-specific scripts/site_local.tcl and licensed Tessent.
set ROOT [file normalize [file join [file dirname [info script]] ..]]
set LOCAL [file join $ROOT scripts site_local.tcl]
if {![file isfile $LOCAL]} {
    error "Create scripts/site_local.tcl from site_setup.tcl; real RTL and libraries are required."
}
source $LOCAL
proc require_file {path} {
    if {![file isfile $path]} {error "Missing file: $path"}
}
proc require_config {path} {
    set n [get_config_elements $path -count]
    if {$n != 1} {error "Expected one config object; found $n: $path"}
}
proc ensure_wrapper {path} {
    set n [get_config_elements $path -count]
    if {$n == 0} {add_config_element $path}
    require_config $path
}
foreach list_name {TESSENT_CELL_LIBS RTL_FILES MEMORY_TCD_FILES} {
    if {[llength [set $list_name]] == 0} {error "$list_name must not be empty"}
    foreach f [set $list_name] {require_file $f}
}
if {$RUN_STAGE ni {plan insert patterns simulate}} {error "Invalid RUN_STAGE"}
if {$ALGO_MODE ni {preserve builtin_default builtin_extra uda_default uda_extra soft}} {
    error "Invalid ALGO_MODE"
}
set OUT [file join $ROOT work]
if {[info exists ::env(MBIST_WORK)]} {set OUT [file normalize $::env(MBIST_WORK)]}
if {[file exists [file join $OUT tsdb]]} {
    error "Existing TSDB found. Select a fresh MBIST_WORK directory; do not overwrite a prior run."
}
file mkdir [file join $OUT reports]

set_context dft -rtl
set_tsdb_output_directory [file join $OUT tsdb]
foreach f $TESSENT_CELL_LIBS {read_cell_library $f}
foreach f $MEMORY_TCD_FILES {read_core_descriptions $f}
if {$ALGO_MODE in {uda_default uda_extra}} {
    read_core_descriptions [file join $ROOT algorithms lab_march_cminus.tcd_mem_lib]
}
foreach f $RTL_FILES {read_verilog $f}
set_current_design $TOP
set_design_level $DESIGN_LEVEL
set_dft_specification_requirements -memory_test on
foreach item $CLOCKS {
    if {[llength $item] != 3} {error "CLOCKS entries must be {port period label}"}
    lassign $item port period label
    add_clocks $port -period $period -label $label
}
if {$POWER_UPF ne ""} {require_file $POWER_UPF; read_upf $POWER_UPF}
if {$FLOORPLAN_DEF ne ""} {require_file $FLOORPLAN_DEF; read_def $FLOORPLAN_DEF}
if {$PHYSICAL_CLUSTER_RATIO ne ""} {
    if {$FLOORPLAN_DEF eq ""} {error "This example requires a DEF for physical clustering"}
    set_memory_instance_options -physical_cluster_size_ratio $PHYSICAL_CLUSTER_RATIO
}
source [file join $ROOT scripts grouping_defaults.tcl]
if {$GROUPING_TAGS ne ""} {require_file $GROUPING_TAGS; source $GROUPING_TAGS}
if {$SITE_EXTRA_SETUP ne ""} {require_file $SITE_EXTRA_SETUP; source $SITE_EXTRA_SETUP}
report_memory_instances
check_design_rules

# Exact import bypasses automatic specification creation in this fresh session.
if {$MANUAL_DFT_SPEC eq ""} {
    set spec [create_dft_specification]
} else {
    require_file $MANUAL_DFT_SPEC
    read_config_data $MANUAL_DFT_SPEC
    set spec [get_config_elements DftSpecification]
    require_config $spec
}
write_config_data [file join $OUT reports 00_initial.dft_spec] -wrappers $spec

if {$ALGO_MODE ne "preserve"} {
    foreach cid $CONTROLLERS {
        set ctl "${spec}/MemoryBist/Controller($cid)"
        require_config $ctl
        if {$ALGO_MODE eq "soft"} {
            ensure_wrapper "${ctl}/AlgorithmResourceOptions"
            set_config_value soft_instruction_count \
                -in_wrapper "${ctl}/AlgorithmResourceOptions" $SOFT_INSTRUCTIONS
            # The waveform operation set still has to exist in generated hardware.
            ensure_wrapper "${ctl}/AdvancedOptions"
            set_config_value extra_operation_sets \
                -in_wrapper "${ctl}/AdvancedOptions" $OPERATION_SET
        } else {
            ensure_wrapper "${ctl}/AdvancedOptions"
            if {$ALGO_MODE in {builtin_default uda_default}} {
                set_config_value algorithm -in_wrapper "${ctl}/AdvancedOptions" $ALGORITHM
                set_config_value operation_set -in_wrapper "${ctl}/AdvancedOptions" $OPERATION_SET
            } else {
                set_config_value extra_algorithms -in_wrapper "${ctl}/AdvancedOptions" $ALGORITHM
                set_config_value extra_operation_sets -in_wrapper "${ctl}/AdvancedOptions" $OPERATION_SET
            }
        }
    }
}
report_config_data "${spec}/MemoryBist" -show_unspecified
write_config_data [file join $OUT reports 01_final.dft_spec] -wrappers $spec
process_dft_specification -validate_only
if {$RUN_STAGE eq "plan"} {exit}

process_dft_specification
extract_icl
if {$RUN_STAGE eq "insert"} {exit}
if {$ALGO_MODE eq "soft"} {
    read_core_descriptions [file join $ROOT algorithms lab_march_cminus.tcd_mem_lib]
}
set pat_spec [create_patterns_specification]
write_config_data [file join $OUT reports 02_initial.pat_spec] -wrappers $pat_spec
if {$FULL_ADDRESS_TEST} {
    if {[llength $PATTERN_MBIST_SCOPES] == 0} {error "Explicit pattern MemoryBist scopes are required"}
    foreach relative $PATTERN_MBIST_SCOPES {
        set mb "${pat_spec}/$relative"
        require_config $mb
        set_config_value reduced_address_count -in_wrapper $mb off
    }
}
if {$ALGO_MODE ne "preserve"} {
    if {[llength $PATTERN_CONTROLLER_TARGETS] == 0} {
        error "Inspect 02_initial.pat_spec, set PATTERN_CONTROLLER_TARGETS, then rerun in a fresh work directory."
    }
    foreach relative $PATTERN_CONTROLLER_TARGETS {
        set pc "${pat_spec}/$relative"
        require_config $pc
        ensure_wrapper "${pc}/AdvancedOptions"
        set_config_value apply_algorithm -in_wrapper "${pc}/AdvancedOptions" $ALGORITHM
        set_config_value apply_operation_set -in_wrapper "${pc}/AdvancedOptions" $OPERATION_SET
    }
}
write_config_data [file join $OUT reports 03_final.pat_spec] -wrappers $pat_spec
report_config_data $pat_spec
process_patterns_specification
if {$RUN_STAGE eq "patterns"} {exit}

if {[llength $SIM_VERILOG_FILES] == 0} {error "Provide simulation models before simulation"}
set cmd [list set_simulation_library_sources]
foreach f $SIM_VERILOG_FILES {require_file $f; lappend cmd -v $f}
{*}$cmd
if {$SITE_SIM_SETUP ne ""} {require_file $SITE_SIM_SETUP; source $SITE_SIM_SETUP}
run_testbench_simulations
check_testbench_simulations
exit
```


运行入口：

```bash
cp scripts/site_setup.tcl scripts/site_local.tcl
# 编辑 site_local.tcl：填写真实 RTL、TCD、Tessent 库和现场配置。
MBIST_WORK="$PWD/work/baseline_01" tessent -shell -dofile scripts/run_mbist.tcl
```

脚本只对 `PATTERN_MBIST_SCOPES` 明确列出的 MemoryBist 运行设置全地址范围；它不会保证其他未列出的图形也被修改。对于生产测试或完整地址回归，应检查每一个相关 TestStep 的实际值。

此脚本提供明确的工程输入入口。填写真实 RTL、Memory TCD、单元库、测试访问设置与仿真模型后，在目标 Tessent 环境逐阶段执行。

## 4. 按状态理解生成流程

现场的 `SITE_SIM_SETUP` 若还要设置仿真库来源，应组织完整来源列表后一次提交。主脚本先把 `SIM_VERILOG_FILES` 中全部文件加入命令列表，再调用一次 `set_simulation_library_sources`。

### 4.1 每一步应满足的输入条件

`create_dft_specification` 根据已识别设计、库、时钟和规划设置建立硬件配置。修改配置后，`process_dft_specification -validate_only` 检查其合法性；正式处理再生成和连接测试逻辑。`create_patterns_specification` 处理的是已经存在的测试结构，配置一次测试如何装载、启动和检查。[^MB03_MANUAL]

| 状态 | 应满足的条件 | 下一步产生的主要结果 |
|---|---|---|
| 设计已读取 | 当前顶层、宏与库绑定正确 | 目标实例及设计检查报告 |
| 设计检查通过 | 时钟、测试要求和访问安排完整 | 初始 DftSpecification |
| 硬件配置确定 | 实例分组、算法及资源设置已经保存 | 配置合法性结果 |
| 测试逻辑已插入 | 生成日志完成，修改后的设计可加载 | 插入 RTL、测试数据库与访问描述 |
| 测试图形配置确定 | 使用实际控制器路径，算法在硬件能力内 | 测试图形和仿真平台 |
| 测试平台已运行 | 宏与标准单元模型完整 | 仿真结果及失败信息 |

这个顺序使输入错误尽早出现。例如，接口时钟没有定义时，应在设计检查阶段修正；算法需要额外微程序资源时，应在硬件生成之前配置。已经插入硬件后更改规划参数，应重新从相同原始设计启动一次生成。

### 4.2 四份配置文件怎样共同使用

配套主脚本保存以下文件，路径相对于该次 `MBIST_WORK`：

| 文件 | 内容 | 阅读时的具体问题 |
|---|---|---|
| `reports/00_initial.dft_spec` | 自动生成或完整导入后的硬件配置 | 目标宏归属于哪些 Controller/Step？ |
| `reports/01_final.dft_spec` | 本次算法与资源选择后的硬件配置 | 默认、附加、软资源设置是否符合请求？ |
| `reports/02_initial.pat_spec` | 初始测试图形配置 | 真实控制器实例路径和测试阶段是什么？ |
| `reports/03_final.pat_spec` | 本次执行选择后的图形配置 | 实际算法、OperationSet 和地址范围是什么？ |

例如，第一份配置显示 `Controller(c1)` 包含 `u_mem0` 与 `u_mem1`，最终配置中加入 `LabMarchCMinus`。接着应在 Patterns 的实际控制器对象中看到 `apply_algorithm` 选择该算法，并在仿真轨迹中看到对应六阶段。单独检查四份文件中的任意一份，都只能回答其中一个阶段的问题。

### 4.3 默认、请求和实际结果分别保存

工具默认值、用户设置和工具生成结果有不同用途。默认值用于了解没有显式设置时的行为；请求记录用于说明本次目标；生成结果用于后续仿真、综合和测试。报告时把三者并列，尤其要记录自动分组后实际形成的控制器数和步骤数。

假设请求 `max_memories_per_step=4`，一个控制器最后得到三个 Step，成员数分别为 3、2、1。这个结果符合数量上限，具体划分还可能受功率和其他相容规则限制。若请求的某个算法未进入实际运行配置，应检查硬件算法资源、Patterns 选择对象和 `ALGO_MODE`，再生成图形。

## 5. 工程运行的两个完整入口

### 5.1 自动规划入口

先填写现场文件，将 `MANUAL_DFT_SPEC` 留空，使用 `RUN_STAGE plan`。检查实例、时钟、分组和硬件配置，再选择后续阶段。每次使用独立工作目录，可以同时保存不同功率限制或算法配置的结果。

```bash
cp scripts/site_setup.tcl scripts/site_local.tcl
# 填写 site_local.tcl 中的真实工程输入和 RUN_STAGE。
MBIST_WORK=work/default_plan tessent -shell -dofile scripts/run_mbist.tcl
```

在实际环境中，先通过 `scripts/inspect_environment.tcl` 查看本机支持的命令和配置语法。现场文件中的 Tcl 列表应使用正常列表写法，路径包含空格时用花括号或正确的 Tcl 列表构造方法保存。

### 5.2 完整配置导入入口

外部编辑完成后，将 `MANUAL_DFT_SPEC` 指向同设计导出的完整配置。主脚本在重新读取相同 RTL、库和时钟后，读取该配置并执行合法性检查。此入口直接保留被导入的分组结构。

导入前后比较目标实例集合，检查每个 MemoryInterface 的内容、控制器所属时钟、修复选项及算法资源。先使用 `RUN_STAGE plan` 产生可阅读结果；随后设置所需生成阶段，在新的工作目录执行。第 07 章给出了成员清单的精确改写实验。

## 6. 本章练习与答案

**练习 1。** 配置中已经存在两个硬编码算法，为什么一次生成的图形仍可能只运行一个？

**答案。** DftSpecification 定义硬件可执行的能力，Patterns 定义本次运行选择。检查实际 `apply_algorithm`，并在需要时配置相应测试阶段。

**练习 2。** `process_dft_specification -validate_only` 通过后，下一份应检查的硬件结果是什么？

**答案。** 正式执行 `process_dft_specification` 后的生成日志、修改后的设计和测试数据库。随后检查访问描述及测试平台。配置合法性检查本身不产生完整硬件执行结果。


## 参考资料

[^MB03_MANUAL]: SIEMENS EDA. *Tessent MemoryBIST User’s Manual: For Use With Tessent Shell*. Software Version 2025.1, Revision 36, 2025. 第2章，页31–58；第3章，页87–110；附录B配置语法。原厂文档公开副本：[全文与目录](https://www.scribd.com/document/917659691/tshell-mbist-user-1)。安装版本的完整语法通过 `help` 与 `report_config_syntax` 核对。

---

[大手册总目录](../../README.md) · [MBIST 导读](README.md) · [上一篇：工程输入与存储器识别](02_工程输入与存储器识别.md) · [下一篇：March算法与硬编码UDA](04_March算法与硬编码UDA.md)
