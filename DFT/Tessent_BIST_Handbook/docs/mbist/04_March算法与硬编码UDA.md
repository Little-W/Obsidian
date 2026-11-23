---
title: "MBIST 04 March算法与硬编码UDA"
reference_version: "Tessent MemoryBIST 2025.1, Revision 36"
updated: 2026-11-20
---

# MBIST 04 March算法与硬编码UDA

[大手册总目录](../../README.md) · [MBIST 导读](README.md) · [上一篇：DftSpecification与最小插入流程](03_DftSpecification与最小插入流程.md) · [下一篇：软可编程算法与OperationSet](05_软可编程算法与OperationSet.md)

把 March 的故障激励、逐地址操作与 Tessent 硬编码 UDA 表达联系起来。

| 本章工作 | 内容 |
|---|---|
| 输入 | 库算法要求、算法文件、已验证的 OperationSet |
| 输出 | 六元素操作轨迹、UDA 配置、硬件算法能力与运行选择 |
| 配套文件 | [MBIST 实验目录](../../labs/mbist_tessent/README.md) |

本章命令以 `labs/mbist_tessent/` 为当前目录。Tessent 配置与 Tcl 接口采用 2025.1 Revision 36。

## 1. 选择内置 March 算法

### 1.1 从库默认值开始

Siemens 从存储器库定义取得默认算法。对于有正式测试描述的工艺宏，先保留供应商提供的算法与操作集合，再根据目标故障增加对比实验。下面先解释本章使用的两种内置算法，再查询和修改配置。[^MB04_PROGRAM]

#### SMarchCHKB：结合物理棋盘格与 March 遍历

存储单元的错误可能与邻近单元所保存的值有关，因此除了全零、全一背景，还需要有意建立相邻单元取相反值的背景。`SMarchCHKB` 将这一需求纳入内置测试：2025.1 手册表 49 包含首地址读写检查、棋盘格及反相棋盘格阶段，以及均匀背景下的正反方向 March 操作。其基本故障目标包括固定值、翻转、地址译码和耦合故障；具体检测项目见表 44。棋盘格阶段还可配合明确安排的等待时间检查数据保持。[^MB04_LIBRARY]

**激励与观察例子。** 设一个教学阵列的物理位置为两行两列，棋盘格数据定义为 $d(r,c)=(r+c)\bmod2$：

| 物理行 | 第 0 列 | 第 1 列 |
|---|---:|---:|
| 0 | 0 | 1 |
| 1 | 1 | 0 |

令 A 为 `(0,0)`，B 为 `(0,1)`。假设 A 保存 0 时会把 B 强制为 0，这是一种状态耦合故障。写完上表背景后，A 的 0 激励故障，B 的期望值为 1，随后读取 B 得到 0，形成不匹配。将整个背景反相，又能建立 A=1、B=0，检查相反状态条件。背景的作用是准备触发状态，读操作负责观察其影响。

对实际字组织 SRAM，物理相邻单元与逻辑数据 bit 的排列需要由 TCD 映射；手册的 `BitGrouping` 项说明接口如何形成连续的物理棋盘格。工程中先核对映射，再按附录 C 表 49 检查完整阶段和对应操作集合。[^MB04_LIBRARY]

#### LVMarchCMinus：经典 March C− 的可加载实现

需要在有限指令资源中运行固定次数的正反方向读写时，可以使用 `LVMarchCMinus`。手册明确将它定义为执行 March C− 的库算法，采用全零初始数据 D 和快行计数；六个算法阶段通过三条 Instruction 与 `RepeatLoopA` 组织，软编程资源要求至少三个指令位置，操作集合需要提供或映射 `Write`、`ReadModifyWrite`、`Read`。[^MB04_LIBRARY]

它的算法级目标按第 2.2 节的经典故障模型理解：固定值和翻转故障需要相反背景的读写，地址译码及耦合故障还需要正确的地址次序。比如某单元能够写 0，却无法完成 0→1 翻转，初始化后写 1，再读并期望 1，就会观察到残留的 0。第 4 节给出这类故障在完整算法中的具体访问索引。

