"""Draw the IJTAG network and description-language tutorial figures."""
from figure_support import Svg, BLUE, TEAL, PURPLE, ORANGE, GRAY, INK


def sib_figure():
    s = Svg("11_ijtag_sib", "11  SIB 如何选择一个扫描子段",
            "数据移位期间保持原通路；Update 后应用新的选择值。", height=1000)
    s.panel(44, 145, 1192, 440, "内部结构：本例 SIB 自身保留在有效通路中", BLUE)
    s.text(65, 248, "TDI", 22, BLUE)
    s.box(120, 260, 180, 80, ["移位存储", "s_shift"], BLUE, 23)
    s.box(490, 260, 250, 80, ["仪器数据寄存器", "TDR"], TEAL, 23)
    s.box(940, 260, 150, 80, ["ScanMux", "通路选择"], ORANGE, 22)
    s.text(1145, 285, "TDO", 22, BLUE)
    s.arrow([(65,300),(120,300)])
    s.arrow([(300,300),(490,300)])
    s.dot(380,300)
    s.arrow([(740,300),(940,300)], TEAL)
    s.arrow([(1090,300),(1200,300)])
    s.arrow([(380,300),(380,215),(1015,215),(1015,260)], ORANGE)
    s.label(690,205,"选择 0：绕过 TDR",22,ORANGE)
    s.label(835,285,"选择 1",21,TEAL)
    s.box(120,440,180,90,["更新存储", "s_update"],PURPLE,23)
    s.arrow([(210,340),(210,440)],PURPLE)
    s.label(210,395,"Update",21,PURPLE)
    s.arrow([(300,485),(1015,485),(1015,340)],PURPLE)
    s.label(650,470,"保持选择值，直到下一次 Update",22,PURPLE)
    s.text(425,555,"子段的 Capture / Shift / Update 使能同时受选择条件控制",21,GRAY)
    s.panel(44,620,570,245,"SIB = 0：有效长度为 1 位",ORANGE)
    s.box(205,710,190,75,["SIB 控制位"],BLUE,23)
    s.text(80,700,"TDI",20,BLUE)
    s.text(520,700,"TDO",20,BLUE)
    s.arrow([(85,748),(205,748)])
    s.arrow([(395,748),(555,748)],ORANGE)
    s.text(140,830,"TDR 未进入当前串行通路",22,GRAY)
    s.panel(650,620,586,245,"SIB = 1：有效长度为 1 + N 位",TEAL)
    s.box(745,710,145,75,["SIB"],BLUE,23)
    s.box(965,710,180,75,["TDR：N 位"],TEAL,23)
    s.arrow([(690,748),(745,748)])
    s.arrow([(890,748),(965,748)],TEAL)
    s.arrow([(1145,748),(1200,748)],TEAL)
    s.text(700,830,"选中通路后可配置仪器或读取状态",22,GRAY)
    s.text(70,920,"MBIST / LBIST 使用各自的执行时钟；SIB 控制扫描访问。",25,bold=True)
    s.footer("本图给出一种教学结构。具体网络的位数、复位值和使能连接应根据实际实现计算。")
    return s.save()


def reconfiguration_figure():
    s = Svg("12_sib_reconfiguration", "12  先用旧通路移位，再更新新通路",
            "物理顺序从 TDI 到 TDO；串行输入先送入最终靠近 TDO 的字段。", height=1090)
    s.panel(44,150,1192,205,"① 复位后：本次扫描只经过两个 SIB",BLUE)
    s.text(86,265,"TDI",22,BLUE)
    s.box(280,235,210,80,["SIB_M = 0"],BLUE,24)
    s.box(770,235,210,80,["SIB_L = 0"],PURPLE,24)
    s.arrow([(155,275),(280,275)])
    s.arrow([(490,275),(770,275)])
    s.arrow([(980,275),(1120,275)])
    s.text(1140,282,"TDO",22,BLUE)
    s.label(630,258,"长度 2 位",22,GRAY)
    s.arrow([(640,355),(640,400)],ORANGE)
    s.box(240,400,800,95,["按时间移入：0 → 1", "Update：SIB_L = 0，SIB_M = 1"],ORANGE,24)
    s.arrow([(640,495),(640,540)],ORANGE)
    s.panel(44,540,1192,210,"② Update 后：MBIST 的 8 位寄存器进入下一次扫描",TEAL)
    s.box(170,630,165,75,["SIB_M = 1"],BLUE,22)
    s.box(420,630,235,75,["M[7:0]：8 位"],TEAL,23)
    s.box(745,630,165,75,["SIB_L = 0"],PURPLE,22)
    s.arrow([(90,668),(170,668)])
    s.arrow([(335,668),(420,668)],TEAL)
    s.arrow([(655,668),(745,668)],TEAL)
    s.arrow([(910,668),(1140,668)])
    s.label(1035,650,"长度 10 位",22,GRAY)
    s.panel(44,790,1192,220,"③ 下一次写入 M = 0xA5，同时保持两个 SIB 的选择",TEAL)
    destinations = ["SIB_L"] + [f"M[{i}]" for i in range(8)] + ["SIB_M"]
    values = [0,1,0,1,0,0,1,0,1,1]
    x = 120
    for idx,(dest,value) in enumerate(zip(destinations,values)):
        color = PURPLE if idx==0 else BLUE if idx==9 else TEAL
        s.box(x,860,100,56,[dest],color,20)
        s.text(x+50,955,str(value),26,color,bold=True,anchor="middle")
        x += 105
    s.text(120,985,"时间先后：从左向右",20,GRAY)
    s.footer("关闭分支同样先使用旧长度完成移位；新的较短通路从 Update 之后生效。")
    return s.save()


