# 07 ICL 与 PDL 描述方法

[文档入口](README.md) · [上一篇：IEEE 1687 网络与 SIB](06_IEEE1687网络与SIB.md) · [下一篇：IJTAG 访问计算与网络设计](08_IJTAG访问计算与网络设计.md)

## 1. 学习目标与先修知识

本章解释如何用结构信息和操作信息描述片上测试访问。读完后，应能够阅读基本 ICL 寄存器连接，说明 PDL 命令何时产生访问，区分期望值比较与实际值取得，并列出 IP 测试程序进入不同 SoC 时所需的信息。

先修知识为第 06 章的 SIB、TDR、Capture、Shift 和 Update。阅读代码只需要理解寄存器位宽、模块实例以及简单 Tcl 命令结构。

IEEE 1687 使用 **Instrument Connectivity Language，ICL** 描述访问结构和接口行为，使用 **Procedural Description Language，PDL** 描述访问仪器的操作。结构与操作共同用于生成通向实际器件入口的访问序列。[^I701]

## 2. 从仪器操作到芯片引脚

一个 MBIST IP 提供者可以定义以下操作：选择算法、选择存储器组、发出启动请求、读取完成状态和失败地址。这个 IP 放入芯片 A 时，可能位于一个 SIB 后面；放入芯片 B 时，可能位于两层 SIB 后面；两颗芯片在板上的 JTAG 连接顺序也可能不同。

因此，IP 的操作描述应引用仪器接口名称，芯片集成信息负责说明从访问入口怎样到达该接口。**Retargeting** 在本教材中称为访问序列转换，即工具结合结构描述和当前网络状态，把仪器级读写转换为所选访问入口上的具体操作。原始研究讨论了这种过程对于仪器操作复用的作用。[^I702]

![图 14：仪器操作经结构解析转换为芯片外部访问序列](assets/svg/14_icl_pdl_flow.svg)

*图 14 中，ICL 提供可到达关系和寄存器结构，PDL 提供所需操作。工具还需结合初始状态、入口配置和执行环境，生成实际扫描与等待操作。*

以读取 `mbist.STATUS` 为例，工具可能需要完成以下工作：

1. 选择连接到 IJTAG 网络的芯片指令。
2. 根据当前选择状态确定目标寄存器是否已经可访问。
3. 按层次打开必要的 SIB，每次使用当时有效的扫描长度。
4. 在 Capture 时取得状态，在 Shift 时把状态送到入口。
5. 根据寄存器位置和位编号，从整段移出数据中提取状态。
6. 按 PDL 的要求完成比较，或把读取的数据交给上层程序。

一次仪器读操作可能由多次物理扫描构成。芯片级输出的位数和操作次数，需要通过具体结构计算。

## 3. ICL 的模块、寄存器与数据来源

### 3.1 阅读时先回答五个问题

| 问题 | 需要寻找的 ICL 信息 | 对实际访问的影响 |
|---|---|---|
| 串行数据从哪里进入？ | `ScanInPort`、`ScanInSource` | 决定上游连接 |
| 串行数据从哪里输出？ | `ScanOutPort` 及其 `Source` | 决定下游连接 |
| 有多少位？ | `ScanRegister` 的位范围 | 决定当前寄存器长度 |
| Capture 时读什么？ | `CaptureSource` | 决定返回的数据含义 |
| 当前选择哪条通路？ | `ScanMux`、`SelectedBy` | 决定有效通路和寄存器位置 |

层次关系则由 `Module` 与 `Instance` 组织。外部工具沿实例连接解析到仪器寄存器，再按照选择条件安排扫描。上述构件及语法可参照原始工具提供者公开的 ICL 示例。[^I703]

### 3.2 一个 MBIST 控制和状态接口

下面使用独立的教学接口 `MbistAccess`：8 位 `CTRL` 控制寄存器和 8 位 `STATUS` 状态寄存器串联。它用于说明 ICL 与 PDL 配合；第 06、08 章的 `M[7:0]`、`L[4:0]` 网络专门用于长度与位序计算，二者分别定义。

以下是寄存器数据连接的 **ICL 节选**。完整项目还需提供访问控制端口、时钟和复位绑定、上层实例连接及入口定义，并用所使用的 ICL 工具检查。

```icl
Module MbistAccess {
    ScanInPort SI;
    ScanOutPort SO { Source STATUS[0]; }

    DataInPort StatusIn[7:0];
    DataOutPort ControlOut[7:0] { Source CTRL; }

    ScanRegister CTRL[7:0] {
        ScanInSource SI;
        CaptureSource CTRL;
        ResetValue 8'b00000000;
    }

    ScanRegister STATUS[7:0] {
        ScanInSource CTRL[0];
        CaptureSource StatusIn;
    }
}
```

