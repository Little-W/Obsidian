---
title: "Tessent MemoryBIST 实操教程导读"
reference_version: "Tessent MemoryBIST 2025.1, Revision 36"
updated: 2026-11-20
---

# Tessent MemoryBIST 实操教程导读

[大手册总目录](../../README.md) · [近期研究与方法扩展](../common/04_近期研究与方法扩展.md) · [配套实验目录](../../labs/mbist_tessent/README.md)

本部分从 SRAM 测试原理开始，说明 Tessent 如何识别存储器、建立 DftSpecification、插入控制器和接口，再通过 IJTAG 运行算法、生成测试图形及执行验证。教程还包含软算法、分组优化、修复和物理实现，适合按章节完成一个工程，也可以按问题查阅。

## 1. 章节与学习成果

| 章节 | 学习内容 | 可以完成的工作与例子 |
|---|---|---|
| [01 MBIST背景与硬件结构](01_MBIST背景与硬件结构.md) | BAP、Controller、MemoryInterface、模式转换 | 计算 1024×32 宏的运行及访问时间，比较控制器共享面积 |
| [02 工程输入与存储器识别](02_工程输入与存储器识别.md) | RTL、TCD、库、宏模型、地址和时钟 | 建立实例清单，计算行列地址，检查写掩码和两周期读延迟 |
| [03 DftSpecification与最小插入流程](03_DftSpecification与最小插入流程.md) | 配置树、生成顺序、四份阶段配置、完整 Tcl | 使用自动规划或完整配置导入入口，执行 plan/insert/patterns/simulate |
| [04 March算法与硬编码UDA](04_March算法与硬编码UDA.md) | 故障激励、March C−、六指令 UDA、硬编码算法 | 推导 160 次访问及首错索引，检查 512 个故障位置实例 |
| [05 软可编程算法与OperationSet](05_软可编程算法与OperationSet.md) | 指令资源、装载、周期展开、保持和多端口 | 计算下载开销，检查读请求与返回，构造保持测试预算 |
| [06 控制器分组与功率规划](06_控制器分组与功率规划.md) | 相容性、功率限制、物理簇、芯片级调度 | 构造 220 μs 并行调度，解释混合行列尺寸的计数开销 |
| [07 外部优化与精确配置导入](07_外部优化与精确配置导入.md) | 贪心、子集动态规划、JSON 计划、配置编辑 | 运行三步与两步方案，核对时间、功率和 HPWL，并检查接口保存 |
| [08 IJTAG测试图形与BISR修复](08_IJTAG测试图形与BISR修复.md) | ICL、PDL、Patterns、诊断、BIRA、BISR | 计算访问时间，求解备用行列覆盖，估算上电和系统内测试时间 |
| [09 综合时序与物理实现](09_综合时序与物理实现.md) | 功能与测试模式、建立/保持、流水、物理反馈 | 核算时序余量，评估增加流水及共享控制器的面积速度变化 |
| [10 实验与问题定位](10_实验与问题定位.md) | 六项工程实验、实际本地结果、问题定位和 DFT Agent | 按首个差异检查故障，保存每个阶段的状态和产物 |

各章先说明工作对象和原理，再给出参数、公式、操作和结果检查。March C− 在给出序列之前解释故障目标和读写作用，后文逐步推导具体地址上的激励与观察过程。

## 2. 按目标选择阅读顺序

首次使用 Tessent MemoryBIST，可以依次学习第 01 至 03 章，先取得可靠的宏识别和库默认运行结果，再进入算法修改。需要自定义算法时，接着阅读第 04、05 章，把数学操作、微程序和宏时序分开检查。

研究分组优化，可以先完成第 02 章的输入表，再学习第 06、07 章，运行六个宏的具体例子。优化器的结果通过完整配置交给 Tessent，在生成和仿真后比较实际运行结果。

负责芯片集成、产品测试或系统内自测时，重点阅读第 08、09 章，同时保留第 03 章的配置和文件对应关系。IJTAG 访问、修复加载、宏运行和功能恢复各自有不同的时间与状态要求。

## 3. 一次运行全部本地实验

从大手册根目录进入实验目录：

```bash
cd labs/mbist_tessent
python tools/run_local_checks.py
```

