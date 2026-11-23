"""Draw system architecture, timing, and computed access-cost figures."""
import csv
from figure_support import Svg, ROOT, BLUE, TEAL, PURPLE, ORANGE, GRAY, INK, RED


def layers():
    s = Svg("01_system_layers", "DFT中的测试访问与执行", "从芯片入口到内核封装和仪器网络，再到实际测试资源", height=900)
    s.box(55, 330, 200, 140, ["外部测试设备", "ATE / 调试器"], BLUE)
    s.box(320, 330, 220, 140, ["IEEE 1149.1", "TAP + IR + DR"], BLUE)
    s.arrow([(255, 400), (320, 400)])
    for y, title, detail, target, extra, color in [
        (165, "边界扫描寄存器", "BSR", "芯片引脚与互连", "EXTEST / SAMPLE", BLUE),
        (365, "IEEE 1500 封装", "WIR / WBR / WBY", "嵌入式逻辑内核", "内部与外部测试", PURPLE),
        (565, "IEEE 1687 网络", "SIB / TDR / ICL / PDL", "MBIST / LBIST", "配置、启动、结果", TEAL),
    ]:
        s.box(630, y, 270, 120, [title, detail], color, 23)
        s.box(970, y, 255, 120, [target, extra], ORANGE, 22)
        s.arrow([(900, y+60), (970, y+60)], color)
        s.arrow([(540, 400), (580, 400), (580, y+60), (630, y+60)], color)
    s.panel(55, 745, 1170, 95, "分工", GRAY)
    s.text(155, 804, "访问结构负责选择与传输；测试资源负责产生操作、处理响应并保存结果。", 24)
    s.footer("示意为一种可组合架构；IEEE 1500与IEEE 1687的具体连接由芯片测试架构决定。")
    return s.save()


def waveform():
    s = Svg("05_jtag_waveform", "一次4位IR写入的完整时序", "从Run-Test/Idle出发，按时间发送0、1、0、1，最终IR=1010", height=920)
    start, step = 210, 98
    tms = [1, 1, 0, 0, 0, 0, 0, 1, 1, 0]
    tdi = [0, 0, 0, 0, 0, 1, 0, 1, 0, 0]
    for i in range(11):
        x = start+i*step
        s.line([(x, 160), (x, 640)], "#CCD8E3", 1, "3 5")
    for i in range(10):
        s.text(start+(i+.5)*step, 155, str(i+1), 23, bold=True, anchor="middle")
    s.text(44, 155, "TCK周期", 23, bold=True)
    for label, y, color, values in [("TCK", 235, BLUE, None), ("TMS", 345, PURPLE, tms), ("TDI", 455, TEAL, tdi)]:
        s.text(44, y+2, label, 26, color, True)
        pts = []
        if values is None:
            pts = [(start, y+20)]
            for i in range(10):
                x = start+i*step
                pts += [(x+step*.25, y+20), (x+step*.25, y-25),
                        (x+step*.75, y-25), (x+step*.75, y+20), (x+step, y+20)]
        else:
            for i, value in enumerate(values):
                x = start+i*step
                level = y-25 if value else y+20
                pts += [(x, level), (x+step, level)]
                if label == "TDI" and i not in range(4, 8):
                    s.label(x+step/2, y-43, "忽略", 18, GRAY)
                else:
                    s.text(x+step/2, y-43, str(value), 23, color, anchor="middle")
        s.line(pts, color, 3)
    s.text(44, 545, "本周期动作", 22, bold=True)
    actions = [["选择", "DR"], ["选择", "IR"], ["进入", "Capture"], ["捕获", "…01"],
               ["移位", "0"], ["移位", "1"], ["移位", "0"], ["移位", "1"], ["更新", "IR"], ["返回", "Idle"]]
    for i, lines in enumerate(actions):
        s.text(start+(i+.5)*step, 535, "\n".join(lines), 20, TEAL if 4 <= i <= 7 else INK, anchor="middle")
    s.arrow([(start+8.75*step, 640), (start+8.75*step, 585)], ORANGE)
    s.label(start+8.75*step, 675, "Update-IR内的下降沿", 21, ORANGE)
    s.box(55, 720, 365, 105, ["进入移位路径", "4个TCK"], BLUE)
    s.box(455, 720, 365, 105, ["移入4位数据", "最后一位同时退出Shift"], TEAL, 22)
    s.box(855, 720, 365, 105, ["更新并返回Idle", "2个TCK"], PURPLE)
    s.footer("本图每列包含一个完整TCK周期。TDI与TMS在上升沿采样；与本次IR扫描无关的TDI值示意为0。")
    return s.save()


