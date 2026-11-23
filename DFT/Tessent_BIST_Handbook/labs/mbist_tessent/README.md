# Tessent MemoryBIST 实验目录

本目录提供 March C− 操作参考模型、控制器内部的 Step 分组优化、导出配置的 Step 编辑器，以及 Tessent Shell 工程脚本。Python 工具使用标准库；Tcl 文本检查需要 `tclsh`。Tessent 插入实验需要工程提供的 RTL、Memory TCD、Tessent 单元库、仿真模型及相应软件环境。

教材入口：[工程输入与存储器识别](../../docs/mbist/02_工程输入与存储器识别.md)、[最小插入流程](../../docs/mbist/03_DftSpecification与最小插入流程.md)、[March 与硬编码 UDA](../../docs/mbist/04_March算法与硬编码UDA.md)、[软可编程算法与 OperationSet](../../docs/mbist/05_软可编程算法与OperationSet.md)、[控制器分组](../../docs/mbist/06_控制器分组与功率规划.md)、[外部优化与配置导入](../../docs/mbist/07_外部优化与精确配置导入.md)、[完整实验](../../docs/mbist/10_实验与问题定位.md)。

## 1. 一次运行全部本地检查

在当前目录执行：

```bash
python tools/run_local_checks.py
```

程序依次运行 March 参考模型、两种分组方法、配置编辑器、自测、正文数值核算和 Tcl 文本完整性检查。结果写入 `results/`，各命令日志和汇总写入 [checks/verification.json](checks/verification.json)。该汇总明确记录 `tessent_execution: not_run`，其检查范围为本地算法、配置结构和 Tcl 文本。

本次运行通过 30 个自测方法，其中包含 512 个单比特故障位置实例，以及 20 组与独立集合划分枚举器比较的精确优化案例。7 份 Tcl 文本通过 `info complete` 检查；另一个自测通过局部 Tcl 过程检查输出标签按字面值传递。

正文数值核算包含 25 个模型和 47 项数值检查。单独执行 `python tools/handbook_calculations.py` 可重新生成 [核算结果](checks/handbook_calculations.json)。

## 2. 文件与产物

| 输入或程序 | 作用 | 输出 |
|---|---|---|
| `tools/march_reference.py` | 生成 March C− 访问序列，运行固定值与翻转故障模型 | `results/march/trace.csv`、`summary.json` |
| `examples/memories.csv` | 记录实例、现有控制器、兼容类别、位置、功率与时间 | 分组优化输入 |
| `tools/grouping_demo.py` | 按功率、数量、几何范围和兼容条件划分 Step | `steps_plan.json`、`summary.json`、`controller_boundaries.tcl` |
| `examples/auto_synthetic.dft_spec` | 配置树编辑所用的教学输入 | 现有 Controller、MemoryInterface 和 IJTAG 对象 |
| `tools/config_steps.py` | 在已有 Controller 内重新组织 Step | 新 `.dft_spec` 和 `.audit.json` |
| `algorithms/lab_march_cminus.tcd_mem_lib` | 六指令教学 UDA | 供 Tessent 工程读取的算法描述 |
| `scripts/site_setup.tcl` | 工程变量模板 | 复制后填写为 `scripts/site_local.tcl` |
| `scripts/grouping_defaults.tcl` | 教学用自动规划参数 | 在创建 DftSpecification 之前设置 |
| `scripts/run_mbist.tcl` | 从设计加载到图形仿真的分阶段流程 | TSDB 与阶段配置报告 |
| `scripts/inspect_environment.tcl` | 查询当前 Tessent 环境的命令帮助和配置语法 | 工具会话输出 |
| `tools/handbook_calculations.py` | 核算十章的时间、功率、调度、修复和时序例子 | `checks/handbook_calculations.json` |
| `tools/check_tcl.tcl` | 检查指定文件的 Tcl 文本完整性 | 逐文件结果及退出状态 |

## 3. March C− 操作模型

```bash
python tools/march_reference.py --depth 16 --width 8 --out results/march
```

参考模型按照以下六个阶段遍历同一个数组：初始化、升序翻转、升序恢复、降序翻转、降序恢复、降序读取。阶段操作数分别为 `N、2N、2N、2N、2N、N`，因此总访问数为 `10N`。数据 1 对应整字全一，8 位字的值为 `0xFF`。

当前示例深度为 16、位宽为 8，输出 160 次访问。故障设置为地址 8、bit0，结果如下：

| 模型 | 不匹配次数 | 首次不匹配访问索引 | 阶段 | 期望值 / 实际值 |
|---|---:|---:|---|---|
| 无故障 | 0 | 无 | 无 | 无 |
| `sa0` | 2 | 64 | `UP_RESTORE` | 255 / 254 |
| `sa1` | 3 | 32 | `UP_FLIP` | 0 / 1 |
| `tf01` | 2 | 64 | `UP_RESTORE` | 255 / 254 |
| `tf10` | 2 | 94 | `DOWN_FLIP` | 0 / 1 |

