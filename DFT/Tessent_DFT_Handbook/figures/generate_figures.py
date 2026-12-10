#!/usr/bin/env python3
"""Create editable SVG teaching diagrams with Simplified Chinese fonts and export PNGs."""
from html import escape
from pathlib import Path
import shutil
import subprocess
import tempfile

BASE = Path(__file__).resolve().parent
INK = "#183146"
MUTED = "#466174"
LINE = "#557388"
BG = "#f6f9fc"
ZH_FONT_STACK = "'Noto Sans CJK SC', 'Source Han Sans SC', 'PingFang SC', 'Microsoft YaHei', 'WenQuanYi Micro Hei', sans-serif"
PALETTES = {
    "blue": ("#e5f3fd", "#2678aa"),
    "teal": ("#e4f6f2", "#148678"),
    "gold": ("#fff3dc", "#af7722"),
    "gray": ("#eef2f7", "#627489"),
    "violet": ("#f2edfb", "#765aa6"),
}


def render_svg_to_png(svg_path: Path, width: int, height: int, scale: float = 1.5) -> None:
    """Render an SVG with explicit zh-CN Simplified Chinese font selection to PNG."""
    png_path = svg_path.with_suffix(".png")
    try:
        import weasyprint
    except ImportError:
        weasyprint = None

    if weasyprint is not None and shutil.which("pdftoppm"):
        svg_text = svg_path.read_text(encoding="utf-8")
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
@page {{
  size: {width}px {height}px;
  margin: 0;
}}
html, body {{
  margin: 0;
  padding: 0;
  width: {width}px;
  height: {height}px;
  overflow: hidden;
  font-family: "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
  font-variant-east-asian: simplified;
}}
svg {{
  display: block;
  width: {width}px;
  height: {height}px;
}}
</style>
</head>
<body>{svg_text}</body>
</html>"""
        with tempfile.TemporaryDirectory(prefix="svg2png_") as tmp:
            pdf_file = Path(tmp) / "page.pdf"
            out_prefix = Path(tmp) / "page"
            weasyprint.HTML(string=html, base_url=str(svg_path.parent)).write_pdf(str(pdf_file))
            dpi = int(round(96 * scale))
            subprocess.run(
                ["pdftoppm", "-png", "-r", str(dpi), "-singlefile", str(pdf_file), str(out_prefix)],
                check=True,
                capture_output=True,
            )
            png_path.write_bytes((Path(tmp) / "page.png").read_bytes())
        return

    if shutil.which("rsvg-convert"):
        env = {"LANG": "zh_CN.UTF-8", "LC_ALL": "zh_CN.UTF-8"}
        subprocess.run(
            ["rsvg-convert", "-z", str(scale), "-o", str(png_path), str(svg_path)],
            check=True,
            env={**__import__("os").environ, **env},
        )


class Figure:
    def __init__(self, name, title, subtitle, width=1100, height=500):
        self.path = BASE / name
        self.width, self.height = width, height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xml:lang="zh-CN" lang="zh-CN" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">',
            f'<title id="title">{escape(title)}</title>',
            "<defs>",
            f'<style>text {{ font-family: "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Microsoft YaHei", "WenQuanYi Micro Hei", sans-serif; font-variant-east-asian: simplified; }}</style>',
            "</defs>",
            f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="16" fill="{BG}" stroke="#d9e5ee"/>',
            f'<g xml:lang="zh-CN" font-family="{ZH_FONT_STACK}">',
        ]
        self.text(40, 53, title, 32, weight=700, anchor="start")
        self.text(40, 86, subtitle, 18, MUTED, anchor="start")

    def text(self, x, y, text, size=20, color=INK, weight=400, anchor="middle"):
        self.parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" font-family="{ZH_FONT_STACK}">{escape(text)}</text>'
        )

    def box(self, x, y, w, h, title, sub="", tone="blue"):
        fill, stroke = PALETTES[tone]
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        self.text(x+w/2, y+h/2+(6 if not sub else -4), title, 22, INK, 700)
        if sub:
            self.text(x+w/2, y+h/2+23, sub, 16, MUTED)

    def arrow(self, *points):
        import math
        pts = list(points)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1.0
        ux, uy = dx / dist, dy / dist
        # Shorten final segment slightly so line ends cleanly inside arrowhead base
        head_len = 11.0
        head_half_w = 5.2
        bx, by = x2 - ux * head_len, y2 - uy * head_len
        px, py = -uy * head_half_w, ux * head_half_w
        line_pts = pts[:-1] + [(round(bx + ux * 1.5, 2), round(by + uy * 1.5, 2))]
        points_string = " ".join(f"{x},{y}" for x, y in line_pts)
        self.parts.append(f'<polyline points="{points_string}" fill="none" stroke="{LINE}" stroke-width="2.2"/>')
        tri = f"{x2},{y2} {bx + px:.2f},{by + py:.2f} {bx - px:.2f},{by - py:.2f}"
        self.parts.append(f'<polygon points="{tri}" fill="{LINE}"/>')

    def save(self):
        self.path.write_text("\n".join(self.parts + ["</g>", "</svg>"]) + "\n", encoding="utf-8")
        render_svg_to_png(self.path, self.width, self.height)


def main():
    fig = Figure("01_scan.svg", "扫描单元如何装载和捕获",
                 "移位阶段选择扫描输入，捕获阶段选择功能数据；输出响应在移位更新前读取。", height=445)
    fig.box(60, 129, 185, 64, "扫描输入 SI", "移位时选择")
    fig.box(60, 219, 185, 64, "功能数据 D", "捕获时选择", "teal")
    fig.box(355, 165, 215, 88, "数据选择器", "控制信号为 scan_en", "gray")
    fig.box(665, 165, 195, 88, "触发器", "有效时钟沿更新", "gold")
    fig.arrow((245, 161), (295, 161), (295, 191), (355, 191))
    fig.arrow((245, 251), (315, 251), (315, 228), (355, 228))
    fig.arrow((570, 209), (665, 209))
    fig.arrow((860, 209), (996, 209))
    fig.text(980, 183, "Q / 链输出", 20)
    phases = [("移位装载", "scan_en = 1"), ("功能捕获", "scan_en = 0"), ("响应卸载", "scan_en = 1")]
    for n, (title, sub) in enumerate(phases):
        x = 70 + 335*n
        fig.box(x, 334, 265, 76, title, sub, "teal" if n == 1 else "blue")
        if n:
            fig.arrow((x-70, 372), (x, 372))
    fig.save()

    fig = Figure("02_architecture.svg", "芯片级 DFT 架构",
                 "分别规划测试数据通道、时钟脉冲控制与片上测试仪器访问路径。", height=493)
    columns = [60, 412, 773]
    rows = [
        (128, ("测试机通道", "外部扫描数据"), ("EDT 或直连", "解压与压缩"), ("扫描单元", "装载与响应")),
        (244, ("测试时钟与功能时钟", "外部低速或 PLL"), ("OCC 与时钟门控", "选择时钟及脉冲"), ("受测时钟域", "接收移位与捕获")),
        (360, ("器件测试访问口", "JTAG TAP"), ("IJTAG 访问网络", "SIB 与访问寄存器"), ("片上测试仪器", "MBIST / LBIST")),
    ]
    for idx, (y, *row) in enumerate(rows):
        tone = ("blue", "teal", "gold")[idx]
        for x, (title, sub) in zip(columns, row):
            fig.box(x, y, 242, 86, title, sub, tone)
        if idx == 0:
            fig.arrow((302, y+30), (412, y+30))
            fig.arrow((654, y+30), (773, y+30))
            fig.arrow((412, y+58), (302, y+58))
            fig.arrow((773, y+58), (654, y+58))
        else:
            fig.arrow((302, y+43), (412, y+43))
            fig.arrow((654, y+43), (773, y+43))
    fig.save()

    fig = Figure("03_flow.svg", "从工程输入到生产测试",
                 "各阶段通过 TSDB 传递设计数据，门级仿真与测试模式时序使用同一版本网表。", height=464)
    rows = [
        [(60, 135, "工程输入", "RTL、工艺库与架构", "gray"),
         (422, 135, "第一次 IP 插入", "MBIST、TAP 与边界扫描", "teal"),
         (784, 135, "第二次 IP 插入", "EDT、OCC 与可选 LBIST", "teal")],
        [(784, 296, "功能逻辑综合", "门级映射网表及描述", "gray"),
         (422, 296, "门级扫描插入", "扫描链、端点与模式", "blue"),
         (60, 296, "ATPG 与验证", "向量、仿真、时序及交付", "gold")],
    ]
    for row in rows:
        for x, y, t, s, tone in row:
            fig.box(x, y, 256, 94, t, s, tone)
    fig.arrow((316, 182), (422, 182))
    fig.arrow((678, 182), (784, 182))
    fig.arrow((912, 229), (912, 296))
    fig.arrow((784, 343), (678, 343))
    fig.arrow((422, 343), (316, 343))
    fig.text(40, 433, "平坦扫描基础实验直接从功能综合开始，使用无压缩扫描，不依赖前两次 IP 插入。", 18, MUTED, anchor="start")
    fig.save()

    fig = Figure("04_hierarchy.svg", "自顶向下规划，自底向上实现",
                 "先在芯片顶层确定资源与接口预算，再在子核内实现测试，最后完成芯片级验证。", height=462)
    fig.box(65, 125, 270, 86, "芯片级规划", "通道、时钟、功耗与接口")
    fig.box(407, 125, 270, 86, "子核级实现", "Wrapper、扫描链与核内 ATPG", "teal")
    fig.box(749, 125, 270, 86, "父层系统集成", "接入子核描述与访问网络", "gold")
    fig.arrow((335, 168), (407, 168))
    fig.arrow((677, 168), (749, 168))
    fig.box(749, 298, 270, 86, "芯片级验证", "分别验证核内与核外向量", "gold")
    fig.arrow((884, 211), (884, 298))
    fig.box(407, 298, 270, 86, "子核交付数据", "网表、TCD、灰盒与向量", "teal")
    fig.arrow((542, 211), (542, 298))
    fig.arrow((677, 340), (749, 340))
    fig.text(200, 330, "阶段不同，数据传递方向不同", 19, MUTED, 700)
    fig.text(200, 361, "规划由芯片下发至子核，实现结果由子核向上交付", 15, MUTED)
    fig.save()

    fig = Figure("05_c6.svg", "C6 规则的检查对象",
                 "同一个捕获时钟源在到达 CK 的同时，还可能通过组合路径改变数据端 D。", height=448)
    fig.box(58, 169, 188, 81, "时钟源 clk", "测试捕获脉冲")
    fig.box(394, 131, 246, 86, "组合逻辑与选择器", "导通关系取决于测试模式", "gold")
    fig.box(793, 174, 240, 116, "受影响触发器", "同时观察 D 与 CK", "teal")
    fig.arrow((246, 191), (394, 191))
    fig.arrow((640, 174), (730, 174), (730, 201), (793, 201))
    fig.arrow((246, 229), (319, 229), (319, 263), (793, 263))
    fig.text(711, 246, "CK", 18)
    fig.text(744, 158, "D", 18)
    fig.box(78, 330, 942, 79, "在当前测试模式下核查两条路径",
            "先检查选择控制是否稳定，再分析 D 与 CK 的到达时序，最后验证真实捕获过程。", "gray")
    fig.save()


if __name__ == "__main__":
    main()
