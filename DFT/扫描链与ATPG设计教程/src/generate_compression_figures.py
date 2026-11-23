#!/usr/bin/env python3
"""Generate editable diagrams for the chapter 08 arithmetic examples."""
from pathlib import Path
import json
from svg_geometry import Figure

ROOT = Path(__file__).resolve().parents[1]


def main():
    figures = []
    def save(figure):
        figures.append(figure.save(ROOT / 'assets' / (figure.stem + '.svg')))

    f = Figure('20_gf2_encoding', '图20 规定位方程与自由变量',
               '目标状态为 1X0XX0；种子包含 s0、s1、s2、s3 四个变量。', 1550)
    f.node('cube', 150, 240, 900, '选出三个规定位', ['q0 = 1；q2 = 0；q5 = 0'], h=180)
    f.node('equations', 150, 510, 900, '建立二元线性方程',
           ['s0 = 1', 's0 XOR s1 = 0', 's0 XOR s2 XOR s3 = 0'], h=290)
    f.connect('cube-to-equations', 'cube', 'equations', meaning='规定位决定参与求解的行')
    f.node('reduced', 150, 890, 900, '异或消元后秩为 3',
           ['s0 = 1；s1 = 1；s2 XOR s3 = 1', '四个变量减去三个独立约束，剩一个自由变量'], h=230, bs=30)
    f.connect('equations-to-reduced', 'equations', 'reduced', meaning='行异或得到相同解集')
    f.node('solution0', 80, 1240, 480, '自由变量 s3 = 0',
           ['种子 1110', '解压状态 110110'], h=230, accent='teal')
    f.node('solution1', 640, 1240, 480, '自由变量 s3 = 1',
           ['种子 1101', '解压状态 110000'], h=230, accent='teal')
    f.edge('branch0', f.port('reduced', 'S', .2), f.port('solution0', 'N'),
           via=[(330, 1180), (320, 1180)], color='teal', meaning='枚举自由变量为零')
    f.edge('branch1', f.port('reduced', 'S', .8), f.port('solution1', 'N'),
           via=[(870, 1180), (880, 1180)], color='teal', meaning='枚举自由变量为一')
    save(f)

    f = Figure('21_lfsr_expansion', '图21 LFSR 时间展开',
               '每周期先输出 a，再更新为 (b, c, a XOR c)；初始状态为 101。', 1360)
    rows = [('0', '101', '1', '010'), ('1', '010', '0', '100'),
            ('2', '100', '1', '001'), ('3', '001', '0', '011'),
            ('4', '011', '0', '111'), ('5', '111', '1', '110')]
    headings = ['周期', '更新前状态', '输出位', '更新后状态']
    xs = [140, 410, 710, 1000]
    for x, h in zip(xs, headings):
        f.t(x, 260, h, size=32, weight=700, anchor='middle')
    f.rule('header', [(70, 310), (1130, 310)])
    for i, row in enumerate(rows):
        y = 375 + i * 105
        for x, value in zip(xs, row):
            f.t(x, y, value, size=36, anchor='middle', color='teal' if x == 710 else 'ink')
        f.rule('line-' + str(i), [(70, y + 50), (1130, y + 50)])
    f.node('output', 120, 1050, 960, '时间顺序输出：101001',
           ['扫描链中的最终位置需要按链方向计算'], h=190, accent='teal')
    save(f)

    f = Figure('22_run_length_codes', '图22 Golomb 与 FDR 的手算编码',
               '示例游程含 L 个零及后续一个 1。长度序列为 0、1、3、7、12。', 1420)
    f.node('golomb', 70, 260, 510, 'Golomb：m = 4',
           ['L = 7 = 1 × 4 + 3', '商 q = 1；余数 r = 3', '商码 10；余数码 11', '连接后得到 1011，共 4 bit'],
           h=350, bs=30)
    f.node('fdr', 620, 260, 510, 'FDR：L = 7',
           ['所在组长度为 6～13', '组前缀为 110', '组内偏移 1 编码为 001', '连接后得到 110001，共 6 bit'],
           h=350, bs=30, accent='teal')
    f.t(70, 720, '对完整游程集合统计', size=36, weight=700)
    for i, (name, codes, total) in enumerate([
        ('原始数据', '1 + 2 + 4 + 8 + 13', '28 bit'),
        ('Golomb', '000 / 001 / 011 / 1011 / 111000', '19 bit'),
        ('FDR', '00 / 01 / 1001 / 110001 / 110110', '20 bit')]):
        y = 825 + i * 135
        f.t(80, y, name, size=32, weight=700)
        f.t(330, y, codes, size=28)
        f.t(1050, y + 48, total, size=32, anchor='end', color='teal')
        f.rule('row-' + str(i), [(70, y + 85), (1130, y + 85)])
    f.note(1310, ['位数统计包含游程码字；实际协议另需计算长度及控制字段。'])
    save(f)

    f = Figure('23_response_compaction', '图23 响应压缩的错误差异',
               '只需计算错误向量 e：压缩结果的变化等于 C e，全部运算在 GF(2) 上。', 1430)
    f.node('matrix', 120, 240, 960, '两个输出的连接关系',
           ['z0 = r0 XOR r1', 'z1 = r1 XOR r2'], h=240)
    f.node('detected', 70, 610, 510, '错误 e = 110',
           ['第一路：1 XOR 1 = 0', '第二路：1 XOR 0 = 1', '压缩差异 01，可以检测'], h=300, bs=30, accent='teal')
    f.node('aliased', 620, 610, 510, '错误 e = 111',
           ['第一路：1 XOR 1 = 0', '第二路：1 XOR 1 = 0', '压缩差异 00，发生混叠'], h=300, bs=30, accent='orange')
    f.node('signature', 100, 1040, 1000, '三位签名的多项式例子',
           ['生成多项式：x³ + x + 1', '响应 101101 与 100110 的签名均为 001',
            '差异 001011 对生成多项式取余为零'], h=290, bs=30, accent='purple')
    save(f)

    path = ROOT / 'assets/figures_manifest.json'
    data = json.loads(path.read_text())
    names = {x['file'] for x in figures}
    data['figures'] = [x for x in data['figures'] if x['file'] not in names] + figures
    data['count'] = len(data['figures'])
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print('Generated 4 compression figures; total:', data['count'])


if __name__ == '__main__':
    main()
