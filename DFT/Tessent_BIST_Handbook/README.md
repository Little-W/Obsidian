# BIST 原理与 Tessent 实操手册

**MemoryBIST · LogicBIST · 原理推导 · 工程脚本 · 可运行案例**

本手册围绕存储器内建自测试与逻辑内建自测试编写。先介绍测试背景、硬件结构与工程环境，再分别展开 MBIST 和 LBIST 的算法、Tessent 配置、设计生成、故障分析、仿真和实现检查。研究资料检索截至 **2026 年 11 月 20 日**。

正文采用一章一个 Markdown 文件的组织方式，本文件提供总目录。各章包含相应的原理、公式、案例、脚本说明和参考资料，可分别阅读与编辑。浏览器阅读请打开 [阅读入口.html](阅读入口.html)，每个章节对应独立的离线 HTML 页面。

## 文件组织

| 位置             | 文件内容                                |
| -------------- | ----------------------------------- |
| `docs/common/` | 背景、实验环境、协同集成、近期研究和资料来源，共 5 个独立文件    |
| `docs/mbist/`  | 10 个 MBIST 章节文件及本部分的 `README.md` 目录 |
| `docs/lbist/`  | 8 个 LBIST 章节文件及本部分的 `README.md` 目录  |
| `html/`        | 各章节、目录和实验说明对应的独立 HTML 页面            |
| `assets/`      | SVG、PNG 和插图生成脚本                     |
| `labs/`        | Tcl、Python、SystemVerilog、案例输入和实验结果  |

按照下方目录打开对应 `.md` 文件即可编辑正文。章节之间通过相对路径连接；复制教材时保留目录结构，便可继续访问相关章节、插图和实验脚本。

## 学习目标

完成本书实验后，应能从故障激活和响应观察条件解释测试算法；计算 March 操作数、PRPG 状态、MISR 签名和测试时间；组织 Tessent 的项目输入与分阶段脚本；读取实际配置、故障报告和仿真结果；将 MBIST、LBIST 与系统模式、时钟、功率和物理实现连接起来。

## 第一部分：背景与实验准备

| 章节 | 内容 |
|---|---|
| [总论 01 背景与系统结构](docs/common/01_BIST背景与系统结构.md) | BIST 的需求、模块职责、故障检测条件、时间与功率计算 |
| [总论 02 工程环境与实验路线](docs/common/02_工程环境与实验路线.md) | Python、RTL、Tessent 三个实验层次，项目库和配置准备 |

## 第二部分：MBIST

| 章节                                                                           | 原理与实操重点                                |
| ---------------------------------------------------------------------------- | -------------------------------------- |
| [MBIST 01 背景与硬件结构](docs/mbist/01_MBIST背景与硬件结构.md)                            | BAP、Controller、MemoryInterface，时间和面积估算 |
| [MBIST 02 工程输入与存储器识别](docs/mbist/02_工程输入与存储器识别.md)                           | RTL、库、TCD、端口、容量、地址和读写时序                |
| [MBIST 03 DftSpecification与最小插入流程](docs/mbist/03_DftSpecification与最小插入流程.md) | 配置树、规则检查、最小完整流程与分阶段 Tcl                |
| [MBIST 04 March算法与硬编码UDA](docs/mbist/04_March算法与硬编码UDA.md)                   | 背景与故障目标、March C− 推导、地址轨迹、UDA 实现        |
| [MBIST 05 软可编程算法与OperationSet](docs/mbist/05_软可编程算法与OperationSet.md)         | 程序资源、装载时间、宏操作周期和比较时刻                   |
| [MBIST 06 控制器分组与功率规划](docs/mbist/06_控制器分组与功率规划.md)                           | 控制器与步骤、物理距离、功率约束和候选方案                  |
| [MBIST 07 外部优化与精确配置导入](docs/mbist/07_外部优化与精确配置导入.md)                         | 贪心、精确划分、JSON 方案与配置树编辑                  |
| [MBIST 08 IJTAG测试图形与BISR修复](docs/mbist/08_IJTAG测试图形与BISR修复.md)               | 图形、完整地址仿真、错误记录、冗余行列选择                  |
| [MBIST 09 综合时序与物理实现](docs/mbist/09_综合时序与物理实现.md)                             | 模式约束、读延迟、控制距离、测试功率与物理分析                |
| [MBIST 10 实验与问题定位](docs/mbist/10_实验与问题定位.md)                                 | 递进实验、具体报告、失败现象与检查步骤                    |

## 第三部分：LBIST

