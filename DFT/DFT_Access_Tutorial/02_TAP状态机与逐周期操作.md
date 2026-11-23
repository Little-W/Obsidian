# 02 TAP 状态机与逐周期操作

[返回目录](README.md) · [上一章：IEEE 1149.1 与边界扫描](01_IEEE1149.1与边界扫描.md) · [下一章：JTAG 指令与板级测试](03_JTAG指令与板级测试.md)

## 1. 学习目标与计数方法

本章将一次 JTAG 访问展开成逐个时钟周期。目标是能够从任意 TAP 状态进入复位状态，正确装入 IR，读写 DR，并根据完整状态路径计算所需 TCK 周期数。

先修知识为第 01 章中的 IR、DR 和 Capture、Shift、Update。本章表格中的**当前状态**表示 TCK 上升沿到来前的状态，**下一状态**表示该上升沿之后的状态。只有当前状态为 `Shift-IR` 或 `Shift-DR` 时，该上升沿才移入一个有效串行位。这样可以直接确定最后一位数据应当放在哪个周期。

## 2. TAP 的全部 16 个状态

TAP 是由 TMS 控制的 16 状态有限状态机。通常的状态转换发生在 TCK 上升沿；可选的异步测试复位另行作用于控制器。状态可以分成公共控制、DR 扫描和 IR 扫描三组。[^J201]

![图 03：IEEE 1149.1 TAP 完整状态机](assets/svg/03_tap_fsm.svg)

*图 03：箭头上的 0 和 1 为该次 TCK 上升沿采样的 TMS。DR 与 IR 各有捕获、移位、暂停和更新路径。*

| 当前状态 | TMS = 0 时的下一状态 | TMS = 1 时的下一状态 | 主要作用 |
|---|---|---|---|
| `Test-Logic-Reset` | `Run-Test/Idle` | `Test-Logic-Reset` | 复位测试访问逻辑 |
| `Run-Test/Idle` | `Run-Test/Idle` | `Select-DR-Scan` | 空闲或执行指令规定的测试活动 |
| `Select-DR-Scan` | `Capture-DR` | `Select-IR-Scan` | 选择 DR 路径或继续选择 IR 路径 |
| `Capture-DR` | `Shift-DR` | `Exit1-DR` | 按当前指令捕获数据 |
| `Shift-DR` | `Shift-DR` | `Exit1-DR` | 移入与移出 DR 数据 |
| `Exit1-DR` | `Pause-DR` | `Update-DR` | 决定暂停还是更新 |
| `Pause-DR` | `Pause-DR` | `Exit2-DR` | 保持移位数据，暂停串行传输 |
| `Exit2-DR` | `Shift-DR` | `Update-DR` | 恢复移位或转向更新 |
| `Update-DR` | `Run-Test/Idle` | `Select-DR-Scan` | 更新具有更新功能的 DR |
| `Select-IR-Scan` | `Capture-IR` | `Test-Logic-Reset` | 选择 IR 路径或返回复位 |
| `Capture-IR` | `Shift-IR` | `Exit1-IR` | 捕获 IR 检查值 |
| `Shift-IR` | `Shift-IR` | `Exit1-IR` | 移入新指令并移出 IR 检查值 |
| `Exit1-IR` | `Pause-IR` | `Update-IR` | 决定暂停还是更新 |
| `Pause-IR` | `Pause-IR` | `Exit2-IR` | 保持移位数据，暂停串行传输 |
| `Exit2-IR` | `Shift-IR` | `Update-IR` | 恢复移位或转向更新 |
| `Update-IR` | `Run-Test/Idle` | `Select-DR-Scan` | 使新指令生效 |

该表完整给出了 32 条由 TMS 决定的状态转换。`Capture-IR` 与 `Capture-DR` 是不同的状态；TAP 通过两个分支分别管理指令和测试数据。[^J202]

### 2.1 怎样从未知状态复位

将 TMS 保持为 1，提供至少 5 个 TCK 上升沿，即可从任意 TAP 状态进入 `Test-Logic-Reset`。随后在 TMS = 0 时提供一个上升沿，进入 `Run-Test/Idle`。[^J201]

以 `Shift-DR` 为起点，连续输入五个 1，会得到以下状态序列：

| 上升沿序号 | 到达的状态 |
|---:|---|
| 1 | `Exit1-DR` |
| 2 | `Update-DR` |
| 3 | `Select-DR-Scan` |
| 4 | `Select-IR-Scan` |
| 5 | `Test-Logic-Reset` |