查询定义时使用附录 C 的 `LVMarchCMinus Algorithm`，印刷页 662–666，重点查看表 56、图 145 和 `Usage Conditions`。库版本使用循环压缩指令，本章的 `LabMarchCMinus` 则把六个阶段展开为六条指令，便于逐阶段学习；两者的指令资源按各自定义检查。[^MB04_LIBRARY]

```tcl
report_config_data ${spec}/MemoryBist/Controller(c1)/AdvancedOptions \
    -show_unspecified
```

报告中的 `algorithm : from_library` 或 `operation_set : from_library` 表示采用库定义。继续检查目标 Memory TCD、工具解析结果和最终生成报告，取得实际算法与集合名称。

### 1.2 默认算法覆盖

下面假设当前控制器的全部接口已确认支持 `SMarchCHKB` 与 `SyncWR`，用这组名称展示默认算法的配置位置。

```tcl
set ctl "${spec}/MemoryBist/Controller(c1)"
set_config_value algorithm \
    -in_wrapper "${ctl}/AdvancedOptions" SMarchCHKB
set_config_value operation_set \
    -in_wrapper "${ctl}/AdvancedOptions" SyncWR
process_dft_specification -validate_only
```

如果 AdvancedOptions 尚未成为显式 wrapper，可先通过 `get_config_elements` 检查，再用 `add_config_element` 建立；[DftSpecification与最小插入流程](03_DftSpecification与最小插入流程.md)脚本已经封装这一步。

**名称应精确。** 论文中的数学名称“March C−”、工具库中实际名称如 `LVMarchCMinus`、以及用户定义的 `LabMarchCMinus`，处于不同层次。`algorithm` 属性应填写工具库或已加载 UDA 中的实际名称。内置算法的详细故障目标、适用接口与数据背景，应根据同版本算法说明及宏供应商要求确认。[^MB04_MANUAL]

### 1.3 保留默认算法并加入额外算法

```tcl
set_config_value extra_algorithms \
    -in_wrapper "${ctl}/AdvancedOptions" LVMarchCMinus
```

这里也需要确认新增算法使用的 OperationSet 已由硬件支持；需要额外集合时设置 `extra_operation_sets`，并保留宏所需的默认集合。附加算法扩展硬件可执行的能力集合，运行时仍需在 Patterns 中选择所需算法。[^MB04_MANUAL]

选择替换还是附加，取决于测试计划。如果是对比两个算法，通常保留已验证的默认测试，再增加实验算法，分别生成运行图形。比较面积时，记录每个控制器所包含的完整算法集合及相应资源，解释配置变化带来的差异。

### 1.4 Patterns 中明确选择实际执行算法

```tcl
set pat_spec [create_patterns_specification]
report_config_data $pat_spec

# 从本次实际配置报告取得目标对象路径。
set pc "${pat_spec}/Patterns(MemoryBist_P1)/TestStep(run_time_prog)/MemoryBist/Controller(mbist_lab_rtl_tessent_mbist_c1_controller_inst)"
set_config_value apply_algorithm \
    -in_wrapper "${pc}/AdvancedOptions" LVMarchCMinus
# 只有已经确认正确的集合名称才填写：
set_config_value apply_operation_set \
    -in_wrapper "${pc}/AdvancedOptions" SyncWR

process_patterns_specification
```

从本次生成配置中取得精确对象路径，再设置目标控制器。DFT 配置标识 `c1` 与 Patterns 中的生成实例名分别用于各自配置树；实际名称由设计层次、design identifier、共享总线和工具版本等因素确定。

### 1.5 算法变化后的重新分组

同一个 Step 的接口需要在算法、操作和数据返回条件上相容。将原本共享步骤的某个宏改成不同算法，可能导致重新拆分；强行把不相容接口继续留在同一步骤中，会违反步骤相容条件。

建议先形成“每个宏需要执行的算法集合”，再确定硬件与分组。对于只适用于部分存储器的实验算法，明确限定控制器或步骤，不默认让所有宏执行同一个 UDA。

