#!/usr/bin/env python3
"""Build offline HTML and one portable reading file using Pandoc and native MathML."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
import base64
import html
import json
import mimetypes
import re
import shutil
import subprocess
from document_support import ROOT, without_frontmatter, math_items

CSS = '\n:root {--ink:#18293c;--muted:#576979;--accent:#116d78;--line:#d8e1e7;--paper:#fff;--pale:#f3f7f9;--nav:#142d41}\n*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;color:var(--ink);background:#f4f7fa;font-family:"Noto Sans CJK SC","Microsoft YaHei","PingFang SC",system-ui,sans-serif;font-size:17px;line-height:1.85;overflow-wrap:anywhere}\na{color:var(--accent);text-underline-offset:3px}a:hover{color:#954716}h1,h2,h3,h4{line-height:1.45;scroll-margin-top:24px}h1{font-size:34px;letter-spacing:.015em;margin:.35em 0 1em}h2{font-size:25px;border-top:1px solid var(--line);padding-top:26px;margin-top:42px}h3{font-size:20px;margin-top:30px}h4{font-size:18px}p{margin:16px 0}strong{font-weight:700}ul,ol{padding-left:1.7em}li{margin:6px 0}code{font-family:ui-monospace,"SFMono-Regular",Consolas,"Noto Sans Mono CJK SC",monospace;font-size:.9em;background:#edf2f5;padding:2px 5px;border-radius:4px}pre{padding:20px 24px;background:#172d3e;color:#f2f6fb;overflow-x:auto;border-radius:8px;line-height:1.8}pre code{background:none;padding:0;color:inherit;white-space:pre;font-size:15px}blockquote{margin:22px 0;border-left:4px solid #6eabb2;padding:2px 20px;background:#f1f7f8;color:#354f60}.table-wrap{overflow-x:auto;margin:24px 0;border:1px solid var(--line);border-radius:7px}table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.75}th{background:#eaf1f5;text-align:left;color:#243f54}th,td{padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top;min-width:100px}tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#fafcfd}main img{display:block;max-width:100%;height:auto;margin:26px auto;border:1px solid #e3e9ed;border-radius:10px;background:#fff}main .figure{margin:20px 0}hr{border:0;border-top:1px solid var(--line);margin:28px 0}.sidebar{position:fixed;top:0;bottom:0;left:0;width:284px;overflow-y:auto;background:var(--nav);color:#cbd9e3;padding:30px 20px}.brand{font-size:23px;font-weight:700;color:#fff}.subtitle{font-size:13px;color:#9fb8c9;line-height:1.7;margin:10px 0 20px}.sidebar a{display:block;color:#cfe0eb;text-decoration:none;padding:9px 12px;border-radius:5px;font-size:14px;line-height:1.7;margin:3px 0}.sidebar a:hover,.sidebar a.current{background:#24465c;color:#fff}.sidebar .home{color:#8dd3d7;font-weight:600;margin-bottom:15px}.reading{margin-left:284px;padding:44px 52px 70px}.paper{max-width:1120px;margin:0 auto;padding:44px 56px 64px;background:var(--paper);border:1px solid #e0e7ec;border-radius:12px;box-shadow:0 8px 36px #213d5010}.eyebrow{font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:#467184;margin-bottom:15px}.footer{color:var(--muted);font-size:13px;border-top:1px solid var(--line);margin-top:38px;padding-top:20px}.footnotes{font-size:14px;color:#42576a}.footnote-ref{font-size:.76em}.math-display{overflow-x:auto;text-align:center;padding:10px 0;margin:12px 0}.math-inline{white-space:nowrap}mjx-container{display:inline-block;line-height:0;text-indent:0}mjx-container[display="true"]{display:block;text-align:center;margin:.6em 0}mjx-container svg{max-width:none;overflow:visible;min-width:0}.landing{max-width:1190px;margin:0 auto;padding:50px 32px 70px}.hero{padding:46px 50px;border-radius:14px;color:#edf5fa;background:linear-gradient(130deg,#142d41,#245968)}.hero h1{font-size:40px;margin:.25em 0 .45em}.hero p{max-width:820px;color:#d8e9f1}.hero .eyebrow{color:#a6dce0}.actions{display:flex;gap:14px;flex-wrap:wrap;margin-top:26px}.button{display:inline-block;padding:11px 19px;border-radius:6px;background:#f6fbfc;color:#164451;font-weight:700;text-decoration:none}.button.secondary{background:#ffffff16;color:#eef8fc;border:1px solid #ffffff60}.stats{font-size:15px;letter-spacing:.035em;color:#d1e7ee;margin-top:22px}.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-top:28px}.card{display:block;text-decoration:none;background:white;color:var(--ink);padding:24px;border:1px solid var(--line);border-radius:9px}.card .number{font-size:13px;font-weight:700;color:#588d95;letter-spacing:.12em}.card h3{margin:12px 0;font-size:20px}.card p{font-size:14px;color:var(--muted);margin:0}.card:hover{border-color:#6fa6ad;box-shadow:0 5px 20px #1733440c}.section-label{margin-top:34px;font-size:21px}.gallery-item{padding:24px;margin:24px 0;background:white;border:1px solid var(--line);border-radius:10px}.gallery-item img{width:100%;max-width:1200px;height:auto;display:block;margin:auto}.gallery-item h2{font-size:21px;margin:0 0 20px;padding:0;border:0}.gallery-links{font-size:14px;margin-top:16px}.mobile-index{display:none}\n@media(max-width:1100px){.sidebar{width:240px;padding:24px 14px}.reading{margin-left:240px;padding:28px 22px}.paper{padding:30px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}\n@media(max-width:760px){body{font-size:16px}.sidebar{position:static;width:auto;max-height:none;padding:22px}.sidebar nav{display:none}.sidebar:has(details[open]) nav{display:block}.sidebar .brand{font-size:21px}.subtitle{margin-bottom:4px}.mobile-index{display:block}.reading{margin:0;padding:14px}.paper{padding:24px 20px;border-radius:8px}h1{font-size:27px}h2{font-size:22px}h3{font-size:19px}th,td{padding:10px;min-width:110px}.landing{padding:18px 14px 35px}.hero{padding:28px 24px}.hero h1{font-size:30px}.cards{grid-template-columns:1fr}.math-display{max-width:100%}}\n@media print{.sidebar,.mobile-index{display:none}.reading{margin:0;padding:0}.paper{border:0;box-shadow:none;padding:0}h2,h3{break-after:avoid}pre,table,img{break-inside:avoid}body{background:white}}\n\nmath {font-family: "Latin Modern Math", "STIX Two Math", serif; font-size:1.06em} math[display="block"]{display:block;overflow-x:auto;max-width:100%;padding:16px 0;text-align:center} .table-wrap math{white-space:nowrap} .toc{display:flex;flex-wrap:wrap;gap:9px;margin:20px 0} .toc a{padding:5px 9px;background:#eaf1f5;border-radius:4px}.book-chapter{border-top:3px solid var(--accent);padding-top:20px;margin-top:64px}.book-chapter:first-of-type{margin-top:24px}.standalone .reading{margin-left:284px}.standalone .sidebar{width:284px}@media(max-width:760px){.standalone .reading{margin:0}.standalone .sidebar{width:auto}}\n'


def convert(raw):
    result = subprocess.run(['pandoc', '-f', 'markdown+tex_math_dollars+pipe_tables+raw_html',
                             '-t', 'html5', '--mathml', '--wrap=none'],
                            input=without_frontmatter(raw), text=True, capture_output=True)
    if result.returncode or result.stderr.strip():
        raise RuntimeError(result.stderr or 'Pandoc conversion failed')
    content = re.sub(r'<table([^>]*)>', r'<div class="table-wrap"><table\1>', result.stdout)
    content = content.replace('</table>', '</table></div>')
    return content


def local_asset(path, download=False):
    mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    encoded = base64.b64encode(path.read_bytes()).decode()
    return 'data:' + mime + ';base64,' + encoded


def rewrite(content, name, manifest, standalone=False):
    key = 'readme' if name == 'README.md' else name.split('_')[0]
    names = {value: k for k, value in manifest['files'].items()}
    names['README.md'] = 'readme'
    if standalone:
        content = re.sub(r'\bid="([^"]+)"', lambda m: 'id="doc' + key + '-' + m[1] + '"', content)
    def link(match):
        attr, original = match[1], html.unescape(match[2])
        part = urlsplit(original)
        if part.scheme or original.startswith('//'):
            return match[0]
        path = unquote(part.path)
        fragment = unquote(part.fragment)
        if standalone:
            if not path:
                target = '#doc' + key + '-' + fragment
            elif path in names:
                target = '#doc' + names[path] + ('-' + fragment if fragment else '')
            elif path == '阅读入口.html':
                target = '#book-top'
            elif path == '插图索引.html':
                target = '#book-figures'
            elif (ROOT/path).is_file():
                target = local_asset(ROOT/path)
            else:
                raise ValueError('Missing standalone target: ' + original)
        else:
            if path.endswith('.md'):
                target = quote(Path(path).with_suffix('.html').name)
            elif path.startswith(('assets/', 'src/', 'checks/', 'examples/', 'research/')):
                target = '../' + quote(path)
            elif path in ('阅读入口.html', '插图索引.html', '精确绘图检查.html', '扫描链与ATPG设计教程_完整阅读版.html'):
                target = '../' + quote(path)
            else:
                target = quote(path)
            if fragment:
                target += '#' + quote(fragment)
        return attr + '="' + html.escape(target, quote=True) + '"'
    return re.sub(r'\b(href|src)="([^"]+)"', link, content)


def sidebar(manifest, current='', standalone=False):
    nav = []
    for key, filename in manifest['files'].items():
        href = '#doc' + key if standalone else quote(Path(filename).with_suffix('.html').name)
        cls = ' class="current"' if key == current else ''
        nav.append(f'<a{cls} href="{href}">{key} · {html.escape(manifest["titles"][key])}</a>')
    home = '#book-top' if standalone else '../阅读入口.html'
    return ('<aside class="sidebar"><div class="brand">扫描链与 ATPG</div>'
            '<div class="subtitle">原理、计算、实例与学术研究<br>2026 年 11 月</div>'
            f'<a class="home" href="{home}">阅读导航</a>'
            '<details class="mobile-index"><summary>展开章节目录</summary></details><nav>'
            + ''.join(nav) + '</nav></aside>')


def page(title, content, nav, standalone=False):
    style = '<style>' + CSS + '</style>' if standalone else '<link rel="stylesheet" href="book.css">'
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + html.escape(title) + '</title>' + style + '</head>'
            '<body' + (' class="standalone"' if standalone else '') + '>' + nav
            + '<div class="reading"><main class="paper">' + content
            + '<div class="footer">资料检索截止：2026-11-19。公式使用原生 MathML，图片与公式均可离线阅读。'
            '教学算例的运行方式见第 14 章。</div></main></div></body></html>')


def main():
    if not shutil.which('pandoc'):
        raise SystemExit('Install Pandoc to regenerate the offline HTML files.')
    manifest = json.loads((ROOT/'checks/book_manifest.json').read_text())
    figures = json.loads((ROOT/'assets/figures_manifest.json').read_text())['figures']
    outdir = ROOT/'html'
    outdir.mkdir(exist_ok=True)
    for old in outdir.glob('*.html'):
        old.unlink()
    (outdir/'book.css').write_text(CSS)
    report = []
    sections = ['<header id="book-top"><div class="eyebrow">SCAN · ATPG · DESIGN TUTORIAL</div>'
                '<h1>扫描链与 ATPG 设计教程</h1>'
                '<p>扫描硬件、故障模型、向量生成、测试压缩、功耗与诊断。每章包含原理解释、计算例子和练习答案。</p>'
                '<p>资料检索截止：2026 年 11 月 19 日。</p></header>']
    for key, name in manifest['files'].items():
        raw = (ROOT/name).read_text()
        rendered = convert(raw)
        count = len(list(math_items(raw, name)))
        destination = outdir/Path(name).with_suffix('.html').name
        destination.write_text(page(manifest['titles'][key], rewrite(rendered, name, manifest), sidebar(manifest, key)))
        sections.append('<section class="book-chapter" id="doc' + key + '">' +
                        rewrite(rendered, name, manifest, True) + '</section>')
        report.append({'source': name, 'html': str(destination.relative_to(ROOT)), 'math_count': count,
                       'rendered_math_count': len(re.findall(r'<math\b', rendered))})
    raw = (ROOT/'README.md').read_text()
    rendered = convert(raw)
    (outdir/'README.html').write_text(page('使用说明',rewrite(rendered,'README.md',manifest),sidebar(manifest)))
    figure_links = ''.join('<a href="' + local_asset(ROOT/'assets'/f['file']) + '">' +
                          html.escape(f['title']) + '</a><br>' for f in figures)
    sections.append('<section id="book-figures"><h2>插图索引</h2>' + figure_links + '</section>')
    (ROOT/'扫描链与ATPG设计教程_完整阅读版.html').write_text(page('扫描链与 ATPG 设计教程', ''.join(sections), sidebar(manifest, standalone=True), True))
    cards = ''.join('<a class="card" href="html/' + quote(Path(name).with_suffix('.html').name) +
                    '"><div class="number">' + key + '</div><h3>' + html.escape(manifest['titles'][key]) +
                    '</h3></a>' for key,name in manifest['files'].items())
    landing = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>扫描链与 ATPG 教程 · 阅读入口</title><link rel="stylesheet" href="html/book.css"></head><body><main class="landing">'
               '<section class="hero"><div class="eyebrow">原理 · 算法 · 计算 · 研究</div><h1>扫描链与 ATPG 设计教程</h1>'
               '<p>从扫描触发器开始，逐步理解故障激活与传播、ATPG 求解、测试数据压缩、功耗、诊断和制造执行。</p>'
               '<div class="actions"><a class="button" href="扫描链与ATPG设计教程_完整阅读版.html">打开完整阅读版</a>'
               '<a class="button secondary" href="插图索引.html">查看插图</a><a class="button secondary" href="html/README.html">文件与运行说明</a></div>'
               f'<div class="stats">{len(manifest["files"])} 份编号文档 · {len(figures)} 幅插图 · {manifest["sources"]} 项参考资料</div></section>'
               '<div class="cards">' + cards + '</div><div class="footer">检索截止：2026-11-19。Markdown 为编辑文件，HTML 可离线阅读。</div></main></body></html>')
    (ROOT/'阅读入口.html').write_text(landing)
    gallery = '<h1>技术插图</h1><p><a href="阅读入口.html">返回阅读入口</a></p>'
    for f in figures:
        url = 'assets/' + f['file']
        gallery += '<section class="gallery-item"><h2>' + html.escape(f['title']) + '</h2><img src="' + quote(url) + '"><p><a href="' + quote(url) + '">SVG</a> · <a href="assets/png/' + quote(Path(f['file']).with_suffix('.png').name) + '">PNG</a></p></section>'
    (ROOT/'插图索引.html').write_text('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>技术插图</title><link rel="stylesheet" href="html/book.css"></head><body><main class="landing">' + gallery + '</main></body></html>')
    math_total = sum(x['math_count'] for x in report)
    actual = sum(x['rendered_math_count'] for x in report)
    if math_total != actual:
        raise RuntimeError(f'Math expression count mismatch: {math_total} vs {actual}')
    (ROOT/'checks/html_export.json').write_text(json.dumps({'offline': True, 'math_renderer': 'Pandoc to native MathML',
        'pages': report, 'total_math': math_total, 'passed': True}, ensure_ascii=False, indent=2) + '\n')
    print(f'Built {len(report)} chapter pages, full reading file, index and gallery; {math_total} formulas.')


if __name__ == '__main__':
    main()
