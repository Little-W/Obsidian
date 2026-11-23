"""Draw IEEE 1500 architecture, modes, and access sequences."""
from figure_support import Svg, BLUE, TEAL, PURPLE, ORANGE, GRAY, INK


def wrapper_architecture():
    s = Svg("08_wrapper_architecture", "IEEE 1500：封装寄存器与内核接口",
            "上部展示串行选择关系；下部展示 WBR 单元在功能接口中的位置。", height=1040)
    s.panel(330, 150, 910, 565, "封装寄存器的串行访问", BLUE)
    s.box(42, 180, 245, 160,
          ["WSC 控制", "WRCK / WRSTN", "CaptureWR / ShiftWR", "UpdateWR / SelectWIR"],
          color=GRAY, size=19)
    s.arrow([(287, 260), (330, 260)], GRAY)
    s.text(65, 423, "WSI", 26, color=BLUE, bold=True)
    s.arrow([(125, 415), (400, 415)], BLUE)
    s.line([(400, 250), (400, 595)], BLUE)
    blocks = [
        (205, ["WIR", "当前封装指令"], BLUE),
        (320, ["WBY", "短串行旁路"], GRAY),
        (435, ["WBR", "接口控制与采样"], TEAL),
        (550, ["内核数据寄存器", "MBIST / LBIST / Scan"], PURPLE),
    ]
    for y, labels, color in blocks:
        cy = y + 45
        s.box(530, y, 300, 90, labels, color=color, size=24)
        s.arrow([(400, cy), (530, cy)], BLUE)
        s.dot(400, cy, BLUE)
    s.box(1035, 350, 160, 160,
          ["输出选择", "SelectWIR", "+ WIR"], color=ORANGE, size=22)
    s.arrow([(830, 250), (980, 250), (980, 375), (1035, 375)], BLUE)
    s.arrow([(830, 365), (930, 365), (930, 415), (1035, 415)], GRAY)
    s.arrow([(830, 480), (930, 480), (930, 455), (1035, 455)], TEAL)
    s.arrow([(830, 595), (980, 595), (980, 495), (1035, 495)], PURPLE)
    s.arrow([(1195, 430), (1220, 430), (1220, 670), (1115, 670)], BLUE)
    s.text(1085, 678, "WSO", 24, BLUE, True, "end")
    s.text(355, 678, "SelectWIR 选择指令或数据；WIR 决定数据寄存器及测试方式。", 20, GRAY)

    s.panel(42, 745, 1198, 235, "WBR 的物理位置", TEAL)
    s.text(100, 880, "功能输入", 21, GRAY, anchor="middle")
    s.box(180, 828, 210, 100, ["输入封装单元", "WBR 的一部分"], TEAL, 23)
    s.box(505, 818, 300, 120,
          ["内核逻辑 / SRAM", "内部含 MBIST / LBIST"], PURPLE, 24)
    s.box(920, 828, 210, 100, ["输出封装单元", "WBR 的一部分"], TEAL, 23)
    s.text(1192, 880, "功能输出", 21, GRAY, anchor="middle")
    s.arrow([(147, 878), (180, 878)], TEAL)
    s.arrow([(390, 878), (505, 878)], TEAL)
    s.arrow([(805, 878), (920, 878)], TEAL)
    s.arrow([(1130, 878), (1152, 878)], TEAL)
    s.footer("WBR 单元可复用功能触发器或使用专用测试存储；具体寄存器与功能连接由内核设计确定。")
    return s.save()


