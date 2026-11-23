"""Draw the complete IEEE 1149.1 TAP state machine with labeled transitions."""
from pathlib import Path
from html import escape
import json
import xml.etree.ElementTree as ET

from figure_support import Svg, BLUE, TEAL, PURPLE, ORANGE, GRAY
from protocol_models import TAP


def main():
    s = Svg("03_tap_fsm", "图 03  IEEE 1149.1 TAP 完整状态机",
            "每个箭头对应一次 TCK 上升沿；左侧为 DR 扫描，右侧为 IR 扫描。",
            width=1600, height=1500)
    transitions = []

    def edge(source, target, bit, points, label):
        color = TEAL if bit == 0 else ORANGE
        assert TAP[source][bit] == target
        transitions.append((source, target, bit))
        s.parts.append(f'<g data-from="{escape(source)}" data-to="{escape(target)}" data-tms="{bit}">')
        s.line(points, "#FFFFFF", 9)
        s.arrow(points, color, width=3.2)
        s.label(label[0], label[1], str(bit), size=26, color=color)
        s.parts.append('</g>')

    # Long return paths use the outside margins and separate register ports.
    edge("Update-IR", "Run-Test/Idle", 0,
         [(1120, 1270), (1120, 1350), (60, 1350), (60, 250), (580, 250), (580, 280)],
         (1090, 1325))
    edge("Update-DR", "Run-Test/Idle", 0,
         [(310, 1230), (100, 1230), (100, 385), (370, 385), (370, 360)],
         (205, 1211))
    edge("Update-IR", "Select-DR-Scan", 1,
         [(1290, 1250), (1470, 1250), (1470, 380), (570, 380), (570, 410)],
         (1445, 1100))
    edge("Select-IR-Scan", "Test-Logic-Reset", 1,
         [(1290, 430), (1410, 430), (1410, 200), (970, 200)],
         (1385, 320))
    edge("Update-DR", "Select-DR-Scan", 1,
         [(650, 1250), (760, 1250), (760, 470), (650, 470)],
         (790, 1040))

    edge("Test-Logic-Reset", "Test-Logic-Reset", 1,
         [(970, 180), (1040, 180), (1040, 135), (850, 135), (850, 160)],
         (1065, 165))
    edge("Test-Logic-Reset", "Run-Test/Idle", 0,
         [(630, 200), (480, 200), (480, 280)], (505, 255))
    edge("Run-Test/Idle", "Run-Test/Idle", 0,
         [(310, 300), (250, 300), (250, 340), (310, 340)], (227, 330))
    edge("Run-Test/Idle", "Select-DR-Scan", 1,
         [(480, 360), (480, 410)], (505, 397))
    edge("Select-DR-Scan", "Select-IR-Scan", 1,
         [(650, 430), (950, 430)], (810, 413))

    for suffix, cx, left, right in [("DR", 480, 310, 650), ("IR", 1120, 950, 1290)]:
        select = f"Select-{suffix}-Scan"
        capture = f"Capture-{suffix}"
        shift = f"Shift-{suffix}"
        exit1 = f"Exit1-{suffix}"
        pause = f"Pause-{suffix}"
        exit2 = f"Exit2-{suffix}"
        update = f"Update-{suffix}"

        edge(select, capture, 0, [(cx, 490), (cx, 540)], (cx+26, 526))
        edge(capture, shift, 0, [(cx, 620), (cx, 670)], (cx+26, 656))
        edge(capture, exit1, 1,
             [(right, 580), (right+80, 580), (right+80, 820), (right, 820)],
             (right+42, 562))
        edge(shift, shift, 0,
             [(left, 695), (left-55, 695), (left-55, 735), (left, 735)],
             (left-82, 725))
        edge(shift, exit1, 1, [(cx, 750), (cx, 800)], (cx+26, 786))
        edge(exit1, pause, 0, [(cx, 880), (cx, 930)], (cx+26, 916))
        edge(exit1, update, 1,
             [(right, 860), (right+50, 860), (right+50, 1230), (right, 1230)],
             (right+25, 899))
        edge(pause, pause, 0,
             [(left, 955), (left-55, 955), (left-55, 995), (left, 995)],
             (left-82, 985))
        edge(pause, exit2, 1, [(cx, 1010), (cx, 1060)], (cx+26, 1046))
        edge(exit2, shift, 0,
             [(left, 1100), (left-130, 1100), (left-130, 780), (left+40, 780), (left+40, 750)],
             (left-100, 1082))
        edge(exit2, update, 1, [(cx, 1140), (cx, 1190)], (cx+26, 1176))

    states = [
        ("Test-Logic-Reset", 630, 160, "测试逻辑复位", PURPLE),
        ("Run-Test/Idle", 310, 280, "运行测试或空闲", PURPLE),
        ("Select-DR-Scan", 310, 410, "选择数据扫描", BLUE),
        ("Select-IR-Scan", 950, 410, "选择指令扫描", BLUE),
    ]
    translated = {"Capture": "捕获", "Shift": "移位", "Exit1": "第一出口",
                  "Pause": "暂停", "Exit2": "第二出口", "Update": "更新"}
    for suffix, x in [("DR", 310), ("IR", 950)]:
        for name, y in [("Capture", 540), ("Shift", 670), ("Exit1", 800),
                        ("Pause", 930), ("Exit2", 1060), ("Update", 1190)]:
            states.append((f"{name}-{suffix}", x, y, translated[name], BLUE))
    for name, x, y, chinese, color in states:
        s.parts.append(f'<g data-state="{escape(name)}">')
        s.box(x, y, 340, 80, [name, chinese], color, size=24)
        s.parts.append('</g>')

    s.arrow([(280, 1415), (390, 1415)], TEAL, width=3.2)
    s.text(415, 1423, "TMS = 0", 25, color=TEAL, bold=True)
    s.arrow([(820, 1415), (930, 1415)], ORANGE, width=3.2)
    s.text(955, 1423, "TMS = 1", 25, color=ORANGE, bold=True)
    s.footer("16 个状态，32 条转换。交叉处采用白色间隔分开线条；每条转换的目标由箭头确定。")

    expected = {(source, target, bit) for source, targets in TAP.items()
                for bit, target in enumerate(targets)}
    assert len(states) == 16 and len(transitions) == 32
    assert set(transitions) == expected
    result = s.save()
    root = Path(__file__).resolve().parents[1]
    svg_root = ET.parse(root / "assets/svg/03_tap_fsm.svg").getroot()
    state_groups = [element for element in svg_root.iter() if "data-state" in element.attrib]
    edge_groups = [element for element in svg_root.iter() if "data-from" in element.attrib]
    assert len(state_groups) == 16 and len(edge_groups) == 32
    assert {element.attrib["data-state"] for element in state_groups} == set(TAP)
    parsed = {(element.attrib["data-from"], element.attrib["data-to"], int(element.attrib["data-tms"]))
              for element in edge_groups}
    assert parsed == expected

    dot_lines = ["digraph TAP {", '  rankdir=TB;', '  node [shape=box];']
    for name, _, _, _, _ in states:
        dot_lines.append(f'  "{name}";')
    for source, target, bit in transitions:
        color = TEAL if bit == 0 else ORANGE
        dot_lines.append(f'  "{source}" -> "{target}" [label="{bit}", color="{color}"];')
    dot_lines.append("}")
    (root / "src/tap_fsm.dot").write_text("\n".join(dot_lines) + "\n")
    result["states"] = len(state_groups)
    result["transitions"] = len(edge_groups)
    return [result]


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