---

## 2. 自定义 March 算法的三层表达

### 2.1 数学操作、微程序与端口时序

![图 4 自定义算法从操作到引脚](../../assets/mbist/04_algorithm_layers.svg)

数学层写出访问次序，例如递增地址执行 `r0,w1`。Algorithm 层把方向、数据选择和结束条件组织成微程序。OperationSet 层定义一次 Read、Write 或 ReadModifyWrite 如何展开到测试时钟周期。Memory TCD 再将这些抽象控制与真实宏的端口及响应时序对应起来。[^MB04_MANUAL]

因此，有两种完全不同的“自定义”：一种只改变 March 顺序，仍使用已有正确的 OperationSet；另一种连宏的读写时序都需要新增定义。第一种通常更适合作为初次 UDA 开发任务。第二种需要专门的宏模型和端口时序验证。

### 2.2 教学用 March C−

随着 SRAM 容量增大，测试需要在有限时间内建立必要状态并读出故障效应。March C− 用固定次数的地址遍历把基本访问数控制为 $10N$。van de Goor 的经典论文 *Using march tests to test SRAMs* 在 1993 年系统列出该测试及其检测论证，公式 (2) 给出六元素形式；本章采用这一经典来源说明算法原理。[^MB04_GOOR1993]

在论文的位组织存储器和相应故障假设下，目标包括地址译码故障 AF、固定值故障 SAF、翻转故障 TF、未链接的反相耦合故障 CFin 与幂等耦合故障 CFid，以及状态耦合故障 CFst。地址译码分析采用读写行为一致、译码故障不引入时序状态的模型；未链接耦合分析按其激励和观察关系推导。[^MB04_GOOR1993]

本教材实际运行的参考模型枚举 `sa0`、`sa1`、`tf01`、`tf10` 四类单比特故障，16×8 实验共检查 512 个故障位置实例。地址译码和耦合故障在本章按明确的教学模型解释激励与观察；需要覆盖它们的工程实验时，再加入对应的故障注入模型。

固定为零或为一的单元需要通过相反背景读出来；0→1 或 1→0 翻转失败需要先建立起始值，执行目标写入，再读取目标值。正反方向遍历则改变施扰地址与受扰地址的先后次序，使错误有机会在被后续写入覆盖前读出。

例如，对 0→1 失败，先写 0，再写 1，后续读 1 就能观察仍为 0 的错误。对不同地址之间的影响，还要安排施扰操作和受扰地址读取的先后关系；反向遍历改变这两者的相对顺序。具体耦合或动态故障的测试需要继续写出其激励条件，按相同方法逐项检查。

因此，本例首先写入零背景，随后采用读后写的元素交替改变背景，在最后增加一次完整读回。完整序列为：

$$
\{\uparrow(w0);\uparrow(r0,w1);\uparrow(r1,w0);\downarrow(r0,w1);\downarrow(r1,w0);\downarrow(r0)\}.
$$

这里的 N 表示被访问的有效字地址数。按每地址抽象读写操作计数，操作总数为：

$$
N_{\mathrm{op}}=(1+2+2+2+2+1)N=10N.
$$

这六次遍历分别承担初始化、两次上升方向的读后写、两次下降方向的读后写和最终读回。以 $N=1024$ 为例，总数为 10240 次基本访问；地址数增加到 2048 时，总数为 20480 次。这个线性增长关系说明 $10N$ 的设计目的：用有限的背景和顺序组合覆盖指定故障模型，使测试成本随容量按比例增长。

如果一次读写需要多个测试时钟周期，或者存在比较流水、地址边界、图形装载和诊断开销，实际周期数应加入这些操作展开和控制开销。对多端口测试还要说明操作数是按端口、地址还是联合操作计数。

| 元素 | 地址方向 | 每个地址上的动作 | 完成后的理想数据 |
|---|---|---|---|
| M0 | 递增 | 写 0 | 全部为 0 |
| M1 | 递增 | 读 0，再写 1 | 全部为 1 |
| M2 | 递增 | 读 1，再写 0 | 全部为 0 |
| M3 | 递减 | 读 0，再写 1 | 全部为 1 |
| M4 | 递减 | 读 1，再写 0 | 全部为 0 |
| M5 | 递减 | 读 0 | 保持全 0 |