这也说明，使用 TMS 返回复位状态的过程中可能经过 Update 状态。测试流程应在正常退出时主动装入合适的结束配置；TMS 复位保证 TAP 最终进入已知状态，具体测试资源的停止和复位行为仍需按设计实现。

若器件实现 IDCODE，复位后的有效指令通常为标准规定的 IDCODE；未实现该识别寄存器时，使用 BYPASS。`TRST_n` 的作用对象是测试访问逻辑，是否同时影响其他模块由芯片设计决定。[^J202]

## 3. 在哪个边沿发生操作

状态机表只给出状态路径，还需要结合寄存器时序阅读。

| 操作 | 本教程使用的时序解释 |
|---|---|
| 状态转换 | 在 TCK 上升沿采样 TMS，并确定下一状态 |
| Capture | 在当前为 Capture 状态的 TCK 上升沿，捕获规定的并行输入 |
| Shift | 在当前为 Shift 状态的 TCK 上升沿，移入 TDI 并推进一位串行数据 |
| Update | 对标准 IR 及相应更新存储，使用 Update 状态内的 TCK 下降沿使数据生效 |
| TDO 输出 | 在相应 TCK 下降沿更新输出；外部在有效窗口采样 |

这是 IEEE 1149.1 常用同步实现的直接读图方式。检查具体 DR 时，还应读取该寄存器定义，例如只读寄存器没有需要改变的并行控制输出。[^J202][^J203]

### 3.1 最后一位与状态退出发生在同一个上升沿

假设当前为 `Shift-DR`。当 TMS = 1 时，上升沿仍会完成当前 Shift 状态的移位操作，同时将下一状态设为 `Exit1-DR`。因此，最后一位有效 TDI 应与这个 TMS = 1 的上升沿一起提供。

若先移完全部位数，再增加一个 TMS = 1 的移位周期，就会多移入一位。检查扫描程序时，应直接统计进入 Shift 状态之后、离开该状态之前及离开当时的有效移位次数。

### 3.2 Capture-IR 的低两位

`Capture-IR` 捕获值的最低两位为 `01`，按最低位先移出的顺序，TDO 首先输出 1，再输出 0。较高位可以具有器件定义的含义，因此检查时应使用 BSDL 中 `INSTRUCTION_CAPTURE` 指定的值与掩码。`XX01` 表示高两位在这项比较中不作限定。[^J204]

该特征可用于检查 TAP 状态路径和 IR 扫描连通性。它与将要装入的指令编码分别保存、分别解释。

## 4. 完整实例：装入 4 bit 指令 1010

设起始状态为 `Run-Test/Idle`，IR 长度为 4 bit。本教学芯片将 `1010` 定义为某个内部访问指令；这个编码用于演示时序。数据按 bit 0、bit 1、bit 2、bit 3 的顺序送入，即 `0、1、0、1`。

![图 05：4 bit IR 扫描的逐周期时序](assets/svg/05_jtag_waveform.svg)

*图 05：第 5 至第 8 个上升沿完成四次移位；第 8 个上升沿同时离开 Shift-IR。新指令在第 9 个上升沿进入 Update-IR 后的下降沿生效。*

| TCK 上升沿 | 当前状态 | TMS | TDI | 下一状态 | 本周期发生的操作 |
|---:|---|---:|---|---|---|
| 1 | `Run-Test/Idle` | 1 | 任意 | `Select-DR-Scan` | 选择扫描分支 |
| 2 | `Select-DR-Scan` | 1 | 任意 | `Select-IR-Scan` | 选择指令分支 |
| 3 | `Select-IR-Scan` | 0 | 任意 | `Capture-IR` | 进入捕获状态 |
| 4 | `Capture-IR` | 0 | 任意 | `Shift-IR` | 捕获 IR 检查值 |
| 5 | `Shift-IR` | 0 | 0 | `Shift-IR` | 移入 bit 0，移出检查值 bit 0 = 1 |
| 6 | `Shift-IR` | 0 | 1 | `Shift-IR` | 移入 bit 1，移出检查值 bit 1 = 0 |
| 7 | `Shift-IR` | 0 | 0 | `Shift-IR` | 移入 bit 2，移出检查值 bit 2 |
| 8 | `Shift-IR` | 1 | 1 | `Exit1-IR` | 移入 bit 3，完成第 4 次移位 |
| 9 | `Exit1-IR` | 1 | 任意 | `Update-IR` | 随后的下降沿使 `1010` 成为有效指令 |
| 10 | `Update-IR` | 0 | 任意 | `Run-Test/Idle` | 返回空闲状态 |

