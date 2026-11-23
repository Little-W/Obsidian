"""Draw JTAG architecture, register operations, board test, and scan order."""
from figure_support import Svg, BLUE, TEAL, PURPLE, ORANGE, GRAY


def architecture():
    s = Svg("02_tap_architecture", "图 02  JTAG 的控制电路与扫描通路",
            "TAP 决定访问阶段；已更新的 IR 决定选择哪个 DR。", height=900)
    s.box(70, 160, 260, 100, ["外部控制输入", "TCK、TMS"], PURPLE)
    s.box(530, 160, 320, 100, ["TAP 控制器", "Capture / Shift / Update"], PURPLE, size=23)
    s.arrow([(330, 210), (530, 210)], PURPLE)
    s.panel(320, 300, 640, 490, "扫描寄存器与输出选择电路", GRAY)
    s.arrow([(690, 260), (690, 300)], PURPLE)
    s.box(390, 365, 280, 90, ["IR 移位寄存器", "串行装入新指令"], BLUE)
    s.box(390, 495, 280, 75, ["已生效的指令"], PURPLE)
    s.arrow([(530, 455), (530, 495)], PURPLE)
    s.label(630, 483, "Update-IR", 19, PURPLE)
    s.box(390, 625, 280, 120, ["所选 DR", "BSR / BYPASS / IDCODE", "或内部访问寄存器"], TEAL, size=21)
    s.arrow([(530, 570), (530, 625)], PURPLE)
    s.label(604, 605, "选择 DR", 20, PURPLE)
    s.box(760, 440, 160, 210, ["输出选择", "IR 扫描", "DR 扫描"], BLUE, size=23)
    s.box(60, 520, 140, 75, ["TDI"], BLUE)
    s.line([(200, 558), (255, 558)], BLUE)
    s.dot(255, 558, BLUE)
    s.arrow([(255, 558), (255, 410), (390, 410)], BLUE)
    s.arrow([(255, 558), (255, 685), (390, 685)], BLUE)
    s.arrow([(670, 410), (720, 410), (720, 485), (760, 485)], BLUE)
    s.arrow([(670, 685), (720, 685), (720, 605), (760, 605)], TEAL)
    s.arrow([(920, 545), (1070, 545)], BLUE)
    s.box(1070, 507, 140, 75, ["TDO"], BLUE)
    s.text(70, 310, "可选 TRST_n", 22, color=PURPLE)
    s.text(70, 345, "用于测试复位", 21, color=GRAY)
    s.text(70, 832, "蓝色：串行数据", 22, color=BLUE)
    s.text(430, 832, "紫色：控制与指令更新", 22, color=PURPLE)
    s.text(870, 832, "绿色：所选数据寄存器", 22, color=TEAL)
    s.footer("各 DR 在逻辑上可并列设置；一次 DR 扫描经过当前指令选择的通路。")
    return s.save()


def capture_shift_update():
    s = Svg("04_capture_shift_update", "图 04  捕获、移位与更新分别保存什么",
            "示例控制值由 0101 改为 1010；移位期间保持原有输出。", height=850)
    s.box(450, 165, 340, 95, ["并行状态输入", "Capture 取得本轮响应"], TEAL, size=23)
    s.arrow([(620, 260), (620, 310)], TEAL)
    s.box(450, 310, 340, 140, ["4 bit 移位寄存器", "Shift 串行装入 1010", "同时移出已捕获的响应"], BLUE, size=23)
    s.box(60, 330, 250, 100, ["TDI 输入位序", "0、1、0、1"], BLUE)
    s.arrow([(310, 380), (450, 380)], BLUE)
    s.box(930, 330, 290, 100, ["TDO 输出位序", "捕获值从 bit 0 开始"], BLUE, size=23)
    s.arrow([(790, 380), (930, 380)], BLUE)
    s.arrow([(620, 450), (620, 550)], PURPLE)
    s.label(710, 512, "Update", 24, PURPLE)
    s.box(450, 550, 340, 115, ["更新寄存器", "0101 → 1010"], PURPLE)
    s.box(930, 535, 290, 145, ["被测电路的控制输入", "移位期间：0101", "更新之后：1010"], TEAL, size=23)
    s.arrow([(790, 607), (930, 607)], PURPLE)
    s.box(60, 540, 290, 140, ["输出保持", "逐位移入的中间值", "留在移位寄存器中"], GRAY, size=23)
    s.text(60, 751, "Capture：取得响应", 23, color=TEAL)
    s.text(450, 751, "Shift：交换串行数据", 23, color=BLUE)
    s.text(900, 751, "Update：使控制生效", 23, color=PURPLE)
    s.footer("图示为具有独立更新存储的控制寄存器；只读输入单元可以使用较简单的结构。")
    return s.save()