![图 5 四地址 March C− 的访问次序](../../assets/mbist/05_march_trace.svg)

图中 `r0,w1` 在同一个地址完成后再改变地址，形成读后立即写的局部操作关系。检查轨迹时同时比较地址顺序和每地址操作顺序。

**两个地址相关的例子。** 取四个一位地址 0、1、2、3，初始化后均为 0。在上升元素 M1 中，地址 1 的 `w1` 发生在地址 3 的 `r0` 之前，因此可以检查下面两种独立故障模型：

| 故障模型 | 地址 1 的写操作造成的结果 | 地址 3 的后续观察 |
|---|---|---|
| 地址 1 和 3 错误地选中同一物理单元 | 向地址 1 写 1 后，地址 3 也访问该值 | 期望 0，实际读到 1 |
| 地址 1 的 0→1 翻转使地址 3 的值反相 | 地址 3 从已知的 0 变为 1 | 在写地址 3 前读到错误的 1 |

第一行采用读写映射一致的地址别名模型，第二行采用单个未链接反相耦合模型。它们都利用已知初始背景、特定施扰操作和及时读取完成检测。原论文进一步对地址相对次序和其他极性给出一般性论证。[^MB04_GOOR1993]

### 2.3 本例 UDA 的前提

本例采用行优先计数，存在有效的 x1 与 y1 地址段，使用经过验证的 `SyncWR` 集合，没有额外 Bank 维度。x1、y1 是 Tessent 地址发生器的段名，其范围与真实地址位关系来自存储器描述。

对于无列地址、包含多个 Bank、地址段被拆成 x0/x1/y0/y1、存在非普通地址转换或特殊数据背景的宏，需要重新设计初始化与结束条件。面向多端口同时访问故障时，还应增加对应端口组合和观察操作。

### 2.4 完整 Algorithm 配置

下面的文件作为可检查的教学 UDA。它按已核对的配置语法组织六个元素，使用自己的算法名与指令名；算法级参考轨迹由配套程序检查，Memory TCD 与宏模型由工程输入提供，Tessent 编译及宏级仿真按本章流程执行。

```text
// Teaching UDA: row-first traversal with nonempty x1/y1 segments, no banks.
// Requires an already validated compatible SyncWR operation set and memory TCD.
MemoryOperationsSpecification {
  Algorithm(LabMarchCMinus) {
    TestRegisterSetup {
      operation_set_select : SyncWR;
      AddressGenerator {
        AddressRegisterA {
          y1_carry_in : x1_carry_out;
          x1_carry_in : none;
        }
      }
      DataGenerator {
        load_write_data : all_zero;
        load_expect_data : all_zero;
      }
    }
    MicroProgram {
      Instruction(UP_INIT) {
        operation_select : Write;
        AddressCommands {
          x1_address : increment;
          y1_address : increment;
        }
        DataCommands {
          write_data : data_reg;
        }
        NextConditions {
          x1_end_count : on;
          y1_end_count : on;
        }
      }
      Instruction(UP_FLIP) {
        operation_select : ReadModifyWrite;
        AddressCommands {
          x1_address : increment;
          y1_address : increment;
        }
        DataCommands {
          write_data : inverse_data_reg;
          expect_data : data_reg;
        }
        NextConditions {
          x1_end_count : on;
          y1_end_count : on;
        }
      }
      Instruction(UP_RESTORE) {
        operation_select : ReadModifyWrite;
        AddressCommands {
          x1_address : increment;
          y1_address : increment;
          inhibit_last_address_count : on;
        }
        DataCommands {
          write_data : data_reg;
          expect_data : inverse_data_reg;
        }
        NextConditions {
          x1_end_count : on;
          y1_end_count : on;
        }
      }
      Instruction(DOWN_FLIP) {
        operation_select : ReadModifyWrite;
        AddressCommands {
          x1_address : decrement;
          y1_address : decrement;
        }
        DataCommands {
          write_data : inverse_data_reg;
          expect_data : data_reg;
        }
        NextConditions {
          x1_end_count : on;
          y1_end_count : on;
        }
      }
      Instruction(DOWN_RESTORE) {
        operation_select : ReadModifyWrite;
        AddressCommands {
          x1_address : decrement;
          y1_address : decrement;
        }
        DataCommands {
          write_data : data_reg;
          expect_data : inverse_data_reg;
        }
        NextConditions {
          x1_end_count : on;
          y1_end_count : on;
        }
      }
      Instruction(DOWN_VERIFY) {
        operation_select : Read;
        AddressCommands {
          x1_address : decrement;
          y1_address : decrement;
        }
        DataCommands {
          expect_data : data_reg;
        }
        NextConditions {
          x1_end_count : on;
          y1_end_count : on;
        }
      }
    }
  }
}
```


