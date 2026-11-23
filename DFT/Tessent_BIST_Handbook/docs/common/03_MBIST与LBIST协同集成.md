---
title: "BIST 总论 03 MBIST与LBIST协同集成"
updated: 2026-11-20
---

# BIST 总论 03 MBIST与LBIST协同集成

[总目录](../../README.md) · [上一章：工程环境与实验路线](02_工程环境与实验路线.md) · [下一章：近期研究与方法扩展](04_近期研究与方法扩展.md)

[MemoryBIST 工程](../../labs/mbist_tessent/README.md) · [LogicBIST 工程](../../labs/lbist_tessent/README.md)

## 1. 为什么需要统一规划

MBIST 和 LBIST 会接触同一套时钟、电源、复位、测试访问和顶层模式控制。如果两部分只在各自模块中独立验证，顶层仍可能出现测试模式争用、时钟未启用、未知值从存储器输出进入逻辑签名、或者两个分区同时启动造成峰值电流过大等问题。联合集成首先要定义设计状态、资源共享方式和执行顺序。

Tessent Hybrid TestKompress/LogicBIST 可以共享部分解压缩、扫描和响应压缩结构；MemoryBIST 则继续围绕存储器接口和控制器工作。共享访问机制并不改变两类控制器各自的算法与响应处理。[^C03_HYBRID][^C03_MB]

## 2. 在设计数据库中连接各阶段

![MBIST、LBIST与综合扫描阶段的设计关系](../../assets/common/02_integrated_flow.svg)

图中的阶段表示一种便于理解的组织方式。项目可以采用分层插入或厂商支持的其他顺序，但必须保存阶段间的设计和测试数据关系。

| 阶段 | 主要输入 | 主要输出 | 后续使用者 |
|---|---|---|---|
| 原始设计 | RTL、标准单元测试库、存储器 TCD | 可分析的设计层次和实例集合 | 两类测试规划 |
| MBIST 生成 | 宏识别、算法、分组、访问配置 | 插入 MemoryBIST 的 RTL、ICL、设计数据库 | LBIST IP 生成或联合 RTL 阶段 |
| Hybrid/LBIST IP 生成 | 当前 RTL、LogicBist/EDT/OCC 配置 | 含测试 IP 的 RTL 与访问描述 | 项目综合 |
| 综合 | 含测试结构的 RTL、时序库、功能与测试约束 | 标准单元网表与设计记录 | 扫描和测试点阶段 |
| 测试点与扫描 | 门级网表、测试时钟与模式设置 | 测试点、未知值控制、扫描链 | 故障仿真、物理实现 |
| 故障仿真 | 最终扫描结构、故障集合、LBIST 配置 | 覆盖率、PatDB、签名相关数据 | 图形生成与结果选择 |
| 图形与系统验证 | 访问描述、最终设计、测试配置 | 测试平台、ICL/PDL、运行结果 | 测试机或系统软件 |

LBIST 配套驱动器使用 `input_design_id`、`ip_design_id`、`scan_design_id` 和 `fault_design_id` 区分设计状态。设计标识应说明该状态中已经存在的电路，故障模式名称则区分故障分析配置。修改某个标识的名字不等于完成对应阶段的硬件生成；下一阶段必须读取该阶段实际保存的数据。

### 2.1 为什么综合前后要分开处理

RTL 插入适合生成控制器、访问逻辑以及具有明确接口的测试 IP。扫描单元和测试点的详细处理需要标准单元级结构，项目综合会决定大量逻辑节点的实现方式。因此，LBIST 05 将 RTL IP 生成和门级扫描连接分别列出，随后对经过扫描处理的实际设计进行故障分析。原厂 OST 流程也将测试点、X-bounding 和扫描连接组织在门级处理中。[^C03_OST]

### 2.2 重新生成哪些产物

| 修改内容 | 需要重新检查的直接结果 |
|---|---|
| 宏类型、端口或读延迟改变 | 宏识别、MemoryInterface、OperationSet、MBIST 测试平台 |
| March 算法或数据背景改变 | 算法资源、执行时间、故障覆盖、MBIST 预期响应 |
| 逻辑综合结果改变 | 扫描结构、测试点、故障集合、时序、LBIST 签名 |
| 扫描链连接顺序改变 | PRPG 装载的逻辑位置、响应顺序、覆盖率、签名 |
| X 屏蔽或 X-bounding 改变 | 被观察的故障集合、金标准签名、功能模式行为 |
| PRPG 种子、图形数量或捕获过程改变 | 覆盖率、功率、测试时间、金标准签名 |
| 访问网络改变 | ICL/PDL、配置传输、启动与结果读取测试 |