def cost():
    s = Svg("15_access_cost", "选择性访问的周期计算", "相同目标寄存器与相同访问次数；每次DR扫描从Idle出发并返回Idle", height=870)
    x0, x1, y0, y1 = 140, 1120, 650, 205
    def point(q, value):
        return x0+(q-1)*(x1-x0)/9, y0-value*(y0-y1)/250
    for value in range(0, 251, 50):
        y = point(1, value)[1]
        s.line([(x0, y), (x1+25, y)], "#CCD8E3", 1)
        s.text(x0-18, y+7, str(value), 22, GRAY, anchor="end")
    s.text(44, 167, "TCK周期数", 23, bold=True)
    for q in range(1, 11):
        x = point(q, 0)[0]
        s.text(x, y0+36, str(q), 22, GRAY, anchor="middle")
    s.text((x0+x1)/2, y0+74, "对目标寄存器的访问次数 q", 24, anchor="middle")
    series = [("固定13位通路：18q", BLUE, lambda q:18*q),
              ("仅打开M：7+15q", TEAL, lambda q:7+15*q),
              ("两分支都打开：7+20q", ORANGE, lambda q:7+20*q)]
    for label, color, fn in series:
        pts = [point(q, fn(q)) for q in range(1,11)]
        s.line(pts, color, 3.5)
        for x, y in pts:
            s.dot(x, y, color, 5)
        s.text(x1+22, pts[-1][1]+7, str(fn(10)), 24, color, True)
    for i, (label, color, _) in enumerate(series):
        x = 65+i*405
        s.line([(x, 772), (x+40, 772)], color, 4)
        s.text(x+52, 780, label, 22, color)
    s.footer("计算数据来自examples/access_cost.csv；不计IR选择、复位、最后关闭分支和内部测试执行时间。")
    return s.save()


def mbist():
    s = Svg("16_mbist_control", "通过扫描访问控制MBIST", "控制寄存器、执行时钟与失效记录各有明确的工作阶段", height=850)
    s.panel(45, 155, 475, 585, "TCK访问域", BLUE)
    s.panel(690, 155, 545, 585, "MBIST执行域", ORANGE)
    s.box(90, 230, 380, 110, ["CTRL与配置存储", "Update时提交并保持"], BLUE)
    s.box(90, 420, 380, 110, ["STATUS与结果捕获", "Capture后串行移出"], TEAL)
    s.box(745, 230, 430, 110, ["算法执行器与比较器", "接收启动并执行测试"], ORANGE)
    s.box(745, 425, 430, 100, ["被测存储器", "地址、读写、数据"], ORANGE)
    s.box(745, 605, 430, 90, ["完成状态与失效记录"], TEAL)
    s.arrow([(470, 270), (745, 270)], BLUE)
    s.label(605, 250, "请求＋稳定配置", 19, BLUE)
    s.arrow([(745, 320), (570, 320), (570, 365), (280, 365), (280, 340)], PURPLE)
    s.label(600, 353, "接收确认", 19, PURPLE)
    s.arrow([(900, 340), (900, 425)], ORANGE)
    s.label(900, 390, "测试访问", 21, ORANGE)
    s.arrow([(1040, 425), (1040, 340)], TEAL)
    s.label(1100, 390, "读响应", 21, TEAL)
    s.arrow([(1175, 285), (1205, 285), (1205, 650), (1175, 650)], ORANGE)
    s.arrow([(745, 650), (610, 650), (610, 475), (470, 475)], TEAL)
    s.label(603, 581, "稳定结果", 21, TEAL)
    s.text(90, 637, "移位期间保持配置与输出", 22, BLUE)
    s.text(90, 679, "读取时保留可写控制字段", 22, BLUE)
    s.footer("MBIST执行器负责故障激活和响应比较；1149.1/1687访问结构负责配置、启动和结果传送。")
    return s.save()