按数据连接阅读时，`SI` 进入 `CTRL`，`CTRL` 的串行输出进入 `STATUS`，`STATUS[0]` 输出到 `SO`。`CTRL` 的捕获源是自身保存值，便于读取或保持配置；`STATUS` 捕获 `StatusIn`，把仪器结果转入扫描通路。`ControlOut` 把控制更新值提供给仪器接口。

ICL 中写出连接后，实际硬件还需具有相应的存储和控制行为。例如，`STATUS` 的移位操作应能改变其扫描存储，而仪器产生的 `busy`、`done` 信号仍由仪器逻辑控制。对一个只用于读取的状态寄存器，Update 不应意外触发控制动作。

### 3.3 用 SIB 选择一个 8 位寄存器

下面的独立节选展示 SIB 的基本连接写法。`DATA` 代表一个 8 位仪器接口，`Observed` 是该接口的捕获输入，`Driven` 是其更新输出。

```icl
Module SelectableData {
    ScanInPort SI;
    ScanOutPort SO { Source Path; }
    DataInPort Observed[7:0];
    DataOutPort Driven[7:0] { Source DATA; }

    ScanRegister SIB {
        ScanInSource SI;
        CaptureSource SIB;
        ResetValue 1'b0;
    }

    ScanRegister DATA[7:0] {
        ScanInSource SIB;
        CaptureSource Observed;
        ResetValue 8'b00000000;
    }

    ScanMux Path SelectedBy SIB {
        1'b0 : SIB;
        1'b1 : DATA[0];
    }
}
```

当 SIB 更新值为 0 时，输出取自 SIB，通路长度为 1；更新值为 1 时，输出取自 `DATA[0]`，通路长度为 9。数据寄存器的选择和操作使能必须与这一路径选择相符。这里的 1 位与 9 位来自该节选自身的结构，和第 06 章具有两个根部 SIB 的 2 位与 10 位结构分别计算。

## 4. PDL 命令如何形成实际操作

| 命令 | 作用 | 阅读程序时应注意 |
|---|---|---|
| `iPDLLevel` | 声明 PDL 层级和标准版本 | 区分基本命令与 Tcl 控制能力 |
| `iProcsForModule` | 指定后续过程所属的 ICL 模块 | 模块名称必须与结构描述一致 |
| `iProc` | 定义可调用的操作过程 | 参数和前置状态应明确 |
| `iWrite` | 排入指定对象的写操作 | 通常在后续 `iApply` 时实施 |
| `iRead` | 排入读取及期望值检查 | 命令中的数据是期望内容 |
| `iApply` | 实施已排入的访问 | 工具可能为此产生多次扫描 |
| `iRunLoop` | 请求一定数量的时钟或规定等待 | 使用的时钟与时间单位应明确 |
| `iGetReadData` | 在 Level 1 中取得最近实际读取值 | 应在相应读取实施之后使用 |

PDL Level 0 提供基本仪器操作；Level 1 在此基础上支持与 Tcl 配合的条件、循环等处理。上表中的命令名称和基本参数依据公开的 IEEE 1687 PDL 说明。[^I703]

### 4.1 `iWrite` 与 `iApply` 的关系

```tcl
iWrite CTRL 0x24
iApply
```

这两行表达写入 `CTRL=0x24` 的需求，并要求执行这项需求。工具需要决定当前扫描通路、其他寄存器应保持的值以及实际移位位流。

如果写完配置就需要启动测试，应把配置生效与启动生效的先后关系写清楚。两个写操作如果被安排在同一个 `iApply` 中，不能自动获得跨两次 Update 的时间间隔。需要这种间隔时，应使用独立的 `iApply`，并依据仪器要求增加等待或状态检查。

### 4.2 `iRead` 提供期望值

```tcl
iRead STATUS 0bXXXX1010
iApply
```

本例要求读取 `STATUS`，对最低四位检查 `1010`，高四位使用不比较字符 `X`。实际的捕获、移位和比较在实施这组操作时完成。若需要取得原始值并进行计算，可在 Level 1 中用 `iGetReadData` 取得最近读取内容。读取数据的字符串表示和主机数值转换应按照对应工具的接口说明处理。

执行过程中还应考虑保留值。某个寄存器上次写入了启动字段后，后续状态读取可能仍经过该寄存器。因此，启动请求的硬件定义必须允许测试程序安全地保持当前值，或通过明确的清除过程结束请求。

### 4.3 `iRunLoop` 指定的是哪种等待

例如：

```tcl
iRunLoop 100 -tck
```

该语句请求 100 个 TCK 周期。它适合需要 TCK 运行的访问过程。对于独立时钟驱动的 MBIST 和 LBIST，程序还要保证对应执行时钟确实运行，并按该时钟的周期或完成状态判断测试进度。若使用系统时钟形式，应由 ICL 和运行环境共同定义对应时钟端口。[^I703]