这一表格用于确定重新执行的步骤。与修改无关的输入可以继续使用，受修改影响的结果必须从相应设计状态重新产生。

## 3. 测试模式与资源使用表

一个实用的顶层设计应明确模式控制信号在每种状态下的作用。下表是设计需求示例，信号名应替换为项目的实际名称。

| 系统状态 | 存储器功能访问 | MBIST 执行 | LBIST 扫描移位 | LBIST 捕获 | 对外功能输出 |
|---|---|---|---|---|---|
| 功能运行 | 允许 | 停止 | 停止 | 停止 | 功能输出 |
| MBIST 测试 | 被测宏交给测试控制器 | 允许 | 停止 | 停止 | 按系统要求隔离 |
| LBIST 装载/卸载 | 存储器输出处理为确定状态 | 停止 | 允许 | 停止 | 隔离 |
| LBIST 捕获 | 使用已确定的边界行为 | 停止 | 停止 | 允许 | 隔离 |
| 结果读取 | 按保持策略处理 | 完成保持 | 停止 | 停止 | 继续隔离或准备恢复 |
| 恢复功能 | 恢复配置与必要数据 | 停止 | 停止 | 停止 | 完成恢复后释放 |

编写该表时应逐项确定时钟选择、复位、存储器旁路、功率域隔离和扫描使能。RTL 仿真要覆盖从功能模式进入测试、测试结束退出、测试中复位和重复启动。

## 4. 存储器输出怎样影响 LBIST

假设一个 SRAM 读数据通过逻辑进入扫描触发器。若 SRAM 内容未初始化，捕获后扫描链可能包含未知值，经过异或压缩后影响 MISR 的多个状态位。工程中可以使用受支持的存储器旁路或已知值控制，在测试模式下隔离这类来源。LBIST 03 解释 X-bounding 与响应屏蔽的差异，LBIST 06 解释 Tessent 分析和插入过程。

处理时应回答四个具体问题：未知值在什么模式和什么周期出现；它经过哪些输出进入逻辑；控制电路改变了哪些可测试逻辑；功能模式下是否恢复原有连接。故障仿真应使用与实际测试一致的边界控制和屏蔽设置。

### 案例：先执行 MBIST 是否足以消除未知值

如果 MBIST 最终将整个 SRAM 写为已知值，它可以为后续读操作提供确定的数组初态。但在 LBIST 中，扫描移位可能改变地址、片选和写使能，实际访问过程也可能不满足宏时序。因此还需要定义 LBIST 期间的存储器接口行为。一个可执行方案是：MBIST 完成后禁用功能写入，在 LBIST 模式使用项目支持的存储器输出控制，并在测试平台中检查整个捕获过程的输出确定性。

## 5. 时钟与复位的联合检查

MBIST 控制器需要能够访问宏的有效时钟。LBIST 需要移位时钟和捕获时钟；转换故障测试还要求明确发起与捕获事件之间的间隔。访问接口时钟用于配置，不承担所有测试操作。各类时钟应分别建立频率、模式选择和相互关系。

| 检查对象 | 仿真中的观察动作 | 实现中的分析动作 |
|---|---|---|
| 时钟选择 | 切换模式时确认脉冲完整且无意外额外脉冲 | 检查选择电路、约束和允许的切换时序 |
| 时钟门控 | 测试期间需要运行的分支确实获得时钟 | 检查测试使能连接及门控检查 |
| 复位 | 启动前各控制器状态可确定，执行中复位行为明确 | 检查异步控制、释放和跨时钟域处理 |
| 捕获过程 | 扫描使能退出后，捕获脉冲数量和间隔正确 | 在捕获模式分析相应功能路径 |
| 移位过程 | 每个扫描时钟只移动一位，输出采样使用规定时刻 | 检查扫描保持时间、时钟偏差和锁存单元需求 |

