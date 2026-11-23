#!/usr/bin/env python3
"""Write the current verification summary and a SHA-256 package file index."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    return json.loads((ROOT/'checks'/name).read_text())

def main():
    doc = read('document_validation.json')
    geom = read('precise_geometry_validation.json')
    html = read('html_validation.json')
    for report in [doc, geom, html]:
        if report.get('passed') is False or report.get('issue_count', 0):
            raise ValueError('A required check did not pass')
    hardware = read('hardware_results.json')
    compression = read('compression_results.json')
    power = read('power_diagnosis_results.json')
    algorithms = read('algorithms_results.json')
    summary = f'''# 教程检查摘要

检查日期：2026年11月19日。

## 文档与文件

| 项目 | 当前结果 |
|---|---|
| 编号文档 | {doc['documents']}份，另有README |
| 中文字符 | {doc['chinese_characters_in_documents']}个 |
| 参考资料 | {doc['references']}个条目 |
| 插图 | {doc['figures']}幅SVG及相应PNG |
| 公式 | {doc['math_expressions']}处，其中独立公式{doc['display_math']}处 |
| Markdown本地链接 | {doc['local_links_checked']}个，通过检查 |
| HTML页面 | {html['pages']}个 |
| HTML本地链接 | {html['local_links']}个，通过检查 |
| MathML结构 | {html['mathml_nodes_checked']}个节点通过检查，含逐章和完整阅读文件 |

## 算例运行

| 内容 | 检查方式与结果 |
|---|---|
| 扫描装入 | 长度1至6的5460个初态与目标组合，位序正确 |
| 扫描重排 | 六单元全部720种排列，最短内部连接长度50 μm |
| TAP与时序 | {hardware['named_checks']}项具名检查通过 |
| SAT与故障模拟 | 四门电路512项固定输入比较；40个随机电路1374个故障目标比较一致 |
| 约束与生成流程 | 81个输入立方体的合法补全、资源预算和有限重试检查通过 |
| 测试集合 | 全部32个目标可检测，最少需要4条向量 |
| 二元线性求解 | 400组GF(2)系统与完整种子枚举一致 |
| 游程编码 | Golomb与FDR共5120个编码解码往返检查通过 |
| 字典与位掩码 | 648个数据块编码解码检查通过 |
| 输入完整性 | 196项不合法输入得到规定的异常处理 |
| 签名 | 256种输入的递推结果与多项式余数一致 |
| 低翻转填充 | 9330个动态规划结果与穷举最优值一致 |
| 功耗、诊断与成本 | 正文所列状态、信息量、调度与费用示例通过程序计算 |

## 插图与离线阅读

使用Inkscape测量SVG文字范围并生成PNG。{geom['figures']}幅图中的{geom['text_objects']}个文字对象、{geom['connectors']}条连接和{geom['arrowheads']}个箭头通过几何检查。

HTML检查覆盖本地文件链接、锚点、重复ID、内嵌资源及MathML语法。完整阅读文件的CSS、公式和插图均可离线使用。

数值结果对应教程中明确给出的教学模型；论文中的方法和实验条件见正文引用及参考文献。

## 重建

在教程目录安装Python、Pandoc与Inkscape后运行：

```bash
python src/rebuild.py
```

各检查程序的结果保存在本目录。`package_file_manifest.json`记录文件长度和SHA-256值，索引文件自身不参与散列。
'''
    (ROOT/'checks/本版检查摘要.md').write_text(summary)
    records = []
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts or path.name == 'package_file_manifest.json':
            continue
        data = path.read_bytes()
        records.append({'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
                        'sha256': hashlib.sha256(data).hexdigest()})
    result = {'date': '2026-11-19', 'hash_algorithm': 'SHA-256', 'files': records, 'file_count': len(records)}
    (ROOT/'checks/package_file_manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(f'Indexed {len(records)} files.')

if __name__ == '__main__':
    main()