固定等待适用于执行时间已知且条件固定的测试；轮询适用于完成时间可能变化的操作。轮询过程应规定最大次数或总等待时间，并在读到 `done` 后检查 `fail`、错误状态和所需结果。第 09 章给出系统级控制过程。

## 5. 一个可读懂的 MBIST 操作过程

### 5.1 教学字段与前置状态

这里继续使用 8 位 `CTRL` 和 8 位 `STATUS`。字段定义属于本例：

| 字段 | 位 | 定义 |
|---|---|---|
| `CTRL.START_REQ` | 0 | 翻转请求；值变化表示请求一次新的测试 |
| `CTRL` 保留位 | 1 | 本例写 0 |
| `CTRL.TEST_OPTION` | 7:2 | 测试选项，本例使用数值 9 |
| `STATUS.BUSY` | 0 | 测试正在执行 |
| `STATUS.DONE` | 1 | 本次测试已完成 |
| `STATUS.FAIL` | 2 | 本次测试发现失败 |
| `STATUS.START_ACK` | 3 | 已接受的启动请求值 |
| `STATUS` 保留位 | 7:4 | 本例读取时忽略 |

初始条件为 `START_REQ=0`、`START_ACK=0`，仪器空闲且已清除上次结果。控制器检测到 `START_REQ` 与已处理请求值不同后，接收一次启动，保存当前配置并更新确认值。启动阶段和读取阶段的跨时钟处理见第 09 章。

### 5.2 配置并发出第一次启动请求

```tcl
iPDLLevel 0 -version STD_1687_2014
iProcsForModule MbistAccess

iProc ConfigureAndStart {} {
    iWrite CTRL 0x24
    iApply

    iWrite CTRL 0x25
    iApply
}

iProc CheckCompleted {} {
    iRead STATUS 0bXXXX1010
    iApply
}
```

`0x24` 等于 `9×4`，设置 `TEST_OPTION=9`，同时保留启动请求为 0。`0x25` 保留测试选项并把请求翻转为 1。`CheckCompleted` 在规定执行等待之后调用，期望 `START_ACK=1`、`FAIL=0`、`DONE=1`、`BUSY=0`。

这段程序描述一次从上述初始状态开始的测试。下一次启动应将请求翻转回 0，并期待对应的确认值。系统程序需要保存或读取当前请求状态，避免把固定数值 1 用作所有轮次的启动条件。字段数值、过程名称和初始条件都应随 IP 交付。

本例展示标准命令的组织方式。运行时仍需完整 ICL、入口定义及 PDL 执行器；本资料中的 Python 行为算例负责解释扫描和控制机制，商业工具的 ICL/PDL 编译与硬件一致性检查应在对应工程环境中进行。

配套检查程序直接读取本章的 Tcl 代码块，解析命令并执行两个教学过程，检查调用顺序和参数。在资料目录执行：

```bash
tclsh src/check_pdl_examples.tcl
```

成功时输出 `PDL teaching example check: PASS`，并将结果保存到 `checks/pdl_examples.txt`。检查范围为 Tcl 语法和已记录命令的顺序。

## 6. IP 与 SoC 两侧分别提供什么

| 交付侧 | 需要提供的内容 | 具体检查目标 |
|---|---|---|
| 仪器设计者 | 寄存器位宽、捕获源、更新动作、复位值 | 读写字段与硬件行为一致 |
| 仪器设计者 | 启动、确认、完成、失败和清除的定义 | 一次操作能明确对应一次测试 |
| 仪器设计者 | PDL 过程及其前置条件、执行时钟要求 | 调用方可以正确安排执行过程 |
| SoC 集成者 | 实例层次、SIB、ScanMux 与入口连接 | 每个目标存在实际可用的访问通路 |
| SoC 集成者 | 电源模式、复位关系和访问使能 | 所选测试模式下通路保持有效 |
| 工具流程 | ICL 读取或提取、结构检查与操作转换 | 访问序列与实现电路一致 |
| 验证环境 | 寄存器模型、物理扫描仿真和预期结果 | 检查位序、保存值、更新时刻和返回值 |

例如 Siemens 的公开 IJTAG 资料说明，其工具支持从 RTL 或门级结构提取网络信息，并把仪器接口处的 PDL 操作转换到 ICL 网络中的访问位置。具体命令、支持的语言子集和输入要求，应使用安装版本的手册。[^I704]

## 7. 与 BSDL、CTL、SVF 的关系

