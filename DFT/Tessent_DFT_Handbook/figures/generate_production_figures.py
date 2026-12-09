#!/usr/bin/env python3
"""Draw the project workflow, shared pads and MBIST grouping diagrams."""
from generate_figures import Figure, MUTED


def flow():
    fig = Figure("06_production_flow.svg", "门级工程的两遍插入与两次综合",
                 "每遍插入保存设计 ID。每次综合交付完整门级网表。", height=458)
    entries = [
        (35,125,"功能门级网表","标准单元库与宏模型","gray"),
        (300,125,"第一遍插入","MBIST · 边界扫描","teal"),
        (565,125,"第一次 DC 综合","完整网表 · rtl_mbist","blue"),
        (830,125,"第二遍插入","EDT · OCC","teal"),
        (830,308,"第二次 DC 综合","完整网表 · rtl_edt","blue"),
        (565,308,"扫描插入","实际链 · gate_scan","blue"),
        (300,308,"ATPG","固定型 · 转换故障","gold"),
        (35,308,"第一遍仪器图形","ICL · MBIST · 边界扫描","gold"),
    ]
    for x,y,title,subtitle,tone in entries:
        fig.box(x,y,230,80,title,subtitle,tone)
    for x in (35,300,565):
        fig.arrow((x+230,165),(x+265,165))
    fig.arrow((945,205),(945,308))
    for x in (830,565):
        fig.arrow((x,348),(x-35,348))
    fig.arrow((415,205),(415,249),(150,249),(150,308))
    fig.save()


def pads():
    fig = Figure("07_shared_pads.svg", "功能 pad 复用为 EDT 通道",
                 "第一遍插入建立辅助选择，第二遍查询生成的引脚并连接控制器。", height=476)
    for x,y,t,s,tone in [
        (62,140,"输入 pad","功能与测试复用","gray"),
        (405,140,"辅助输入","方向为 input","blue"),
        (755,140,"EDT 解压器","外部通道进入内部链","teal"),
        (62,280,"输出 pad","核对输出使能","gray"),
        (405,280,"辅助输出","方向为 output","blue"),
        (755,280,"EDT 压缩器","响应从内部链送出","teal")]:
        fig.box(x,y,245,83,t,s,tone)
    fig.arrow((307,181),(405,181));fig.arrow((650,181),(755,181))
    fig.arrow((755,321),(650,321));fig.arrow((405,321),(307,321))
    fig.text(42,422,"通道列表保留测试机使用的顺序。独立核对 scan_en、test_clock 和 edt_update。",18,MUTED,anchor="start")
    fig.save()


def group():
    fig = Figure("08_mbist_steps.svg", "同一控制器内的 MBIST 分组",
                 "每步并行测试兼容宏。控制器按步骤依序执行。", height=440)
    fig.box(60,160,230,96,"控制器 c1","100 MHz · 单时钟域","blue")
    fig.box(385,160,270,96,"Step 1","A 65 mW + C 45 mW","teal")
    fig.box(745,160,270,96,"Step 2","B 60 mW + D 42 mW","teal")
    fig.arrow((290,208),(385,208));fig.arrow((655,208),(745,208))
    fig.text(520,291,"估算 110 mW",19,MUTED)
    fig.text(880,291,"估算 102 mW",19,MUTED)
    fig.box(60,329,955,63,"两个步骤均满足 120 mW 和两宏限制",
            "全芯片功率还要计入其它控制器、逻辑和同时活动的时钟域。","gray")
    fig.save()


if __name__ == "__main__":
    flow()
    pads()
    group()