访问索引从 0 开始。`sa0/sa1` 强制指定比特保持固定值；`tf01/tf10` 只阻止指定方向的转换。模型用于检查操作顺序、地址方向、期望数据和这四种故障的可观察性。宏的读延迟、字线时序、耦合故障及 UDA 微指令的周期执行由各自的工具模型检查。

深度允许 `1..100000`，位宽允许 `1..4096`。程序将访问序列保存在内存中，数据规模较大时应先估算 `10N` 条记录的存储需求。

## 4. 控制器内部 Step 分组

### 4.1 输入与约束

CSV 必须包含且仅包含以下列，列名不可重复：

```text
name,controller,clock,macro,operation_set,algorithm,x_um,y_um,power_mw,time_us
```

每个实例名唯一，标识符采用英文字母或下划线开头，后续可包含数字、下划线、斜杠、点、方括号和连字符。所有数值必须有限；功率和时间必须大于零。坐标采用同一物理坐标系，允许负坐标。

一个 Step 中所有实例必须具有相同的现有控制器、时钟、宏类型、OperationSet 和算法。本示例采用宏类型完全相同的兼容条件；实际工程的兼容判断来自 Memory TCD 和 Tessent 规划结果。

默认约束为：每个 Step 不超过 60 mW、不超过 4 个存储器、包围盒半周长不超过 200 μm。其中：

\[
\operatorname{HPWL}(S)=\max_{i\in S}x_i-\min_{i\in S}x_i
+\max_{i\in S}y_i-\min_{i\in S}y_i.
\]

### 4.2 两种优化方法

```bash
python tools/grouping_demo.py examples/memories.csv --method greedy --power 60 --count 4 --hpwl 200 --out results/greedy
python tools/grouping_demo.py examples/memories.csv --method exact --power 60 --count 4 --hpwl 200 --out results/exact
```

贪心算法按功率降序、时间降序和实例名排序。每次加入一个实例时，在所有可行已有 Step 中依次比较 HPWL 增量、剩余功率和 Step 索引，选择最小者；没有可行 Step 时创建新 Step。

精确算法先枚举每个控制器内部的可行非空子集，然后用带缓存的子集动态规划求解。递归中要求当前子集包含未分配集合的最低置位实例，以避免按不同 Step 顺序重复求解同一划分。目标按以下三项依次最小化：

\[
\left(\sum_{S}\max_{i\in S}t_i,\quad |\mathcal S|,\quad
\sum_S\operatorname{HPWL}(S)\right).
\]

第一项表示控制器各 Step 顺序执行、同一 Step 并行执行时的估计时间。精确求解限制为每个控制器 `1..16` 个实例；CSV 可以包含多个控制器，命令分别求解并汇总。

### 4.3 当前数据的结果

| 方法 | Step 分组 | 功率 | 控制器估计时间 | HPWL 总和 |
|---|---|---|---:|---:|
| 贪心 | `{0,2}`、`{1,3,4}`、`{5}` | 54、54、12 mW | 300 μs | 50 μm |
| 精确 | `{0,3,4}`、`{1,2,5}` | 60、60 mW | 200 μs | 90 μm |

表中数字表示 `u_mem` 的编号。六个实例的单独时间均为 100 μs，因此同一 Step 的估计时间为 100 μs。精确结果在此目标下减少一个 Step，时间减少约 33.3%，同时采用较大的几何分布。`chip_time_us` 保持 `null`，芯片级控制器并发安排需要另外提供总功率、时钟和资源约束。

`controller_boundaries.tcl` 输出的是现有控制器的分组标签。标签将不同组限制在不同规划范围内；具体 Step 划分由 JSON 方案和后续配置导入表达。

## 5. 导入精确 Step 方案

```bash
python tools/config_steps.py examples/auto_synthetic.dft_spec results/exact/steps_plan.json results/exact/exact_steps.dft_spec
```

编辑器把 `c1` 的原六个单实例 Step 改成 JSON 中的两个 Step。它保留 Controller 和 MemoryInterface 的原有内容，并在重写后比较每个 MemoryInterface 的词法单元序列。IJTAG 等其他配置对象保持原有文本。

输入方案要求每个被编辑 Controller 的原实例恰好出现一次，不允许空 Step、未知实例或跨控制器移动。重复 JSON 键、重复控制器、缺失实例及带额外 Step 属性的配置均会被拒绝。实例路径采用简单未引号或双引号形式；含转义命名的配置需使用支持该语法的工程解析器。

输出文件必须与输入配置不同。审计文件记录输入和输出 SHA-256、编辑的控制器以及离线检查状态。将实际工程导出的配置作为输入后，还应在加载相同设计和库的新 Tessent 会话中读取完整配置，并运行 `process_dft_specification -validate_only`。

## 6. Tessent 工程实验