程序使用 Python 标准库以及 `tclsh`，生成 March 访问轨迹、故障结果、贪心与精确分组、配置改写结果、正文数值和检查日志。本次已执行的结果包括：

| 检查 | 结果与范围 |
|---|---|
| 程序自测 | 30 个方法通过 |
| 单比特故障 | 16 地址×8 bit×4 种故障，共 512 个实例均可检测 |
| 精确优化核对 | 20 组小实例与独立集合划分枚举一致 |
| Tcl 检查 | 七份文本通过 `info complete`，标签字面值传递另有检查 |
| 正文数值 | 25 个模型、47 项数值检查通过 |

查看 [运行汇总](../../labs/mbist_tessent/checks/verification.json)、[正文计算结果](../../labs/mbist_tessent/checks/handbook_calculations.json) 和 [实验说明](../../labs/mbist_tessent/README.md) 可以取得完整输入、命令及输出。Tessent 工程运行状态在汇总中单独记录为 `not_run`。

## 4. Tessent 工程需要准备的输入

工程输入包括设计 RTL 或对应网表、Tessent 标准单元库、Memory TCD、SRAM 与标准单元仿真模型、时钟与测试访问设置。使用物理规划和电源感知测试时，再提供相应 DEF、UPF 及模式说明。可修复宏还需要修复资源、接口和非易失存储说明。

将 `scripts/site_setup.tcl` 复制为 `scripts/site_local.tcl`，按第 02、03 章填写实际文件和对象。主脚本根据 `RUN_STAGE` 完成规划、插入、图形或仿真阶段；每次运行使用独立的 `MBIST_WORK` 目录，保存配置、TSDB 与日志。

工具命令和配置树采用 *Tessent MemoryBIST User’s Manual* 2025.1 Revision 36 的流程。[^MB00_MANUAL] 原厂 2024 年文章用于说明算法编程方式，2025 年 ASP-DAC 教程用于补充结构与实现概念。[^MB00_PROGRAM][^MB00_ARCH] 2026 年 IJTAG 课程仅在第 08 章说明访问描述与图形转换概念，具体命令仍按本教材的 2025.1 版本检查。

## 5. 共同使用的术语和单位

| 名称 | 本部分含义 |
|---|---|
| N | 当前算法访问的有效字地址数 |
| 字访问 | 对一个地址执行一次抽象读或写 |
| Instruction | 微程序中的一条控制指令，可能遍历许多地址 |
| Controller Step | 一个控制器内同时运行的一组存储器 |
| Patterns TestStep | 一次测试图形中的执行阶段 |
| OperationSet | 将抽象操作展开成宏接口周期和信号的集合 |
| mW、MHz、μs | 功率、频率和时间的主要计算单位 |
| HPWL | 几何包围矩形的半周长，用作早期布线代价指标 |
| BIRA / BISR | 修复方案分析 / 修复信息应用及相关管理 |

本文采用从零开始的访问索引。正文时间、功率、面积和几何例子均在公式附近列出参数和假设，计算程序输出同一组输入条件。最终工程指标采用实际生成、仿真和物理分析结果。

## 参考资料

[^MB00_MANUAL]: SIEMENS EDA. *Tessent MemoryBIST User’s Manual: For Use With Tessent Shell*. Software Version 2025.1, Revision 36, March 2025. 第1–7章、附录A和B。[原厂文档公开副本](https://www.scribd.com/document/917659691/tshell-mbist-user-1)。

[^MB00_PROGRAM]: WALUGEMBE J. *Diverse Ways To use Algorithms With Programmable Controllers in Tessent Memory BIST*. Siemens EDA Support Blogs, 2024-05-31。[官方文章](https://blogs.sw.siemens.com/eda-support/2024/05/31/diverse-ways-to-use-algorithms-with-programmable-controllers-in-tessent-memory-bist/)。

[^MB00_ARCH]: SEETHARAMAN P. *Memory Built-In Self-Test (MBIST): Advanced Techniques for SoC Design and Verification*. Siemens EDA, ASP-DAC 2025 Tutorial。幻灯片16–22、26–30和38。[会议公开教程](https://www.aspdac.com/aspdac2025/archive/pdf/T3-1.pdf)。

---

[开始阅读：MBIST背景与硬件结构](01_MBIST背景与硬件结构.md) · [大手册总目录](../../README.md)
