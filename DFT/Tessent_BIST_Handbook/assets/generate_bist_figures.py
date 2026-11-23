#!/usr/bin/env python3
"""Generate editable BIST teaching figures using SVG text and vector objects."""
from __future__ import annotations
from pathlib import Path
import html
import json

ROOT = Path(__file__).resolve().parent
INK = "#19374a"
TEAL = "#126b74"
BLUE = "#245b9b"
ORANGE = "#ad641f"
PALE = "#eef5f8"


class Figure:
    def __init__(self, title, subtitle, height):
        self.height = height
        self.items = []
        self.texts = []
        self.title = title
        self.items.append('<rect width="1440" height="%s" fill="white"/>' % height)
        self.text(60, 52, title, 30, weight="700")
        self.text(60, 88, subtitle, 18, color="#526b7a")

    def text(self, x, y, value, size=20, color=INK, anchor="start", weight="400"):
        self.texts.append(dict(x=x, y=y, text=value, size=size, anchor=anchor))
        self.items.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{html.escape(value)}</text>')

    def rect(self, x, y, w, h, fill=PALE, stroke="#b7cbd6", radius=12):
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    def box(self, x, y, w, h, title, lines=(), fill=PALE):
        self.rect(x,y,w,h,fill)
        base = y + 34 if lines else y + h/2 + 7
        self.text(x+w/2,base,title,23,anchor="middle",weight="700")
        for i,line in enumerate(lines):
            self.text(x+w/2,base+30*(i+1),line,18,anchor="middle")

    def arrow(self, points, color=TEAL, dashed=False):
        path="M "+" L ".join(f"{x} {y}" for x,y in points)
        dash=' stroke-dasharray="7 6"' if dashed else ''
        marker = "blue" if color == BLUE else "teal"
        self.items.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="3"{dash} marker-end="url(#{marker})"/>')

    def line(self, points, color="#9bb2c0", width=2):
        path="M "+" L ".join(f"{x} {y}" for x,y in points)
        self.items.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}"/>')

    def save(self, relative):
        p=ROOT/relative
        p.parent.mkdir(parents=True,exist_ok=True)
        defs=''.join(f'<marker id="{name}" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0 0 L9 4.5 L0 9 Z" fill="{color}"/></marker>' for name,color in (("teal",TEAL),("blue",BLUE)))
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="{self.height}" viewBox="0 0 1440 {self.height}" role="img"><title>{html.escape(self.title)}</title><defs>{defs}</defs><g font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif">'+''.join(self.items)+'</g></svg>'
        p.write_text(svg,encoding="utf-8")
        return dict(file=relative,title=self.title,width=1440,height=self.height,texts=self.texts)