表中任意表示该示例不使用相应 TDI 值。实际驱动器可以固定输出 0，以获得确定的输入波形。

### 4.1 从串行位序检查最后的寄存器值

若移位寄存器每次向最低位方向移动，TDI 进入最高位，则四次移位后，最先输入的 0 到达 bit 0，随后输入的 1 到达 bit 1，依次得到 `1010`。因此，数值的常规书写顺序与按时间列出的串行输入顺序应分别注明。

## 5. 完整实例：读取状态并写入 8 bit 配置

设当前指令选择一个 8 bit DR。Capture 时，该 DR 取得状态 `0x3C`；外部同时准备在本次扫描中写入 `0xA5`。为演示串行传输，这里将状态捕获与控制更新安排在同一教学寄存器的两个存储部分。

| 有效移位序号 | 移入位序 | TDI：写入 0xA5 | TDO：读出 0x3C | TMS |
|---:|---:|---:|---:|---:|
| 1 | bit 0 | 1 | 0 | 0 |
| 2 | bit 1 | 0 | 0 | 0 |
| 3 | bit 2 | 1 | 1 | 0 |
| 4 | bit 3 | 0 | 1 | 0 |
| 5 | bit 4 | 0 | 1 | 0 |
| 6 | bit 5 | 1 | 1 | 0 |
| 7 | bit 6 | 0 | 0 | 0 |
| 8 | bit 7 | 1 | 0 | 1 |

从 `Run-Test/Idle` 出发，先依次施加 TMS = `1、0、0`，到达 `Shift-DR`。完成表中的八次移位后，再施加 `1、0`，经过 `Update-DR` 返回 Idle。总计需要 13 个 TCK 周期。

本次移出的 `0x3C` 来自本次 Capture 时刻。新写入的 `0xA5` 在 Update 后生效。如果其中包含启动请求，由这次启动产生的完成状态需要在后续 Capture 中读取。

## 6. 暂停、继续与扫描时间

### 6.1 Pause 保持什么

扫描中途可以从 `Exit1-DR` 进入 `Pause-DR`，以保留已经移入的数据。需要继续时，经 `Exit2-DR` 返回 `Shift-DR`。这条返回路径经过状态 `Exit2-DR`，无需再次 Capture，因此可以继续原来的扫描。

进入 `Pause-DR` 也不会自动执行 Update。对于配置寄存器，被测电路继续使用此前已更新的控制值。内部自运行测试是否继续执行，需要查看对应指令和测试资源的设计。

### 6.2 常用完整扫描的周期数

当扫描从 `Run-Test/Idle` 开始、无 Pause、在扫描结束后返回同一状态时，设 IR 长度为 $L_{IR}$，选中的 DR 长度为 $L_{DR}$，可由状态表逐步相加得到：

$$
C_{IR}=L_{IR}+6,
\qquad
C_{DR}=L_{DR}+5.
$$

IR 的 6 个附加周期来自进入 Shift-IR 的 4 个周期，以及完成更新并返回 Idle 的 2 个周期。DR 的附加周期为 $3+2=5$。若从 `Update-IR` 直接进入下一次 DR 扫描，或工具使用其他合法结束状态，需要按实际路径重新统计。

假设 IR 为 4 bit，DR 为 8 bit，先装入一次 IR，再执行 10 次 DR 扫描，每次均返回 Idle：

$$
C_{total}=(4+6)+10(8+5)=140.
$$

在 10 MHz TCK 下，仅这些扫描操作需要：

$$
t_{scan}=\frac{140}{10\times10^6}=14\ \mu s.
$$

上述计算未加入首次复位、额外等待或 MBIST/LBIST 执行时间。若测试资源需要运行 100 微秒，应根据实际流程决定该时间与串行传输能否重叠，并分别记录两项时间。

### 6.3 Run-Test/Idle 的两个用途

在许多访问过程中，`Run-Test/Idle` 用于等待下一次扫描。某些指令也会在这个状态执行测试活动，例如器件实现的 `RUNBIST`。因此，测试程序应依据当前指令解释 Idle 期间提供的时钟。`RUNTEST` 是 SVF 中的命令，`RUNBIST` 是 JTAG 指令名称，两者所在层次和功能应分别理解。[^J205]

