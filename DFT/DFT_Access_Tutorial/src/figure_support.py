"""Shared SVG drawing primitives with text measurement and layout checks."""
from pathlib import Path
from html import escape
import json
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
INK = "#17324D"
GRAY = "#50657A"
BLUE = "#145DA0"
TEAL = "#007F7A"
PURPLE = "#7251A2"
ORANGE = "#B75D11"
RED = "#B93D48"
LIGHT = {BLUE: "#EAF3FC", TEAL: "#E4F5F1", PURPLE: "#F0EBF8",
         ORANGE: "#FFF2DF", RED: "#FCEBED", GRAY: "#F0F4F8", INK: "#EDF2F6"}


def width_of(text, size=24, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size).getlength(text)


class Svg:
    def __init__(self, name, title, subtitle="", width=1280, height=800):
        self.name, self.width, self.height = name, width, height
        self.parts, self.text_records, self.boxes = [], [], []
        self.title, self.subtitle = title, subtitle
        self.rect(0, 0, width, height, "#FFFFFF", "none", 0)
        self.rect(0, 0, 12, height, BLUE, "none", 0)
        self.text(44, 57, title, 32, bold=True)
        if subtitle:
            self.text(44, 94, subtitle, 21, color=GRAY)
        self.line([(44, 115), (width-44, 115)], "#CCD8E3", 1.5)

    def rect(self, x, y, w, h, fill="#FFF", stroke=GRAY, radius=12, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"{extra}/>')

    def text(self, x, y, text, size=24, color=INK, bold=False, anchor="start"):
        text = str(text)
        if "\n" in text:
            for index, line in enumerate(text.splitlines()):
                self.text(x, y + index*(size+10), line, size, color, bold, anchor)
            return
        w = width_of(text, size, bold)
        left = x if anchor == "start" else x-w/2 if anchor == "middle" else x-w
        self.text_records.append({"text": text, "x": left, "y": y-size, "width": w, "height": size+5})
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(text)}</text>')

    def label(self, x, y, text, size=21, color=GRAY, anchor="middle"):
        w = width_of(str(text), size)
        left = x-w/2 if anchor == "middle" else x if anchor == "start" else x-w
        self.rect(left-5, y-size-2, w+10, size+9, "#FFFFFF", "none", 3)
        self.text(x, y, text, size, color, anchor=anchor)

    def box(self, x, y, w, h, lines, color=BLUE, size=24, fill=None):
        self.rect(x, y, w, h, fill or LIGHT.get(color, "#F0F4F8"), color)
        if isinstance(lines, str):
            lines = lines.split("\n")
        line_h = size+12
        first_y = y+(h-len(lines)*line_h)/2+size+3
        for index, line in enumerate(lines):
            assert width_of(line, size, index==0) <= w-20, (self.name, line, w)
            self.text(x+w/2, first_y+index*line_h, line, size, bold=index==0, anchor="middle")
        self.boxes.append({"x": x, "y": y, "w": w, "h": h, "labels": lines})

    def panel(self, x, y, w, h, title, color=GRAY):
        self.rect(x, y, w, h, LIGHT.get(color, "#F0F4F8"), color, 16)
        self.text(x+20, y+36, title, 24, color, True)

    def line(self, points, color=GRAY, width=2.5, dash=None):
        coords = " ".join(f"{x},{y}" for x, y in points)
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{extra}/>')

    def arrow(self, points, color=BLUE, width=3, dash=None):
        coords = " ".join(f"{x},{y}" for x,y in points)
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        key = color.replace("#", "c")
        self.parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" marker-end="url(#{key})"{extra}/>')

    def dot(self, x, y, color=BLUE, radius=4):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>')

    def footer(self, text):
        self.text(44, self.height-28, text, 19, GRAY)

    def save(self):
        for rec in self.text_records:
            assert rec["x"] >= 8 and rec["y"] >= 0, (self.name, rec)
            assert rec["x"]+rec["width"] <= self.width-8, (self.name, rec)
            assert rec["y"]+rec["height"] <= self.height-8, (self.name, rec)
        defs = []
        for color in [INK, GRAY, BLUE, TEAL, PURPLE, ORANGE, RED, "#CCD8E3"]:
            key = color.replace("#", "c")
            defs.append(f'<marker id="{key}" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto" markerUnits="userSpaceOnUse"><path d="M 0 0 L 10 4 L 0 8 Z" fill="{color}"/></marker>')
        body = '\n'.join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
               f'width="{self.width}" height="{self.height}" role="img" aria-labelledby="title desc">'
               f'<title id="title">{escape(self.title)}</title><desc id="desc">{escape(self.subtitle)}</desc>'
               f'<defs>{"".join(defs)}</defs><g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif">{body}</g></svg>')
        (ROOT / "assets" / "svg").mkdir(parents=True, exist_ok=True)
        (ROOT / "assets" / "svg" / (self.name + ".svg")).write_text(svg)
        return {"file": self.name + ".svg", "title": self.title,
                "width": self.width, "height": self.height,
                "texts": len(self.text_records), "boxes": len(self.boxes)}