def wrapper_modes():
    s = Svg("09_wrapper_modes", "WBR 的功能方式、内向测试与外向测试",
            "同一内核接口在不同方式下承担不同的控制和观察任务。", height=1080)
    s.panel(42, 150, 1198, 220, "1  功能方式", GRAY)
    s.box(235, 225, 210, 85, ["输入封装单元", "正常功能连接"], GRAY, 22)
    s.box(535, 215, 250, 105, ["内核", "执行正常功能"], BLUE, 24)
    s.box(875, 225, 210, 85, ["输出封装单元", "正常功能连接"], GRAY, 22)
    s.text(120, 274, "外部输入", 22, GRAY, anchor="middle")
    s.text(1170, 274, "外部输出", 22, GRAY, anchor="middle")
    for x1, x2 in [(170, 235), (445, 535), (785, 875), (1085, 1120)]:
        s.arrow([(x1, 268), (x2, 268)], GRAY)
    s.text(65, 345, "功能数据经过接口；测试数据不接管正常输入输出。", 20, GRAY)

    s.panel(42, 400, 1198, 285, "2  内向测试：测试内核本体", TEAL)
    s.box(235, 505, 210, 85, ["输入封装单元", "驱动内核输入"], TEAL, 22)
    s.box(535, 495, 250, 105, ["被测内核", "产生测试响应"], PURPLE, 24)
    s.box(875, 505, 210, 85, ["输出封装单元", "捕获内核响应"], TEAL, 22)
    s.arrow([(445, 548), (535, 548)], TEAL)
    s.arrow([(785, 548), (875, 548)], TEAL)
    s.text(340, 470, "WSI 装入激励", 22, TEAL, anchor="middle")
    s.arrow([(340, 478), (340, 505)], TEAL)
    s.arrow([(980, 590), (980, 624)], TEAL)
    s.text(980, 653, "WSO 移出响应", 22, TEAL, anchor="middle")
    s.text(65, 653, "外部连接按内核测试要求隔离或保持。", 20, GRAY)

    s.panel(42, 715, 1198, 295, "3  外向测试：测试内核间互连与外部逻辑", ORANGE)
    s.box(235, 825, 210, 85, ["输入封装单元", "捕获外部响应"], ORANGE, 22)
    s.box(535, 815, 250, 105, ["内核本体", "保持所需静态条件"], GRAY, 23)
    s.box(875, 825, 210, 85, ["输出封装单元", "驱动外部连接"], ORANGE, 22)
    s.text(135, 844, "来自", 21, ORANGE, anchor="middle")
    s.text(135, 874, "其他内核", 21, ORANGE, anchor="middle")
    s.text(1167, 844, "送往", 21, ORANGE, anchor="middle")
    s.text(1167, 874, "其他内核", 21, ORANGE, anchor="middle")
    s.arrow([(185, 885), (235, 885)], ORANGE)
    s.arrow([(1085, 885), (1120, 885)], ORANGE)
    s.text(980, 789, "WSI 装入激励", 22, ORANGE, anchor="middle")
    s.arrow([(980, 797), (980, 825)], ORANGE)
    s.arrow([(340, 910), (340, 944)], ORANGE)
    s.text(340, 975, "WSO 移出响应", 22, ORANGE, anchor="middle")
    s.text(625, 975, "多个封装分别负责驱动和采样。", 20, GRAY)
    s.footer("图中箭头表示当前测试的数据作用方向；移位、更新和捕获应按具体封装单元的能力安排。")
    return s.save()


def wrapper_sequence():
    s = Svg("10_wrapper_sequence", "通过 JTAG 与 IEEE 1500 控制一次自测试",
            "教学结构采用两条顶层访问指令；MBIST 或 LBIST 在资源时钟下独立执行。", height=1140)
    centers = [170, 475, 780, 1095]
    s.box(50, 155, 240, 85, ["外部测试程序", "组织完整操作"], GRAY, 23)
    s.box(355, 155, 240, 85, ["顶层 JTAG TAP", "IR / DR 扫描"], BLUE, 23)
    s.box(660, 155, 240, 85, ["IEEE 1500 封装", "WIR / 数据寄存器"], TEAL, 22)
    s.box(965, 155, 260, 85, ["MBIST / LBIST", "执行测试并保存结果"], PURPLE, 23)
    for x in centers:
        s.line([(x, 240), (x, 1040)], GRAY, width=1.8, dash="7 6")

    def message(x1, x2, y, caption, color):
        s.arrow([(x1, y), (x2, y)], color)
        s.label((x1+x2)/2, y-13, caption, size=19, color=color)

    message(170, 475, 300, "1  选择 WRAPPER_IR", BLUE)
    message(475, 780, 380, "2  DR 扫描装入 WIR", TEAL)
    message(170, 475, 460, "3  选择 WRAPPER_DR", BLUE)
    message(475, 780, 540, "4  移入配置并更新", TEAL)
    message(780, 1095, 620, "5  提交启动请求", PURPLE)
    s.box(1015, 650, 160, 110, ["资源时钟", "执行测试"], PURPLE, 22)
    message(1095, 780, 805, "完成状态与结果快照", PURPLE)
    message(170, 475, 805, "6  选择状态访问", BLUE)
    message(475, 780, 875, "7  Capture 保存状态", TEAL)
    message(780, 475, 945, "8  Shift 移出结果", TEAL)
    message(475, 170, 1015, "9  TDO 返回结果", BLUE)

    s.text(65, 1075, "传统 WSP 时序：Shift 使用 WRCK 上升沿；Update 使用 WRCK 下降沿。", 21, GRAY)
    s.footer("WRAPPER_IR / WRAPPER_DR 为本例定义的顶层指令；状态访问包含实际设计所需的 WIR 与 DR 选择。")
    return s.save()


def main():
    return [wrapper_architecture(), wrapper_modes(), wrapper_sequence()]


if __name__ == "__main__":
    for result in main():
        print(result["file"])