### 2.5 逐项理解关键字段

`operation_set_select` 指定初始化时选择的操作集合。`y1_carry_in : x1_carry_out` 让 x1 的计数结束参与 y1 的推进，形成行优先访问。`load_write_data` 和 `load_expect_data` 给数据寄存器装入背景；后续指令通过 `data_reg` 与 `inverse_data_reg` 选择背景或反相背景。

`operation_select : ReadModifyWrite` 在这里先执行读取和比较，再写入指定背景。本例的写入值由预定数据配置产生，读值用于比较和诊断。

`NextConditions` 表示何时离开当前指令。在本例的递增阶段，需要两个有效地址段均到达终点；递减阶段则依据递减方向判断低端边界。没有覆盖到的 Bank 或地址段，不会因为写了 `x1_end_count` 就自动得到遍历。

### 2.6 地址方向切换与最后一次计数

Tessent 的该类地址操作采用先完成当前访问、再更新计数器的方式。M2 完成最高地址的 `r1,w0` 后，下一条 M3 应当从最高地址递减。如果仍然执行通常的末次回绕，就可能先回到最低地址，破坏预期的边界和访问顺序。[^MB04_MANUAL]

```text
M2 最后一次访问：最高地址，读 1、写 0
正确边界：停在最高地址 → M3 从最高地址开始递减
错误风险：回绕到最低地址 → M3 的起始位置和结束条件不再符合原计划
```

本例只在 M2 的 AddressCommands 中设置：

```text
inhibit_last_address_count : on;
```

因为 M2→M3 改变方向；其他相邻同方向阶段依靠通常的回绕进入下一轮。调试时同时观察指令号、行列计数器、宏地址、访问使能和数据，不只看最终 `done`。`done` 变为有效并不证明所有地址都按正确次序执行。

### 2.7 从故障条件评估自定义算法

新增一条读写操作，需要说明故障行为、所需初始状态、触发操作和观察读取。先用无故障模型检查正常行为，再对明确的耦合或动态故障模型逐项构造激励和观察过程。

本例只用全零和全一背景。面向字内不同 bit 的关系、物理相邻关系、列交错或多端口扰动时，还需要额外背景与访问组织。工艺厂认可的算法也可能包含保持测试、读扰动测试等内容；替换算法前，逐项检查目标故障所需的背景、操作和等待条件。

---

## 3. 硬编码自定义算法

### 3.1 在生成硬件之前读取 UDA

```tcl
set_context dft -rtl
# 此处读取单元库、宏描述和设计。
read_core_descriptions ./algorithms/lab_march_cminus.tcd_mem_lib
# 完成设计与时钟设置后：
check_design_rules
set spec [create_dft_specification]
```

本教材采用原厂 UDA 流程中的 `read_core_descriptions` 入口。工程统一使用与当前配置式算法文件对应的读取方式，每个算法名在一次会话中对应一份明确的定义。[^MB04_MANUAL]

### 3.2 保留默认算法并增加 UDA