### 6.1 准备工程变量

```bash
cp scripts/site_setup.tcl scripts/site_local.tcl
```

在 `site_local.tcl` 中填写：

- `TOP`、`DESIGN_LEVEL` 与设计 RTL 文件列表；
- Tessent 单元库、Memory TCD、仿真模型文件列表；
- 测试时钟 `{port period label}`，以及项目的复位、门控、测试模式设置；
- 可选的 UPF、DEF 和分组标签文件；
- 从真实配置报告取得的 Controller ID、Patterns MemoryBist 路径及 Controller 路径。

`SITE_EXTRA_SETUP` 用于加载工程已有的测试模式、复位、时钟门控和访问结构设置。`SITE_SIM_SETUP` 用于项目仿真器配置。默认 `RUN_STAGE=plan`、`ALGO_MODE=preserve`，适合先检查库默认算法与自动规划结果。

### 6.2 分阶段运行

```bash
MBIST_WORK=work/plan01 tessent -shell -dofile scripts/run_mbist.tcl
```

`MBIST_WORK` 为该次运行的独立工作目录。脚本发现目录中已有 TSDB 时会停止，以便各次设计与算法配置分别保存。

| `RUN_STAGE` | 完成内容 | 主要检查对象 |
|---|---|---|
| `plan` | 读取设计与库、识别存储器、DRC、创建或读入 DftSpecification、配置验证 | 实例清单、时钟标签、Controller／Step／MemoryInterface |
| `insert` | 在 `plan` 的工作上生成硬件并提取 ICL | TSDB、插入结构、访问网络 |
| `patterns` | 创建和处理 PatternsSpecification | 实际算法、OperationSet、地址范围 |
| `simulate` | 配置仿真库、运行并检查测试平台仿真 | 仿真结果与不匹配信息 |

每次运行从设计加载开始，按配置选定阶段完成。切换阶段前修改 `RUN_STAGE`，并使用新的工作目录。

`ALGO_MODE` 提供 `preserve`、`builtin_default`、`builtin_extra`、`uda_default`、`uda_extra`、`soft` 六种选择。硬编码 UDA 在创建 DftSpecification 之前读取；软可编程模式在硬件阶段设置 `SOFT_INSTRUCTIONS` 和需要的 OperationSet，随后在测试图形阶段读取算法并指定运行选择。`SyncWR` 必须由工程实际 Memory TCD 提供兼容的操作定义。

Patterns 的对象路径从 `reports/02_initial.pat_spec` 取得。`FULL_ADDRESS_TEST=1` 会在指定的 MemoryBist 配置范围内将 `reduced_address_count` 设置为 `off`；具体路径由 `PATTERN_MBIST_SCOPES` 提供。

### 6.3 阶段输出

| 文件 | 内容 |
|---|---|
| `reports/00_initial.dft_spec` | 初始自动规划或完整导入配置 |
| `reports/01_final.dft_spec` | 算法与资源设置后的插入配置 |
| `reports/02_initial.pat_spec` | 初始测试图形配置及真实对象路径 |
| `reports/03_final.pat_spec` | 地址范围与算法选择完成后的图形配置 |
| `tsdb/` | Tessent 生成的设计、测试和相关数据 |

`MANUAL_DFT_SPEC` 非空时，脚本读取完整导出配置，并跳过自动创建 DftSpecification。该输入应来自相同设计、库和约束，且保留访问网络与全部必要配置。

## 7. 检查与问题定位

单独运行自测：

```bash
python tools/selftest.py
```

单独检查 Tcl 文本完整性：

```bash
tclsh tools/check_tcl.tcl scripts/site_setup.tcl scripts/grouping_defaults.tcl scripts/inspect_environment.tcl scripts/run_mbist.tcl
```

`info complete` 检查字符串、花括号、命令替换等词法结构是否完整。Tessent 命令是否存在、配置字段是否适用及设计是否满足 DRC，需在相应 Tessent 会话中检查。

| 现象 | 首先检查 |
|---|---|
| CSV 被拒绝 | 表头、每行字段数、实例唯一性、有限数值和正功率／时间 |
| 单实例无法进入任何 Step | 该实例功率是否已超过限额 |
| 精确算法拒绝规模 | 单个控制器实例数量是否超过 16 |
| 编辑器拒绝配置 | Step 是否具有额外属性、方案是否完整、实例路径是否属于支持语法 |
| Tessent 未识别存储器 | RTL 实例与宏名称、TCD 模型、端口映射和库读取顺序 |
| 图形阶段找不到对象 | `02_initial.pat_spec` 中实际的 MemoryBist 与 Controller 路径 |
| 仿真发现地址或数据不匹配 | 把实际访问序列与 `trace.csv` 对照，再检查 OperationSet 的时序和比较使能 |

更完整的验证与故障定位过程见[实验与问题定位](../../docs/mbist/10_实验与问题定位.md)。