def board_extest():
    s = Svg("06_board_extest", "图 06  EXTEST 怎样检查板级互连",
            "A 提供测试电平，B 捕获接收到的值；先预装载输出数据与输出使能。", height=880)
    s.panel(65, 170, 440, 410, "芯片 A：驱动端", BLUE)
    s.panel(775, 170, 440, 410, "芯片 B：接收端", TEAL)
    s.box(90, 275, 180, 140, ["功能逻辑", "测试时隔离"], GRAY, size=23)
    s.box(315, 290, 150, 130, ["输出单元", "Update"], BLUE, size=23)
    s.arrow([(270, 345), (315, 345)], GRAY, dash="6 5")
    s.box(305, 470, 170, 75, ["输出使能 = 1"], ORANGE, size=22)
    s.arrow([(390, 470), (390, 420)], ORANGE)
    s.box(815, 290, 160, 130, ["输入单元", "Capture"], TEAL, size=23)
    s.box(1010, 275, 180, 140, ["功能逻辑", "引脚保持输入"], GRAY, size=22)
    s.arrow([(975, 345), (1010, 345)], GRAY, dash="6 5")
    s.arrow([(465, 355), (815, 355)], ORANGE, width=4)
    s.label(640, 330, "待测信号 n0", 25, ORANGE)
    s.box(525, 410, 230, 190, ["驱动 1 时的响应", "正常连接：1", "固定为 0：0", "比较结果可检出差异"], ORANGE, size=20)
    s.text(815, 500, "信号稳定后再捕获", 23, color=TEAL)
    s.box(185, 655, 290, 85, ["A 的 BSR"], BLUE)
    s.box(805, 655, 290, 85, ["B 的 BSR"], BLUE)
    s.arrow([(330, 655), (330, 580)], PURPLE)
    s.arrow([(950, 655), (950, 580)], PURPLE)
    s.text(64, 675, "TDI", 24, color=BLUE, bold=True)
    s.arrow([(65, 700), (185, 700)], BLUE)
    s.arrow([(475, 700), (805, 700)], BLUE)
    s.text(1165, 675, "TDO", 24, color=BLUE, bold=True)
    s.arrow([(1095, 700), (1215, 700)], BLUE)
    s.label(640, 675, "串行扫描数据", 22, BLUE)
    s.text(65, 802, "蓝色：扫描数据", 22, color=BLUE)
    s.text(450, 802, "橙色：测试信号与使能", 22, color=ORANGE)
    s.text(900, 802, "紫色：寄存器访问", 22, color=PURPLE)
    s.footer("TCK 与 TMS 共同控制两颗芯片的 TAP；本图采用输入固定为 0 的数字故障模型。")
    return s.save()


def daisy_chain():
    s = Svg("07_daisy_chain", "图 07  两颗芯片串联时的扫描位序",
            "物理顺序为 TDI → A → B → TDO；发送时先放置靠近 TDO 的器件数据。", height=930)
    s.panel(65, 160, 1150, 255, "IR 扫描：A 的 4 bit 与 B 的 5 bit 共同参与", PURPLE)
    s.box(270, 225, 240, 100, ["A：4 bit IR", "指令 1010"], BLUE)
    s.box(730, 225, 240, 100, ["B：5 bit IR", "BYPASS 11111"], BLUE)
    s.text(90, 255, "TDI", 24, color=BLUE, bold=True)
    s.arrow([(90, 280), (270, 280)], BLUE)
    s.arrow([(510, 280), (730, 280)], BLUE)
    s.arrow([(970, 280), (1185, 280)], BLUE)
    s.text(1110, 255, "TDO", 24, color=BLUE, bold=True)
    s.box(135, 350, 1010, 45, ["输入时间顺序：1 1 1 1 1  |  0 1 0 1     （先 B，后 A）"], PURPLE, size=22)
    s.panel(65, 455, 1150, 255, "DR 扫描：A 的 8 bit 数据与 B 的 1 bit BYPASS", TEAL)
    s.box(270, 520, 240, 100, ["A：8 bit DR", "写入 0xA5"], TEAL)
    s.box(730, 520, 240, 100, ["B：1 bit BYPASS", "写入 0"], TEAL)
    s.text(90, 550, "TDI", 24, color=BLUE, bold=True)
    s.arrow([(90, 575), (270, 575)], BLUE)
    s.arrow([(510, 575), (730, 575)], BLUE)
    s.arrow([(970, 575), (1185, 575)], BLUE)
    s.text(1110, 550, "TDO", 24, color=BLUE, bold=True)
    s.box(135, 645, 1010, 45, ["输入时间顺序：0  |  1 0 1 0 0 1 0 1     （先 B，后 A）"], TEAL, size=22)
    s.box(120, 755, 450, 100, ["IR：9 + 6 = 15 TCK", "SIR 9 TDI (15F);"], PURPLE)
    s.box(660, 755, 450, 100, ["DR：9 + 5 = 14 TCK", "SDR 9 TDI (14A);"], TEAL)
    s.footer("各器件从最低位开始传输；BYPASS 仅改变 DR 长度，B 的 IR 仍为 5 bit。")
    return s.save()


def main():
    return [architecture(), capture_shift_update(), board_extest(), daisy_chain()]


if __name__ == "__main__":
    import json
    print(json.dumps(main(), ensure_ascii=False, indent=2))