```tcl
set ctl "${spec}/MemoryBist/Controller(c1)"
set_config_value extra_algorithms \
    -in_wrapper "${ctl}/AdvancedOptions" LabMarchCMinus
set_config_value extra_operation_sets \
    -in_wrapper "${ctl}/AdvancedOptions" SyncWR
process_dft_specification -validate_only
process_dft_specification
extract_icl
```

上述设置是替换属性值的写法。若控制器已经存在其他附加算法或集合，先读取当前值，再按同版本属性格式合并，或重新生成统一配置。多值表达采用本机报告显示的配置语法。

### 3.3 把 UDA 作为默认算法

```tcl
set_config_value algorithm \
    -in_wrapper "${ctl}/AdvancedOptions" LabMarchCMinus
set_config_value operation_set \
    -in_wrapper "${ctl}/AdvancedOptions" SyncWR
```

此时默认行为发生改变。应记录对哪些存储器生效、为什么允许替换供应商算法，以及测试计划中是否仍保留原有必需测试。对于含多种宏的控制器，尤其要重新校验每个 MemoryInterface 的兼容性。

### 3.4 选择并运行已生成的 UDA

```tcl
set pat_spec [create_patterns_specification]
set mb "${pat_spec}/Patterns(MemoryBist_P1)/TestStep(run_time_prog)/MemoryBist"
set pc "${mb}/Controller(mbist_lab_rtl_tessent_mbist_c1_controller_inst)"
set_config_value reduced_address_count -in_wrapper $mb off
set_config_value apply_algorithm \
    -in_wrapper "${pc}/AdvancedOptions" LabMarchCMinus
set_config_value apply_operation_set \
    -in_wrapper "${pc}/AdvancedOptions" SyncWR
process_patterns_specification
run_testbench_simulations
check_testbench_simulations
```

在真实运行中先报告对象，再使用实际路径。比较默认算法与 UDA 时，为两个测试分别保存 Patterns 文件、运行日志和结果。

## 4. 完整数值实验：16×8 March C−

### 4.1 访问数量和阶段索引

运行下列命令得到无故障及四种单比特故障的参考轨迹。程序把每次字读取或字写入记为一次访问，索引从零开始。

```bash
python tools/march_reference.py --depth 16 --width 8 --out results/march
```

| 阶段 | 访问索引范围 | 地址次序 | 访问数 |
|---|---|---|---:|
| `UP_INIT` | 0–15 | 0 至 15 | 16 |
| `UP_FLIP` | 16–47 | 0 至 15，每地址读后写 | 32 |
| `UP_RESTORE` | 48–79 | 0 至 15，每地址读后写 | 32 |
| `DOWN_FLIP` | 80–111 | 15 至 0，每地址读后写 | 32 |
| `DOWN_RESTORE` | 112–143 | 15 至 0，每地址读后写 | 32 |
| `DOWN_VERIFY` | 144–159 | 15 至 0 | 16 |

因此共有 $16+32+32+32+32+16=160$ 次访问，访问索引从零开始。

配套的 [同步读 RTL 案例](../../labs/bist_reference/README.md) 执行同一套六元素算法，最后一遍按地址递减读取。其存储器在读命令时钟沿之后返回数据，控制器在单独的比较周期检查结果。因此 80 次写各占 1 个周期，80 次读各包含 1 个请求周期和 1 个比较周期，总执行周期为 $80+80\times2=240$。这里的 160 统计基本访问数量，240 统计该 RTL 实现的执行周期；复位和启动握手时间单独计算。

对于地址 $a$，五个读取位置的访问索引为：

$$
16+2a,\quad48+2a,\quad80+2(15-a),\quad112+2(15-a),\quad144+(15-a).
$$

取 $a=8$，读取索引依次为 32、64、94、126、151。8 bit 的全零与全一背景分别为 `0x00` 和 `0xFF`。

### 4.2 两类故障的逐操作激励和观察

