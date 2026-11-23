#!/usr/bin/env python3
"""Build the reference appendix from the publication registries."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
REGISTRIES = ['refs_foundations.json', 'refs_hardware.json', 'refs_algorithms.json',
              'refs_compression.json', 'refs_power_diagnosis.json']

def main():
    used = {}
    for path in sorted(ROOT.glob('[0-1][0-9]_*.md')):
        for ref in set(re.findall(r'\[([A-Z][0-9]{2})\]', path.read_text())):
            used.setdefault(ref, []).append(path.name[:2])
    records = []
    for name in REGISTRIES:
        records.extend(json.loads((ROOT/'research'/name).read_text()))
    ids = [x['id'] for x in records]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate source IDs')
    missing = set(used) - set(ids)
    if missing:
        raise ValueError('Missing sources: ' + ', '.join(sorted(missing)))
    sections = ['''---
title: "参考文献与资料索引"
updated: 2026-11-19
tags: [DFT, scan, ATPG, references]
---

# 90 参考文献与资料索引

[总览](00_扫描链与ATPG总体架构与阅读导航.md) · [算例与源码](14_算例与源码说明.md)

## 1. 阅读与引用方法

资料检索截止为 **2026 年 11 月 19 日**。本附录保留作者、出版场所、年份、DOI、原始网页和实际使用的资料类型。正文使用对应编号链接到具体条目。

| 资料类型 | 本教程的使用方式 |
|---|---|
| 作者或出版者公开全文 | 解释方法、公式和具有明确实验条件的结果 |
| 正式论文摘要、作者机构出版记录 | 说明研究问题、已公开方法及发表信息 |
| 会议正式议程或海报摘要 | 说明会议归属、研究主题和摘要披露的内容 |
| 官方标准目录、规范或实现文档 | 核实标准范围、协议定义或具体实现行为 |
| 厂商技术说明 | 说明相应产品与工程功能 |

各章的数值算例由本教程独立编写，计算输入与运行结果见第 14 章。研究论文中的数值结果在正文中注明来源、版本、对象和计算方式。会议议程中出现同一篇工作时，论文和议程可共同用于核实方法与发表信息。

## 2. 按主题查找

| 编号 | 内容 |
|---|---|
| S | 基础讲义、官方工具资料、公开程序及研究议程 |
| A | 扫描硬件、时钟、测试访问及相关标准 |
| B | 故障模型、ATPG、SAT 与故障模拟 |
| R | 测试集合缩减、输入编码与响应压缩 |
| C | 功耗、测试点、诊断、执行与智能辅助设计 |
''']
    clean = []
    for record in records:
        if record['id'] not in used:
            continue
        r = {k: v for k, v in record.items() if not k.startswith('web_ref')}
        r['used_in'] = used[r['id']]
        r['accessed'] = '2026-11-19'
        clean.append(r)
        authors = r.get('authors') or []
        if isinstance(authors, list):
            authors = '; '.join(authors)
        source = ', '.join(str(v) for v in [r.get('venue'), r.get('year')] if v)
        metadata = []
        if authors:
            metadata.append('**作者或机构：** ' + authors + '。')
        if source:
            metadata.append('**出处：** ' + source + '。')
        if r.get('pages'):
            metadata.append('**页码：** ' + r['pages'] + '。')
        metadata.append('**使用资料：** ' + r['material'] + '。')
        if r.get('status'):
            metadata.append('**版本或发表信息：** ' + r['status'] + '。')
        if r.get('doi'):
            metadata.append('**DOI：** [' + r['doi'] + '](https://doi.org/' + r['doi'] + ')。')
        sections.append('\n<a id="' + r['id'].lower() + '"></a>\n'
                        '## ' + r['id'] + ' ' + r['title'] + '\n\n' + '\n\n'.join(metadata) + '\n\n'
                        '**原始来源：** [' + r['title'] + '](' + r['url'] + ')\n\n'
                        '**用于章节：** ' + '、'.join(r['used_in']) + '。' + r['summary'] + '\n')
    sections.append('\n---\n\n[上一篇](14_算例与源码说明.md) · [总览](00_扫描链与ATPG总体架构与阅读导航.md)\n')
    (ROOT/'90_参考文献与资料索引.md').write_text('\n'.join(sections))
    manifest_path = ROOT/'checks/book_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['date'] = '2026-11-19'
    manifest['sources'] = len(clean)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    (ROOT/'checks/source_manifest.json').write_text(json.dumps({'accessed': '2026-11-19', 'references': clean}, ensure_ascii=False, indent=2) + '\n')
    print(f'References: {len(clean)}; all cited IDs resolved.')

if __name__ == '__main__':
    main()