| 文件或语言 | 本教程中的主要用途 | 典型使用位置 |
|---|---|---|
| BSDL | 描述芯片的边界扫描结构和相关指令信息 | 板级 JTAG 和芯片边界扫描工具 |
| ICL | 描述可访问寄存器、选择结构、层次和接口 | IJTAG 网络与仪器访问工具 |
| IEEE 1687 PDL | 描述仪器的操作过程 | 仪器级程序复用与访问序列转换 |
| CTL | 传递内核测试所需的信息 | IEEE 1500 相关内核测试交付 |
| SVF | 表达已有的串行向量、比较和等待操作 | 具体 JTAG 执行环境 |

这些资料处于不同的描述层次。器件的原始访问程序、具体扫描位流和板级执行文件，可以在一个完整流程中同时出现。工具导出格式和转换能力由对应产品支持情况决定。

IEEE 1149.1-2013 也包含程序描述方面的内容。阅读 PDL 文件时，应检查它声明的标准版本及所依赖的结构描述；仅凭 `iWrite` 等名称无法确定整份文件应由哪一类工具按何种语言规则处理。[^I705]

## 8. 工程检查步骤

先把一个仪器放到最短的扫描通路中，验证其捕获值、写入值和复位值。然后增加一层 SIB，比较仪器级相同操作所产生的外部位流及最终寄存器状态。再把它放入实际 SoC 层次，检查每次打开分支后的长度、其他仪器的保留值以及执行时钟。

对于 MBIST，应验证一次启动只触发一次任务、完成读取属于本次任务、失败地址与失败状态保持一致。对于 LBIST，还应检查种子、图案数量、压缩器初值和最终签名是否来自同一组配置。对于边界扫描，应检查芯片测试模式、输出驱动值与输出使能是否满足板级连接要求。

验证目标是把仪器操作、访问结构与实际状态变化一一核实。文档检查可发现名称或位宽不一致；物理扫描仿真可以发现输入顺序、有效长度或更新控制不一致；测试执行模型则检查启动与结果过程。

## 9. 练习与参考答案

### 练习 1：读取命令中的数值

`iRead STATUS 0x05` 中的 `0x05` 表示什么？如何取得实际读出的内容？

**答案：** 它是期望读取内容，用于对应访问的比较。实施读取后，Level 1 程序可以使用 `iGetReadData` 取得实际读取值，再按工具定义的格式转换。

### 练习 2：ICL 修改与 PDL 复用

相同 MBIST IP 从一个 SIB 后移到两层 SIB 后，哪些信息需要更新？

**答案：** 更新芯片层次连接、SIB 和入口结构描述；核对名称绑定、复位状态、执行时钟及电源条件。仪器内部寄存器和操作行为保持一致时，其仪器级过程可以复用，由工具重新生成外部访问序列。

### 练习 3：启动值的含义

本章已完成一次 `START_REQ=1` 的测试。再写入 `CTRL=0x25` 会怎样？

**答案：** 在本章翻转请求设计中，请求值未改变，不产生新任务。下一次应把 `START_REQ` 改为 0，即在相同测试选项下写入 `0x24`，并等待对应确认和完成状态。

### 练习 4：计算独立节选的位数

`SelectableData` 中 SIB 关闭和打开时分别有多少位？如果它前面还有一个始终可见的控制位，应如何计算？

**答案：** 原节选分别为 1 位和 9 位；增加一个始终可见位后分别为 2 位和 10 位。每次计算都从具体入口到出口列出实际经过的寄存器。

## 参考资料

[^I701]: IEEE SA. IEEE 1687-2014: IEEE Standard for Access and Control of Instrumentation Embedded within a Semiconductor Device. https://standards.ieee.org/ieee/1687/3931/
[^I702]: Ghani Zadegan F, Ingelsson U, Carlsson G, Larsson E. Reusing and Retargeting On-Chip Instrument Access Procedures in IEEE P1687. IEEE Design & Test of Computers, 2012, 29(2): 79–88. 作者所在机构资料页：https://portal.research.lu.se/en/publications/reusing-and-retargeting-on-chip-instrument-access-procedures-in-i/
[^I703]: ASSET InterTech. IEEE 1687 (IJTAG): ICL and PDL Explained. 2023-02-26. 用于核对 ICL 构件与 PDL 命令类别、参数及层级。https://asset-intertech.com/ieee-1687-ijtag-icl-and-pdl-explained/
[^I704]: Siemens. Tessent IJTAG 产品资料与培训说明。https://static.sw.cdn.siemens.com/siemens-disw-assets/public/3fhajguyzbra67guOlrW90/zh-CN/Siemens-SW-Tessent-IJTAG-FS-82810-C3.pdf ；https://training.plm.automation.siemens.com/ilt/iltdescription.cfm?pID=304967-US_____EDA__2026.2_1187
[^I705]: IEEE 1149.1 Working Group. Standard Test Access Port and Boundary-Scan Architecture. 工作组说明及 PDL 教程入口。https://grouper.ieee.org/groups/1149/1/