**固定为零故障。** 设地址 8 的 bit0 始终读出并保持为零。初始化 `w0` 符合当前状态，`UP_FLIP` 中的 `r0` 也通过。随后 `w1` 无法令该位成为 1。在 `UP_RESTORE` 的索引 64 处，期望 `0xFF`，实际为 `0xFE`，第一次检测失败。下降方向的 `DOWN_RESTORE` 再次检测到同一错误，因此总计两次不匹配。

**1→0 翻转故障。** 参考模型从零状态开始，地址 8 的 bit0 能从 0 写成 1，但写 0 时无法由 1 返回 0。`UP_FLIP` 将它成功写为 1，`UP_RESTORE` 的 `r1` 通过，之后的 `w0` 失败。下降方向的第一个 `r0` 在索引 94 处读到 `0x01`，形成首次不匹配；最终 `DOWN_VERIFY` 再次观察到 1，因此也有两次不匹配。

这两个过程分别说明了“写入后不符合目标状态”和“特定翻转失败”的激励条件。比较器保存预期背景，随后的写值仍由算法指定的数据配置产生。

### 4.3 程序实际结果

| 地址 8、bit0 的故障 | 不匹配次数 | 首次索引 | 首次期望值 | 首次读值 |
|---|---:|---:|---:|---:|
| `sa0`，固定为零 | 2 | 64 | FF | FE |
| `sa1`，固定为一 | 3 | 32 | 00 | 01 |
| `tf01`，0→1 失败 | 2 | 64 | FF | FE |
| `tf10`，1→0 失败 | 2 | 94 | 00 | 01 |

完整结果见 [March 结果文件](../../labs/mbist_tessent/results/march/summary.json)。自测还遍历 16 个地址、8 个 bit 和四种故障，共 $16\times8\times4=512$ 个故障位置实例，检查每一个都至少产生一次不匹配。检测次数不同体现了各读操作的状态和位置，可进一步用于理解诊断信息。

## 5. 从数据背景和地址顺序推导适用范围

### 5.1 为什么全零和全一能够检测上述故障

对固定为零的单元，需要写入并读取 1；对固定为一的单元，需要写入并读取 0。对翻转故障，需要先建立起始状态，再执行目标翻转，最后读取目标状态。本例在上升和下降方向都形成这种状态变化，因此适合用来学习单单元故障的完整激励与观察过程。

两个单元之间的耦合故障还涉及施扰单元和受扰单元的地址关系。某次施扰操作之后，受扰单元可能被错误改变；必须在下一次正确写入覆盖错误之前读它。增加反向遍历，能够改变两个地址谁先被操作、谁后被观察的关系。对具体耦合模型，逐对检查施扰操作、受扰单元背景和观察时机，并按明确的故障集合统计检出结果。

### 5.2 按字访问时还要检查字内状态组合

对 8 bit 字同时写 `00` 和 `FF`，所有 bit 同向变化。若目标故障要求相邻 bit 处于相反状态，应增加经过推导的数据背景，例如 `55` 与 `AA`，并根据宏的数据位物理映射判断哪些 bit 是相邻单元。每个新增背景都要说明需要激励的关系和对应读操作。

工程选用内置算法时，结合第 1.1 节的设计目的和目标故障，检查同版本附录 C 中的完整定义、操作集合和库适用条件。本章展开的 `LabMarchCMinus` 采用第 2.2 节给出的六元素序列；棋盘格背景按宏的物理映射形成。

### 5.3 操作之间的距离也属于测试条件

某些动态故障要求同一地址连续发生特定操作，某些保持故障要求等待达到规定时长，多端口故障要求指定的端口组合。对于这些目标，应先写出故障的触发状态、连续操作数、地址或端口关系，再设计新增元素及其 OperationSet。软程序可配置程度则由硬件预留资源决定，见第 05 章。

关于近年的可编程测试、测试时间优化及相关研究，参见大手册 [近期研究与方法扩展](../common/04_近期研究与方法扩展.md)。论文中的算法对象、故障集合和实验条件应与工程目标一并阅读。

## 6. UDA 从数学序列到引脚行为的检查表