本书教学 RTL 的单时钟结构便于验证周期计数。项目包含多个时钟域时，应采用工具支持的分组、捕获过程和时钟控制结构，并分别进行时序和故障分析。

## 6. 时间与功率的联合执行案例

假设上电测试包含以下四项任务，功率均是该步骤执行期间的估计值。

| 任务 | 执行时间 | 功率 | 附加条件 |
|---|---:|---:|---|
| MBIST A | 120 μs | 25 mW | 与 MBIST B 使用不同控制器 |
| MBIST B | 180 μs | 30 mW | 与 MBIST A 可以并行 |
| LBIST C | 700 μs | 45 mW | SRAM 边界控制已经生效 |
| LBIST D | 500 μs | 40 mW | 与 C 共用部分测试访问配置 |

如果总预算为 60 mW，A 和 B 的功率和为 55 mW，可以并行；C 和 D 的功率和为 85 mW，需要分时执行。采用 A/B 并行后再执行 C、D，测试执行时间为

$$
T=\max(120,180)+700+500=1380\ \mu s.
$$

完全串行时为 1500 μs，节省 120 μs。若配置、隔离、结果读取和恢复共需 40 μs，总维护时间为 1420 μs。这里使用常数功率教学模型。实际设计应检查瞬时电流和捕获峰值，功率平均值不能替代瞬态分析。

需要连续运行期间检测时，还应确定允许暂停的功能、每次测试允许占用的时间以及故障发现后的系统动作。诊断时间目标来自产品的系统设计，本书的示例数字只用于演示计算。

## 7. 软件与硬件共同管理的执行过程

下面的伪代码展示控制顺序。它使用项目抽象接口，具体寄存器或 PDL 由实际设计提供。

```python
def execute_bist(system, configuration):
    system.enter_maintenance_state()
    system.save_required_functional_state()
    system.enable_output_isolation()
    system.prepare_test_clocks_and_resets()
    system.write_bist_configuration(configuration)
    system.clear_previous_status()
    system.start_bist()
    status = system.wait_for_completion(configuration.timeout)
    result = system.read_bist_result()
    system.stop_test_clocks()
    system.restore_functional_configuration()
    system.restore_required_functional_state()
    if status.completed and result.matches_expected:
        system.disable_output_isolation()
        system.resume_functional_operation()
    else:
        system.enter_defined_failure_state(result)
    return status, result
```

这里的 `completed` 与 `matches_expected` 分别表达执行是否完成和结果是否正确。超时应单独记录；未完成的签名不参与正常签名比较。测试控制逻辑自身也需要可验证的启动、结束和异常处理行为。

## 8. 联合工程的检查清单

在进入物理实现前，检查两类测试结构是否都能从最终设计访问；存储器及逻辑范围是否完整；各模式的时钟和复位是否明确；功能模式连接是否保持正确；不同测试的并发是否符合功率和资源限制。

生成最终测试图形后，运行一次包含配置、启动、等待、结果读取和恢复的顶层仿真。将正常执行、可检测故障、无效配置、超时和重复启动分别作为测试场景。教材中的小模型提供具体周期示例，项目级验证使用工具生成的测试平台和真实宏模型。

## 参考资料

[^C03_HYBRID]: Siemens Xcelerator Academy. [Enhance Test Time and Quality with Tessent Hybrid TestKompress/LogicBIST](https://blogs.sw.siemens.com/xcelerator-academy/2024/01/30/enhance-test-time-and-quality-with-tessent-hybrid-testkompress-logicbis/), 2024-01-30。用于说明 Hybrid 中可共享的刺激和响应结构。
[^C03_MB]: P. Seetharaman, Siemens EDA. [Memory Built-In Self-Test (MBIST): Advanced Techniques for SoC Design and Verification](https://www.aspdac.com/aspdac2025/archive/pdf/T3-1.pdf), ASP-DAC 2025 Tutorial。
[^C03_OST]: L. Harrison, Siemens EDA. [Tessent LogicBIST with Observation Scan Technology](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/2IJXIZKhBf093W1APtNQrn/en-US/Siemens-SW-LBIST-OST-optimizes-in-system-test-time-WP-82989-C5.pdf), 82989-C5, 2020，第5页。用于说明测试点、X-bounding 和扫描连接的门级流程。