def hierarchy_figure():
    s = Svg("13_hierarchical_network", "13  分层 SIB 逐级展开访问通路",
            "上层关闭时绕过整个下层；下层配置位可见后，才能通过后续扫描修改。", height=1100)
    s.panel(44,150,1192,240,"上层结构：SIB_H 决定是否插入下层网络",BLUE)
    s.box(170,255,180,80,["SIB_H"],BLUE,24)
    s.box(520,255,340,80,["下层网络", "包含 MBIST 与 LBIST 分支"],TEAL,22)
    s.box(1000,255,150,80,["ScanMux"],ORANGE,22)
    s.arrow([(85,295),(170,295)])
    s.arrow([(350,295),(520,295)])
    s.dot(430,295)
    s.arrow([(860,295),(1000,295)],TEAL)
    s.arrow([(1150,295),(1205,295)])
    s.arrow([(430,295),(430,220),(1075,220),(1075,255)],ORANGE)
    s.label(740,210,"SIB_H = 0：整体绕过",21,ORANGE)
    s.text(70,355,"TDI",21,BLUE)
    s.text(1160,355,"TDO",21,BLUE)
    s.panel(44,440,1192,250,"下层物理顺序：图示为两个仪器分支均打开的情形",TEAL)
    s.box(165,545,170,80,["SIB_M"],BLUE,24)
    s.box(425,545,180,80,["M：8 位"],TEAL,24)
    s.box(695,545,170,80,["SIB_L"],PURPLE,24)
    s.box(955,545,180,80,["L：5 位"],PURPLE,24)
    s.arrow([(90,585),(165,585)])
    s.arrow([(335,585),(425,585)],TEAL)
    s.arrow([(605,585),(695,585)],TEAL)
    s.arrow([(865,585),(955,585)],PURPLE)
    s.arrow([(1135,585),(1205,585)],PURPLE)
    s.text(100,660,"各仪器分支关闭时，绕过对应数据寄存器；下层的串行顺序保持明确。",21,GRAY)
    s.text(65,755,"从复位状态访问 MBIST：每次 Update 展开下一层",25,bold=True)
    s.box(65,805,300,140,["初始状态", "只见 SIB_H", "有效长度 1 位"],BLUE,24)
    s.box(490,805,300,140,["打开 SIB_H", "下层两个 SIB 可见", "有效长度 3 位"],TEAL,24)
    s.box(915,805,300,140,["再打开 SIB_M", "M 的 8 位可见", "有效长度 11 位"],PURPLE,24)
    s.arrow([(365,875),(490,875)],ORANGE)
    s.arrow([(790,875),(915,875)],ORANGE)
    s.label(427,855,"Update",20,ORANGE)
    s.label(852,855,"Update",20,ORANGE)
    s.text(80,1010,"最后一步保持 SIB_L = 0，因此长度为 1 + 2 + 8 = 11 位。",24,GRAY)
    s.footer("本图的层次实例另含一个上层 SIB_H；第 06 章平面网络的两个根部 SIB 长度独立计算。")
    return s.save()


def language_figure():
    s = Svg("14_icl_pdl_flow", "14  ICL 与 PDL 如何形成具体测试访问",
            "结构描述与仪器操作由软件工具处理；生成结果再由测试设备执行。", height=1080)
    s.box(55,160,350,145,["ICL", "寄存器、选择条件", "模块与实例连接"],BLUE,25)
    s.box(465,160,350,145,["RTL / 网表", "实际访问电路", "捕获与更新行为"],TEAL,25)
    s.box(875,160,350,145,["PDL", "配置、读取、比较", "等待与操作顺序"],PURPLE,25)
    s.box(240,405,450,120,["网络一致性检查", "比较 ICL 与实现结构"],TEAL,25)
    s.box(780,405,445,120,["访问序列转换", "结合仪器操作与当前状态"],PURPLE,25)
    s.arrow([(230,305),(230,355),(350,355),(350,405)],BLUE)
    s.arrow([(640,305),(640,355),(565,355),(565,405)],TEAL)
    s.arrow([(1050,305),(1050,405)],PURPLE)
    s.arrow([(690,465),(780,465)],TEAL)
    s.box(310,630,660,120,["具体访问序列", "TMS / TDI、TDO 比较和等待"],ORANGE,26)
    s.arrow([(1002,525),(1002,580),(640,580),(640,630)],PURPLE)
    s.box(310,850,660,120,["外部执行器与芯片入口", "选择并访问 MBIST、LBIST 等资源"],BLUE,26)
    s.arrow([(640,750),(640,850)],ORANGE)
    s.label(640,805,"执行已生成的操作",22,ORANGE)
    s.footer("ICL 和 PDL 是描述文件；片上功能由访问电路、测试控制器和目标测试资源实现。")
    return s.save()


def main():
    return [sib_figure(), reconfiguration_figure(), hierarchy_figure(), language_figure()]


if __name__ == "__main__":
    import json
    print(json.dumps(main(), ensure_ascii=False, indent=2))