def main():
    figures=[]
    f=Figure("BIST 的访问、执行与结果管理", "MBIST 与 LBIST 共享系统控制需求，分别执行存储器和逻辑测试。",1010)
    f.box(480,120,480,85,"测试机或片上主控",["写入配置 · 启动 · 读取结果"])
    f.box(480,255,480,85,"测试访问与模式选择",["TAP / IJTAG / 项目系统接口"])
    f.box(130,425,460,100,"MemoryBIST 控制器",["地址 · March 操作 · 数据背景"])
    f.box(850,425,460,100,"LogicBIST 控制器",["PRPG · 移位 · 捕获 · 图形计数"])
    f.box(130,600,460,100,"存储器接口与 SRAM",["施加读写 · 处理延迟 · 比较数据"])
    f.box(850,600,460,100,"扫描结构与被测逻辑",["装入刺激 · 捕获响应 · MISR 累积"])
    f.box(480,800,480,90,"完成状态与测试结果",["比较错误 / 签名 / 诊断记录"])
    f.arrow([(720,205),(720,255)])
    f.arrow([(720,340),(720,380),(360,380),(360,425)])
    f.arrow([(720,340),(720,380),(1080,380),(1080,425)])
    f.arrow([(360,525),(360,600)]); f.arrow([(1080,525),(1080,600)])
    f.arrow([(360,700),(360,845),(480,845)])
    f.arrow([(1080,700),(1080,845),(960,845)])
    f.rect(60,930,1320,50,fill="#faf2e9")
    f.text(720,963,"贯穿各阶段：时钟、复位、输出隔离、电源状态、超时与功能恢复",19,anchor="middle")
    figures.append(f.save("common/01_bist_system.svg"))

    f=Figure("联合工程的阶段依赖", "实际设计标识和数据库由项目确定；每一阶段读取上一阶段保存的设计及测试信息。",1330)
    f.box(480,120,480,85,"原始 RTL 与项目库",["设计层次 · 测试库 · 存储器 TCD"])
    f.box(100,285,500,100,"MBIST 规划与生成",["宏识别 · 分组 · 算法 · MemoryInterface"])
    f.box(840,285,500,100,"LBIST / Hybrid IP 规划与生成",["LogicBist · EDT · OCC · 测试访问"])
    f.box(480,465,480,85,"包含测试 IP 的 RTL 状态",["保存设计、ICL 和阶段标识"])
    f.box(480,625,480,85,"项目综合",["时序库 · 功能模式与测试模式约束"])
    f.box(480,785,480,85,"门级测试点与扫描处理",["测试点 · X-bounding · 扫描连接"])
    f.box(100,965,500,100,"LBIST 故障分析",["测试过程 · 故障集合 · 覆盖率 · PatDB"])
    f.box(840,965,500,100,"MBIST 测试图形",["存储器算法 · 完整地址验证"])
    f.box(480,1175,480,100,"顶层测试与结果检查",["IJTAG 图形 · 仿真 · 签名 · 恢复"])
    f.arrow([(720,205),(720,245),(350,245),(350,285)])
    f.arrow([(720,205),(720,245),(1090,245),(1090,285)])
    f.arrow([(350,385),(350,505),(480,505)])
    f.arrow([(1090,385),(1090,505),(960,505)])
    f.arrow([(720,550),(720,625)]);f.arrow([(720,710),(720,785)])
    f.arrow([(720,870),(720,920),(350,920),(350,965)])
    f.arrow([(720,870),(720,920),(1090,920),(1090,965)])
    f.arrow([(350,1065),(350,1220),(480,1220)])
    f.arrow([(1090,1065),(1090,1220),(960,1220)])
    figures.append(f.save("common/02_integrated_flow.svg"))

    f=Figure("LBIST 的刺激与响应结构", "横向箭头表示扫描移位数据；捕获阶段使用组合逻辑产生新的扫描单元状态。",950)
    f.box(350,130,740,90,"控制器与测试时钟",["初始化 · scan_enable · PRPG 使能 · MISR 使能 · done"])
    f.box(45,370,210,100,"PRPG",["种子与线性反馈"])
    f.box(305,370,210,100,"Phase Shifter",["异或组合"])
    f.rect(580,290,300,265,fill="#eaf4f0")
    f.text(730,330,"并行扫描链",23,anchor="middle",weight="700")
    f.rect(610,355,240,55,fill="white"); f.text(730,390,"c0[3:0]",22,anchor="middle")
    f.rect(610,445,240,55,fill="white"); f.text(730,480,"c1[3:0]",22,anchor="middle")
    f.box(945,370,195,100,"响应压缩",["可选空间压缩"])
    f.box(1190,370,205,100,"MISR",["时间压缩"])
    f.box(545,700,370,110,"被测组合逻辑",["x → n", "捕获沿写入扫描单元"])
    f.arrow([(255,420),(305,420)]); f.arrow([(515,420),(580,420)])
    f.arrow([(880,420),(945,420)]); f.arrow([(1140,420),(1190,420)])
    f.arrow([(650,555),(650,700)],BLUE);f.text(610,630,"Q",20,color=BLUE)
    f.arrow([(810,700),(810,555)],BLUE);f.text(835,630,"D",20,color=BLUE)
    f.text(150,510,"每个装载周期前进",18,anchor="middle")
    f.text(1290,510,"仅累积有效响应",18,anchor="middle")
    f.rect(60,860,1320,50,fill="#faf2e9")
    f.text(720,893,"本书模型：2 × 4 位链直接注入 8 位 MISR；首次装载不压缩，最后响应完整卸载。",19,anchor="middle")
    figures.append(f.save("lbist/01_lbist_architecture.svg"))

    f=Figure("两个图形的移位与捕获时序", "示例链长 L=4，每图形捕获一次；14 个执行周期包含第一次装载和最后卸载。",790)
    left=230; unit=78
    for i in range(14): f.text(left+unit*(i+.5),147,str(i+1),18,anchor="middle")
    f.text(60,147,"执行周期",20,weight="700")
    for start,length,label,fill in [(0,4,"装载图形 0","#e8f3f5"),(4,1,"捕获 0","#f8e7d4"),(5,4,"卸载响应 0 / 装载图形 1","#e8f3f5"),(9,1,"捕获 1","#f8e7d4"),(10,4,"卸载响应 1","#e9eef8")]:
        f.rect(left+unit*start,177,unit*length,70,fill=fill,radius=3)
        if length==1:
            f.text(left+unit*(start+.5),205,"捕获",17,anchor="middle")
            f.text(left+unit*(start+.5),231,label[-1],17,anchor="middle")
        else:f.text(left+unit*(start+length/2),219,label,18,anchor="middle")
    def wave(label,y,values,color):
        f.text(60,y+9,label,19)
        points=[]
        for i,val in enumerate(values):
            yy=y-22 if val else y+22
            if i: points.append((left+i*unit,yy))
            else: points.append((left,yy))
            points.append((left+(i+1)*unit,yy))
        f.line(points,color,3)
        for i in range(15): f.line([(left+i*unit,y-30),(left+i*unit,y+30)],"#e7edf1",1)
    shift=[1]*4+[0]+[1]*4+[0]+[1]*4
    wave("scan_enable",310,shift,TEAL)
    wave("PRPG 前进",410,[1]*4+[0]+[1]*4+[0]+[0]*4,BLUE)
    wave("MISR 更新",510,[0]*5+[1]*4+[0]+[1]*4,ORANGE)
    wave("功能捕获",610,[0]*4+[1]+[0]*4+[1]+[0]*4,BLUE)
    f.rect(60,700,1320,52,fill="#faf2e9")
    f.text(720,734,"MISR 使用移位沿之前的扫描输出；第 14 个周期完成后保持最终签名并置 done。",19,anchor="middle")
    figures.append(f.save("lbist/02_shift_capture_timing.svg"))

    f=Figure("四位线性状态更新", "状态按 bit 3 到 bit 0 显示；右侧输入 r0 注入 bit 0，r1 注入 bit 2。",800)
    f.box(70,130,610,78,"LFSR：反馈常数 0011")
    f.box(760,130,610,78,"MISR：线性反馈加响应注入")
    left=["s3′ = s2","s2′ = s1","s1′ = s0 ⊕ s3","s0′ = s3"]
    right=["m3′ = m2","m2′ = m1 ⊕ r1","m1′ = m0 ⊕ m3","m0′ = m3 ⊕ r0"]
    for i in range(4):
        y=255+i*94
        f.rect(70,y,610,65,fill="#f3f7fa");f.text(375,y+43,left[i],27,anchor="middle")
        f.rect(760,y,610,65,fill="#eef6f3" if i in (1,3) else "#f3f7fa");f.text(1065,y+43,right[i],27,anchor="middle")
    f.text(375,695,"例：1000 → 0011",23,anchor="middle",weight="700")
    f.text(1065,695,"初值 0；四周期示例 0 → 1 → 6 → 9 → 1",21,anchor="middle",weight="700")
    f.text(720,756,"所有右端状态位均取时钟沿之前的值；异或运算在 GF(2) 中进行。",19,anchor="middle")
    figures.append(f.save("lbist/03_register_updates.svg"))

    f=Figure("控制、观察与未知值处理", "不同电路改变不同的测试条件；每项修改均需要重新检查故障检测和功能模式。",1070)
    f.rect(60,130,1320,235,fill="#f4f8fa")
    f.text(90,172,"控制测试点：改变内部节点的可控性",23,weight="700")
    f.box(90,220,270,75,"功能值 / 测试值")
    f.box(475,220,250,75,"测试模式选择")
    f.box(840,220,430,75,"目标节点与后续逻辑")
    f.arrow([(360,258),(475,258)]);f.arrow([(725,258),(840,258)])
    f.rect(60,405,1320,270,fill="#f3f8f4")
    f.text(90,447,"观察测试点：把内部差异带到响应输出",23,weight="700")
    f.box(90,510,270,75,"内部节点 z")
    f.box(475,485,330,75,"功能输出 y = z AND e")
    f.box(475,585,330,60,"观察寄存器")
    f.box(970,585,300,60,"扫描 / 响应压缩")
    f.arrow([(360,545),(410,545),(410,522),(475,522)])
    f.arrow([(360,545),(410,545),(410,615),(475,615)])
    f.arrow([(805,615),(970,615)])
    f.rect(60,715,1320,290,fill="#fbf5ed")
    f.text(90,757,"未知值处理：限定来源或屏蔽响应",23,weight="700")
    f.box(90,825,250,80,"未知值来源",["存储器 / 异步接口"])
    f.box(420,825,270,80,"X-bounding",["测试模式选择已知值"])
    f.box(770,825,230,80,"被测逻辑",["产生响应"])
    f.box(1080,825,250,80,"响应屏蔽与 MISR",["按有效通道累积"])
    f.arrow([(340,865),(420,865)]); f.arrow([(690,865),(770,865)]); f.arrow([(1000,865),(1080,865)])
    f.text(720,966,"X-bounding 作用于来源或边界；响应屏蔽决定哪些观察值进入签名。",19,anchor="middle")
    figures.append(f.save("lbist/04_testability_and_x.svg"))
    (ROOT/"bist_figures_manifest.json").write_text(json.dumps({"figures":figures},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Generated {len(figures)} editable SVG figures.")


if __name__ == "__main__":
    main()