def lbist():
    s = Svg("17_lbist_control", "LBIST的执行结构与访问接口", "扫描装载、逻辑捕获与响应压缩由片内测试控制协调", width=1360, height=910)
    s.box(55, 155, 480, 100, ["访问寄存器", "种子、图案数、模式、状态"], BLUE)
    s.box(730, 155, 570, 100, ["执行与时钟控制", "扫描时钟 / 捕获时钟 / OCC"], ORANGE)
    s.arrow([(535, 205), (730, 205)], BLUE)
    s.box(55, 355, 195, 120, ["PRPG", "生成图案"], TEAL)
    s.box(305, 355, 205, 120, ["相位扩展", "驱动多通道"], TEAL)
    s.box(575, 325, 360, 180, ["并行扫描链", "移位装载和响应卸载", "捕获时保存逻辑响应"], PURPLE, 23)
    s.box(1005, 355, 295, 120, ["MISR", "响应压缩"], ORANGE)
    s.arrow([(250, 415), (305, 415)], TEAL)
    s.arrow([(510, 415), (575, 415)], TEAL)
    s.arrow([(935, 415), (1005, 415)], ORANGE)
    s.arrow([(1015, 255), (1015, 290), (755, 290), (755, 325)], ORANGE)
    s.label(875, 282, "移位 / 捕获控制", 20, ORANGE)
    s.arrow([(155, 255), (155, 355)], BLUE)
    s.label(155, 310, "初始种子", 20, BLUE)
    s.box(575, 625, 360, 110, ["被测组合逻辑", "由扫描状态产生响应"], PURPLE, 23)
    s.arrow([(660, 505), (660, 625)], PURPLE)
    s.label(660, 568, "施加状态", 21, PURPLE)
    s.arrow([(850, 625), (850, 505)], TEAL)
    s.label(850, 568, "捕获响应", 21, TEAL)
    s.box(1005, 625, 295, 110, ["签名比较与状态", "保存最终结果"], ORANGE, 22)
    s.arrow([(1152, 475), (1152, 625)], ORANGE)
    s.label(1152, 565, "最终签名", 21, ORANGE)
    s.box(55, 625, 455, 110, ["预期签名与测试条件", "种子、图案、初始化、屏蔽"], BLUE, 23)
    s.arrow([(510, 690), (540, 690), (540, 790), (1152, 790), (1152, 735)], BLUE)
    s.label(820, 813, "预期签名", 21, BLUE)
    s.footer("图示为常见扫描LBIST组织。测试目标、图案和时钟条件决定覆盖范围；访问协议负责传送配置与结果。")
    return s.save()


def integration():
    s = Svg("18_system_integration", "同一个TAP访问不同DFT资源", "IR选择数据访问分支；封装指令和网络配置继续选择内部目标", width=1420, height=1000)
    s.box(50, 430, 190, 145, ["TAP", "IR指令译码", "TDI / TDO"], BLUE, 24)
    s.box(355, 180, 360, 110, ["芯片边界扫描寄存器", "EXTEST / SAMPLE"], BLUE, 23)
    s.box(1000, 180, 360, 110, ["引脚与板级互连", "驱动 / 捕获"], BLUE, 23)
    s.box(355, 430, 360, 145, ["1500访问适配电路", "WRAPPER_IR / WRAPPER_DR", "生成WSP控制信号"], PURPLE, 21)
    s.box(1000, 430, 360, 145, ["内核测试封装", "WIR / WBR / WBY", "逻辑内核及内部测试"], PURPLE, 23)
    s.box(355, 750, 360, 120, ["IJTAG网络", "IJTAG_ACCESS"], TEAL)
    s.box(850, 700, 215, 155, ["SIB_M", "MBIST TDR", "控制与结果"], TEAL, 23)
    s.box(1145, 700, 215, 155, ["SIB_L", "LBIST TDR", "控制与结果"], TEAL, 23)
    for y, color in [(235, BLUE), (500, PURPLE), (810, TEAL)]:
        s.arrow([(240, 500), (300, 500), (300, y), (355, y)], color)
    s.arrow([(715, 235), (1000, 235)], BLUE)
    s.label(850, 220, "外部互连测试", 22, BLUE)
    s.arrow([(715, 500), (1000, 500)], PURPLE)
    s.label(850, 485, "内核级测试访问", 22, PURPLE)
    s.arrow([(715, 810), (850, 810)], TEAL)
    s.arrow([(1065, 810), (1145, 810)], TEAL)
    s.label(1105, 790, "串行", 20, TEAL)
    s.text(850, 902, "仪器使用各自的测试执行时钟", 24, ORANGE)
    s.footer("图中展示一种教学组织。1500封装与1687网络可以按产品需求采用其他分层组合。")
    return s.save()


def handshake():
    s = Svg("19_cdc_handshake", "跨时钟传送配置和启动请求", "稳定保持多位配置，使用请求与确认传递一次操作", height=940)
    s.panel(45, 155, 490, 645, "发送端：TCK域", BLUE)
    s.panel(745, 155, 490, 645, "接收端：测试时钟域", ORANGE)
    s.box(90, 245, 395, 100, ["配置保持寄存器", "保存本次参数"], BLUE)
    s.box(790, 245, 395, 100, ["本地配置寄存器", "有效请求后整体采集"], ORANGE, 23)
    s.arrow([(485, 295), (790, 295)], BLUE, 4)
    s.label(640, 275, "多位稳定数据", 21, BLUE)
    s.box(90, 455, 395, 90, ["请求req翻转"], BLUE)
    s.box(790, 435, 395, 130, ["同步请求", "检测变化并接受请求"], ORANGE, 23)
    s.arrow([(485, 500), (790, 500)], BLUE)
    s.label(640, 480, "单个位请求", 21, BLUE)
    s.arrow([(990, 435), (990, 345)], ORANGE)
    s.label(990, 395, "采集使能", 21, ORANGE)
    s.box(90, 650, 395, 100, ["同步确认并判断空闲", "允许下一次请求"], TEAL, 23)
    s.box(790, 650, 395, 100, ["确认ack更新", "反映已接受的req值"], TEAL, 23)
    s.arrow([(990, 565), (990, 650)], TEAL)
    s.arrow([(790, 700), (485, 700)], TEAL)
    s.label(640, 680, "返回接收确认", 21, TEAL)
    s.arrow([(90, 700), (65, 700), (65, 295), (90, 295)], TEAL)
    s.text(60, 850, "配置在请求发出前稳定，并持续保持至确认返回。结果快照也可采用同类传送原则。", 24)
    s.footer("数字行为模型检查事件和数据保持；同步器选型、亚稳态分析与物理时序需在硬件实现中完成。")
    return s.save()