## 7. 实现与波形检查

检查一个 TAP 驱动程序或 RTL 时，可以先列出完整状态表，再逐项核对下列行为：

1. 从全部 16 个初始状态输入五个 TMS = 1，最终均到达复位状态。
2. 扫描长度与有效 Shift 上升沿数量一致，最后一次 Shift 同时进入 Exit1。
3. `Capture-IR` 的最低两位正确，比较时只检查已定义位。
4. 在 IR 移位期间，有效指令保持稳定，Update 后才改变。
5. 在 DR 移位期间，具有更新存储的控制输出保持稳定。
6. Pause 后恢复扫描时，已移入数据得到保留。
7. TDO 输出时序满足器件要求，并在外部采样窗口稳定。

对于 MBIST 和 LBIST，还要分别检查访问时钟与执行时钟。TAP 正确移入 `start` 值之后，测试请求必须被执行电路接收；状态寄存器应该捕获已同步且一致的结果。

若 TDO 数据整体错开一位，先检查最后一次移位的 TMS、串行长度和各器件的 BYPASS 位。若 IR 检查低两位不符，先复位 TAP 并逐周期核对 `1、1、0、0` 的进入路径，再检查物理连接和采样时序。[^J206]

## 8. 练习与参考答案

**练习 1：** 从 `Pause-DR` 开始，连续五次 TMS = 1 会经过哪些状态？

**答案：** `Exit2-DR`、`Update-DR`、`Select-DR-Scan`、`Select-IR-Scan`、`Test-Logic-Reset`。

**练习 2：** 从 Idle 扫描 32 bit DR，然后返回 Idle，需要多少个 TCK 周期？

**答案：** $32+5=37$ 个周期。若 TCK 为 5 MHz，时间为 $7.4\ \mu s$。

**练习 3：** 4 bit IR 捕获 `XX01`，最先从 TDO 读出的两个值是什么？

**答案：** 先 1，后 0。常规二进制写法把高位放在左边，串行顺序从最低位开始。

**练习 4：** 当前状态为 `Shift-IR`，TMS = 1，TDI = 1。这个上升沿会不会接收 TDI？

**答案：** 会接收，同时进入 `Exit1-IR`。它可用于装入最后一个指令位。

**练习 5：** MBIST 的完成状态在新配置 Update 后 20 微秒变为 1。本次配置扫描所移出的状态能否反映这个结果？

**答案：** 本次扫描移出的是先前 Capture 得到的数据。应在测试完成后再次 Capture，并通过后续扫描取得结果。

## 参考资料

[^J201]: Microchip. *ATmega324PB: TAP Controller*. 16 状态控制器、5 个测试时钟复位、IR 扫描过程。https://onlinedocs.microchip.com/oxy/GUID-74F8229E-4C43-4FA0-BE7D-1AA303C6F8A4-en-US-6/GUID-4A877CE6-1E9A-4679-BE1B-11E7C5C25C31.html
[^J202]: IEEE. *IEEE Std 1149.1-2001*, 第 6 章。TAP 状态、时序和复位后的寄存器选择；公开文档副本。https://ftp.libre-soc.org/JTAG_IEEE-Std-1149.1-2001.pdf
[^J203]: Texas Instruments. *IEEE Std 1149.1 (JTAG) Testability Primer*, SSYA002D, 1997，第 3 章。https://www.ti.com/lit/an/ssya002d/ssya002d.pdf
[^J204]: ASSET InterTech. *Boundary Scan Description Language (BSDL) Explained*, 2023。IR 捕获值和 `INSTRUCTION_CAPTURE` 属性。https://asset-intertech.com/boundary-scan-description-language-bsdl-explained/
[^J205]: XJTAG. *Serial Vector Format (SVF) File*. `RUNTEST`、`SIR`、`SDR` 等命令。https://www.xjtag.com/about-jtag/svf-files/
[^J206]: Altera. *Arria V Device Handbook, 10.5 Guidelines for IEEE Std. 1149.1 Boundary-Scan Testing*. IR 特征检查和扫描测试准备。https://docs.altera.com/r/docs/683213/current/arria-v-device-handbook-volume-1-device-interfaces-and-integration/guidelines-for-ieee-std.-1149.1-boundary-scan-testing