| 章节 | 原理与实操重点 |
|---|---|
| [LBIST 01 背景与结构](docs/lbist/01_LBIST背景与结构.md) | 扫描式 LBIST、PRPG、Phase Shifter、MISR、Hybrid |
| [LBIST 02 PRPG扫描移位与MISR计算](docs/lbist/02_PRPG扫描移位与MISR计算.md) | 完整 LFSR 状态表、线性种子求解、逐周期签名与别名 |
| [LBIST 03 故障覆盖未知值与功耗](docs/lbist/03_故障覆盖未知值与功耗.md) | 难测故障概率、测试点、X-bounding、屏蔽和翻转活动 |
| [LBIST 04 Tessent工程准备与规则检查](docs/lbist/04_Tessent工程准备与规则检查.md) | 库、设计标识、时钟和 DFT 信号、真实对象查询 |
| [LBIST 05 控制器与扫描结构插入](docs/lbist/05_LBIST控制器与扫描结构插入.md) | LogicBist/EDT/OCC 生成、外部综合、测试点与扫描连接 |
| [LBIST 06 故障仿真与测试点优化](docs/lbist/06_故障仿真与测试点优化.md) | 捕获过程、LBIST 故障源、覆盖率、OST 与低功率比较 |
| [LBIST 07 测试生成仿真与芯片运行](docs/lbist/07_测试生成仿真与芯片运行.md) | IJTAG 图形、PatDB、金标准签名、测试平台和运行状态 |
| [LBIST 08 综合实现与完整实验](docs/lbist/08_综合实现与完整实验.md) | 时序与功率、生成文件检查、完整项目步骤和练习 |

## 第四部分：联合设计与研究

| 章节 | 内容 |
|---|---|
| [总论 03 MBIST与LBIST协同集成](docs/common/03_MBIST与LBIST协同集成.md) | 设计数据库、综合、共享资源、存储器边界、系统控制 |
| [总论 04 近期研究与方法扩展](docs/common/04_近期研究与方法扩展.md) | 9 篇 2024—2026 原始研究，问题背景、方法与扩展实验 |
| [资料来源与工具版本](docs/common/90_资料来源与工具版本.md) | 原厂手册、接口版本、研究材料及验证范围 |

## 实验文件与运行入口

下面三个实验入口的 `cd labs/...` 命令均以手册根目录为当前目录。

### 1. 算法与 RTL 教学实验

进入 [labs/bist_reference](labs/bist_reference/README.md)。仅运行 Python 计算时：

```bash
cd labs/bist_reference
python3 run_examples.py --python-only
```

安装 Icarus Verilog 后，运行 Python 与 RTL 联合验证：

```bash
python3 run_examples.py
```

本例提供两条四位扫描链、八位 PRPG 与 MISR、32 次功能捕获，以及 16×8 同步读 SRAM 的 March C− 控制器。输出包含逐周期轨迹、故障字典、签名和真实 RTL 比较结果。

### 2. Tessent MemoryBIST 工程

进入 [labs/mbist_tessent](labs/mbist_tessent/README.md)，先运行计算、配置和 Tcl 检查：

```bash
cd labs/mbist_tessent
python3 tools/run_local_checks.py
```

然后按正文填写 `scripts/site_setup.tcl`，在 Tessent 中执行 `plan`、`insert`、`patterns` 和 `simulate`。自定义算法文件、宏分组示例和配置编辑程序均在该目录中。

### 3. Tessent LogicBIST 工程

进入 [labs/lbist_tessent](labs/lbist_tessent/README.md)，先运行本地检查：

```bash
cd labs/lbist_tessent
python3 tools/selftest.py
python3 tools/engineering_examples.py
BIST_STAGE=environment tclsh scripts/run_lbist.tcl
```

填写项目库、RTL、综合后网表和配置设置文件后，再在 Tessent 中执行 IP、扫描、故障仿真和 IJTAG 图形阶段。每一阶段有对应的检查入口，便于查看当前设计和对象。

## 已提供的代表性结果

| 实验 | 配置与结果 |
|---|---|
| 四位 LFSR | 非零种子 1，完整周期 15 |
| 四位 MISR | 响应 `(1,0),(0,1),(1,1),(0,0)`，状态 `0→1→6→9→1` |
| MISR 别名枚举 | 四周期、每周期两位，共 256 个响应差向量；15 个非零向量得到零签名差 |
| 主 LBIST | 种子 `0x01`，32 次捕获，164 个周期，最终签名 `0xE6` |
| LBIST 固定型故障 | 16 个位置、32 个故障，默认配置最终签名检测 32/32 |
| LBIST 响应屏蔽 | 屏蔽通道 1 后签名 `0x6C`，最终签名检测 24/32 |
| 同步读 MBIST | 16×8，160 次基本操作、80 个读比较周期，总计 240 个执行周期 |
| MBIST 故障注入 | SA0、SA1、TF01、TF10 遍历 128 位，共 512 项检测 |
| 存储器分组 | 六宏案例的贪心方案为 3 步、300 μs；精确方案为 2 步、200 μs |

完整运行参数和检查状态见 [验证汇总](checks/verification_summary.json) 与各实验目录的结果文件。本包中的商业工具脚本依据所引版本的原厂接口编写；实际 Tessent 插入、真实宏仿真和工艺实现需要项目输入与许可。Python、Tcl 和教学 RTL 的执行状态在对应结果中分别记录。

## 编辑与重新构建

修改 Markdown 后，执行 `tools/build_handbook.py` 生成离线页面。构建需要 Mistune 3.x、Node.js 与 `mathjax-full` 3.x；PNG 导出使用 `sharp`。已生成页面的阅读不依赖这些构建工具。

```bash
python3 tools/handbook_math.py
python3 tools/build_handbook.py
python3 tools/check_handbook.py
```

插图源文件和生成程序在 `assets/`；[插图索引.html](插图索引.html) 可集中查看全部图形。重新运行实验会按所选模式更新相应结果目录，Tessent 项目输出应使用自己的独立路径。