def timeline():
    s = Svg("20_control_timeline", "访问操作与内部测试可以分时进行", "两项测试已确认资源互不冲突，图中时间长度为过程示意", height=810)
    start, unit = 245, 112
    s.arrow([(start, 185), (1220, 185)], GRAY)
    s.text(45, 192, "时间顺序", 24, bold=True)
    rows = [("TAP访问", 270), ("MBIST执行", 435), ("LBIST执行", 600)]
    for label, y in rows:
        s.text(45, y+38, label, 24, bold=True)
        s.line([(start, y+43), (1220, y+43)], "#CCD8E3", 2)
    items = [(0, 0, 1.65, "配置并启动M", BLUE),
             (0, 1.85, 1.65, "配置并启动L", BLUE),
             (0, 5.3, 1.2, "读取M", TEAL),
             (0, 7.0, 1.2, "读取L", TEAL),
             (1, 1.45, 3.55, "MBIST读写与比较", ORANGE),
             (2, 3.3, 3.4, "LBIST图案与签名", PURPLE)]
    for row, a, width, label, color in items:
        s.box(start+a*unit, rows[row][1], width*unit, 85, [label], color, 21)
    for x, y, label in [(start+5*unit, 435, "完成后保持结果"), (start+6.7*unit, 600, "完成后保持结果")]:
        s.arrow([(x, y+43), (1215, y+43)], TEAL)
        s.label((x+1215)/2, y+107, label, 20, TEAL)
    s.footer("访问分支的选择决定扫描路径；同时运行哪些测试，还需满足时钟、存储器使用和功率条件。")
    return s.save()


def verification():
    s = Svg("21_flow_verification", "从测试资源到可核对的芯片级操作", "把结构说明、仪器过程、访问向量和实际读回分别检查", height=950)
    s.box(65, 170, 340, 110, ["测试资源与需求", "对象、时钟、模式、结果"], BLUE, 23)
    s.box(475, 170, 340, 110, ["硬件结构与寄存器", "TAP / wrapper / TDR"], PURPLE, 22)
    s.box(885, 170, 330, 110, ["结构描述文件", "BSDL / CTL / ICL"], TEAL, 23)
    s.arrow([(405, 225), (475, 225)], BLUE)
    s.arrow([(815, 225), (885, 225)], PURPLE)
    s.box(65, 405, 340, 110, ["仪器操作过程", "配置、启动、等待、读取"], BLUE, 23)
    s.box(475, 405, 340, 110, ["芯片级访问生成", "指令、位序、比较值"], TEAL, 23)
    s.box(885, 405, 330, 110, ["结构一致性检查", "描述与网表对应"], TEAL, 23)
    s.arrow([(1050, 280), (1050, 405)], TEAL)
    s.arrow([(885, 460), (815, 460)], TEAL)
    s.arrow([(405, 460), (475, 460)], BLUE)
    s.box(475, 635, 340, 110, ["仿真与结果比较", "正常、故障、终止、复位"], ORANGE, 22)
    s.arrow([(645, 515), (645, 635)], ORANGE)
    s.box(65, 635, 340, 110, ["检查执行条件", "时钟、快照、等待条件"], PURPLE, 22)
    s.arrow([(475, 690), (405, 690)], PURPLE)
    s.arrow([(235, 635), (235, 515)], PURPLE)
    s.box(885, 635, 330, 110, ["交付测试程序", "版本与配置记录"], TEAL, 23)
    s.arrow([(815, 690), (885, 690)], TEAL)
    s.text(80, 832, "生成结果必须在实际描述的硬件上核对：访问对象正确、控制只发生一次、返回结果完整。", 23)
    s.footer("工具功能与文件格式需按安装版本确认；本教材附带可独立运行的数字行为算例。")
    return s.save()


def main():
    return [fn() for fn in (layers, waveform, cost, mbist, lbist, integration, handshake, timeline, verification)]


if __name__ == "__main__":
    for record in main():
        print(record["file"])