| 层次 | 本例应得到的结果 | 具体检查方法 |
|---|---|---|
| 数学序列 | 六元素、160 次字访问 | 运行参考模型并检查阶段计数 |
| 微程序 | 六条指令，各自完成对应遍历 | 检查操作选择、数据反相与结束条件 |
| 地址段 | 有效 x1/y1 范围全部经过 | 记录首地址、末地址与方向切换 |
| OperationSet | 正确展开 Read、Write、ReadModifyWrite | 观察宏控制、数据和比较使能 |
| 比较结果 | 无故障通过，目标故障产生错误 | 将返回数据与对应期望和地址一起比较 |
| 测试结束 | 最后一个有效比较已处理 | 检查尾部流水及完成状态 |

例如 x1 范围 0 至 3、y1 范围 0 至 1，行优先上升遍历共八个地址。如果一个上升元素最后停在 `(3,1)`，紧接着的下降元素应从这个端点开始。启用 `inhibit_last_address_count` 的目的应结合相邻指令理解：在元素结束时保留所需端点，避免多做一次计数而改变下一元素的起点。

## 7. 本章练习与答案

**练习 1。** 同样六元素算法用于 32 个字地址，地址 10 在第二个有读操作的元素中，其读取索引是多少？

**答案。** 初始化占 32 次，第一个读写元素占 64 次，因此第二个读写元素起点为 96。地址 10 的读索引是 $96+2\times10=116$。

**练习 2。** 为什么 160 次参考访问不能直接等同于 160 个真实测试时钟周期？

**答案。** OperationSet 可能为一次读、写或读改写安排多个周期；另外还有地址边界、等待、流水及启动结束开销。实际周期应按操作展开后的时序统计。


## 参考资料

[^MB04_LIBRARY]: SIEMENS EDA. *Tessent MemoryBIST User’s Manual: For Use With Tessent Shell*. Software Version 2025.1, Revision 36, March 2025. 附录 C：表 44，印刷页 630–633，故障检测项目；`SMarchCHKB Algorithm`，页 639–640，表 49；`LVMarchCMinus Algorithm`，页 662–666，表 56、图 145及使用条件；另见附录 A 的 `BitGrouping` 属性。[原厂手册公开副本](https://www.scribd.com/document/917659691/tshell-mbist-user-1)。

[^MB04_GOOR1993]: VAN DE GOOR A J. Using march tests to test SRAMs[J]. *IEEE Design & Test of Computers*, 1993, 10(1): 8–14. DOI：[10.1109/54.199799](https://doi.org/10.1109/54.199799)。第 12 页公式 (2) 与 March C− 检测论证，第 9 页地址译码模型。全文见 [TU Delft 官方仓库](https://repository.tudelft.nl/record/uuid%3Afcfc792d-e8cf-4c0f-ab07-0c064f328eca)及[论文 PDF](https://repository.tudelft.nl/file/File_37b4c3dd-5fc6-40f9-8c41-1996d4c26761)。

[^MB04_MANUAL]: SIEMENS EDA. *Tessent MemoryBIST User’s Manual: For Use With Tessent Shell*. Software Version 2025.1, Revision 36, 2025. 第7章，页381–409；附录B Algorithm、MicroProgram、Instruction。原厂文档公开副本：[全文与目录](https://www.scribd.com/document/917659691/tshell-mbist-user-1)。安装版本的完整语法通过 `help` 与 `report_config_syntax` 核对。

[^MB04_PROGRAM]: WALUGEMBE J. *Diverse Ways To use Algorithms With Programmable Controllers in Tessent Memory BIST*. Siemens EDA Support Blogs, 2024-05-31. [官方文章](https://blogs.sw.siemens.com/eda-support/2024/05/31/diverse-ways-to-use-algorithms-with-programmable-controllers-in-tessent-memory-bist/)，默认、附加、硬编码与软可编程算法。

---

[大手册总目录](../../README.md) · [MBIST 导读](README.md) · [上一篇：DftSpecification与最小插入流程](03_DftSpecification与最小插入流程.md) · [下一篇：软可编程算法与OperationSet](05_软可编程算法与OperationSet.md)
