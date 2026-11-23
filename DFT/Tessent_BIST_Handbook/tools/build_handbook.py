#!/usr/bin/env python3
"""Build independent offline chapter pages and navigation from Markdown."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import unquote, quote, urlsplit
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile

try:
    import mistune
except ImportError as exc:
    raise SystemExit('Install Mistune 3.x to build the reading pages.') from exc

ROOT=Path(__file__).resolve().parents[1]
FENCES=re.compile(r'^```[^\n]*\n[\s\S]*?^```\s*$',re.M)
INLINE=re.compile(r'`[^`\n]+`')
MATH=re.compile(r'(?<!\\)\$\$([\s\S]*?)(?<!\\)\$\$|(?<![\\$])\$(?!\$)([^\n]*?)(?<!\\)\$(?!\$)')
CSS='''
:root{--ink:#193346;--accent:#126b74;--muted:#566b7b;--line:#d6e1e8;--paper:#fff;--nav:#153449}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f1f5f7;color:var(--ink);font:17px/1.9 "Noto Sans CJK SC","Microsoft YaHei","PingFang SC",system-ui,sans-serif;overflow-wrap:anywhere}a{color:var(--accent);text-underline-offset:3px}a:hover{color:#ac6321}h1,h2,h3,h4{line-height:1.5;scroll-margin-top:28px}h1{font-size:32px;margin:.4em 0 1em}h2{font-size:25px;margin:42px 0 18px;border-top:1px solid var(--line);padding-top:25px}h3{font-size:21px;margin-top:32px}h4{font-size:18px}p{margin:16px 0}li{margin:6px 0}ul,ol{padding-left:1.7em}blockquote{margin:24px 0;padding:2px 20px;border-left:4px solid #75a8ae;background:#f1f7f8;color:#3f5a6a}code{font-family:ui-monospace,"SFMono-Regular",Consolas,monospace;font-size:.88em;background:#edf2f5;padding:2px 5px;border-radius:4px}pre{overflow-x:auto;background:#183345;color:#f1f6fa;padding:22px;border-radius:8px;line-height:1.75}pre code{padding:0;background:none;color:inherit;font-size:14px;white-space:pre}.table-wrap{overflow-x:auto;margin:25px 0;border:1px solid var(--line);border-radius:7px}table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.75}th,td{padding:11px 14px;border-bottom:1px solid var(--line);vertical-align:top;min-width:90px}th{background:#e9f1f4;text-align:left}tbody tr:nth-child(even){background:#fafcfd}tr:last-child td{border:0}main img{display:block;max-width:100%;height:auto;margin:25px auto;border:1px solid #e2e9ed;border-radius:8px;background:#fff}hr{border:0;border-top:1px solid var(--line);margin:30px 0}.sidebar{position:fixed;inset:0 auto 0 0;width:292px;background:var(--nav);color:#cfe0eb;overflow-y:auto;padding:28px 19px}.brand{font-size:24px;font-weight:700;color:white}.sub{font-size:13px;color:#a7c2d2;line-height:1.8;margin:8px 0 21px}.sidebar a{display:block;text-decoration:none;color:#d9e8f1;font-size:14px;line-height:1.7;padding:8px 10px;border-radius:5px}.sidebar a:hover,.sidebar a.current{background:#285368;color:white}.nav-group{font-size:13px;color:#8fd2d6;font-weight:700;margin:22px 10px 6px}.reading{margin-left:292px;padding:40px 42px 70px}.paper{max-width:1150px;margin:auto;background:white;border:1px solid #dce6ec;border-radius:12px;padding:40px 50px 60px;box-shadow:0 8px 32px #1933460b}.eyebrow{font-size:13px;color:#537b86;letter-spacing:.12em}.footer{margin-top:36px;padding-top:20px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}.footnotes{font-size:14px;color:#4d6575}.math-display{overflow-x:auto;text-align:center;padding:12px 0;margin:16px 0}.math-inline{white-space:nowrap}mjx-container{display:inline-block;line-height:0;text-indent:0}mjx-container[display="true"]{display:block;text-align:center;margin:.6em 0}mjx-container svg{max-width:none;overflow:visible;min-width:0}.landing{max-width:1220px;margin:auto;padding:44px 28px 70px}.hero{background:linear-gradient(125deg,#153449,#24616a);color:#fff;padding:42px 44px;border-radius:13px}.hero h1{font-size:39px;margin:.3em 0 .5em}.hero p{color:#deedf2}.hero .eyebrow{color:#a8dcdf}.actions{display:flex;flex-wrap:wrap;gap:14px;margin:25px 0 12px}.button{display:inline-block;background:#f5fafb;color:#174652;padding:10px 17px;border-radius:6px;text-decoration:none;font-weight:700}.button.secondary{background:#ffffff16;color:#f4f9fa;border:1px solid #ffffff60}.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:17px;margin:24px 0}.card{display:block;text-decoration:none;background:white;border:1px solid var(--line);border-radius:9px;padding:23px;color:var(--ink)}.card:hover{border-color:#6a9fa7}.card h3{margin:7px 0 13px;font-size:19px}.card p{font-size:14px;color:var(--muted);margin:0}.card .number{font-size:12px;color:#407e89;letter-spacing:.07em}.mobile{display:none}.gallery{background:white;padding:24px;border:1px solid var(--line);border-radius:10px;margin:24px 0}.gallery img{width:100%;height:auto}.gallery h2{margin:0 0 20px;border:0;padding:0}.meta{color:#a7d6dd;font-size:14px}
@media(max-width:1120px){.sidebar{width:245px;padding:24px 12px}.reading{margin-left:245px;padding:25px 20px}.paper{padding:30px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:760px){body{font-size:16px}.sidebar{position:static;width:auto;max-height:none}.sidebar nav{display:none}.sidebar:has(details[open]) nav{display:block}.mobile{display:block}.reading{margin:0;padding:14px}.paper{padding:23px 18px}.landing{padding:18px 14px}.hero{padding:27px 24px}.hero h1{font-size:29px}h1{font-size:27px}h2{font-size:23px}.cards{grid-template-columns:1fr}th,td{min-width:110px;padding:10px}}
@media print{.sidebar,.actions,.mobile{display:none}.reading{margin:0;padding:0}.paper{padding:0;border:0;box-shadow:none}body{background:white}h2,h3{break-after:avoid}pre,table,img{break-inside:avoid}}
'''


def strip_frontmatter(text):
    return re.sub(r'\A---\n[\s\S]*?\n---\n','',text,count=1)


def math_items(text):
    def blank(m):return re.sub(r'[^\n]',' ',m[0])
    masked=INLINE.sub(blank,FENCES.sub(blank,text))
    return [dict(start=m.start(),end=m.end(),tex=m[1] if m[1] is not None else m[2],display=m[1] is not None) for m in MATH.finditer(masked)]


def slug(text):
    text=html.unescape(re.sub('<[^>]*>','',text)).strip().lower()
    text=re.sub(r'[^\w\s\-\u4e00-\u9fff]','',text)
    return re.sub(r'\s+','-',text)


def title(raw):
    return re.search(r'^#\s+(.+)',strip_frontmatter(raw),re.M)[1].strip()


def collect():
    ordered=[]
    for p in sorted((ROOT/'docs/common').glob('0[12]_*.md')):ordered.append((p,'背景与实验准备','common_'+p.name[:2]))
    for part,label in [('mbist','MBIST'),('lbist','LBIST')]:
        for p in sorted((ROOT/'docs'/part).glob('[0-9][0-9]_*.md')):ordered.append((p,label,part+'_'+p.name[:2]))
    for p in sorted((ROOT/'docs/common').glob('*.md')):
        if p.name[:2] not in ('01','02'):ordered.append((p,'联合设计与研究','common_'+p.name[:2]))
    extras=[(ROOT/'README.md','使用说明','index')]
    for part in ['mbist','lbist']:extras.append((ROOT/'docs'/part/'README.md','使用说明','index_'+part))
    for part in ['bist_reference','mbist_tessent','lbist_tessent']:extras.append((ROOT/'labs'/part/'README.md','实验说明','lab_'+part))
    docs=[]
    for p,group,key in ordered+extras:
        raw=p.read_text(encoding='utf-8')
        docs.append(dict(path=p,source=p.relative_to(ROOT).as_posix(),group=group,key=key,title=title(raw),raw=raw,chapter=p in [x[0] for x in ordered]))
    return docs


class Renderer(mistune.HTMLRenderer):
    def __init__(self, source, targets):
        super().__init__(escape=False)
        self.source=source;self.targets=targets;self.occurrences={}
    def convert_url(self,url):
        parsed=urlsplit(url)
        if parsed.scheme or url.startswith('//'):return url
        current=self.source['path']
        target=(current.parent/unquote(parsed.path)).resolve() if parsed.path else current
        fragment=unquote(parsed.fragment)
        if target in self.targets:
            doc=self.targets[target]
            frag=slug(fragment) if fragment else ''
            return doc['key']+'.html'+('#'+frag if frag else '')
        relative=os.path.relpath(target,ROOT/'html').replace(os.sep,'/')
        return quote(relative,safe='/._-')+('#'+quote(fragment) if fragment else '')
    def link(self,text,url,title=None):return super().link(text,self.convert_url(url),title)
    def image(self,text,url,title=None):
        target=self.convert_url(url)
        return '<a href="'+html.escape(target,quote=True)+'" target="_blank" rel="noopener">'+super().image(text,target,title)+'</a>'
    def heading(self,text,level,**attrs):
        key=slug(text);count=self.occurrences.get(key,0)
        self.occurrences[key]=count+1
        if count:key+='-'+str(count)
        return f'<h{level} id="{html.escape(key,quote=True)}">{text}</h{level}>\n'
    def table(self,text):return '<div class="table-wrap"><table>'+text+'</table></div>\n'


def make_body(doc,targets,rendered,unique):
    text=strip_frontmatter(doc['raw']); replacements={}
    for item in reversed(math_items(text)):
        idx=unique[(item['tex'],item['display'])]
        marker=f'BISTMATHITEM{len(replacements):06d}END'
        fragment=rendered[idx]['html']
        fragment=('<div class="math-display">'+fragment+'</div>') if item['display'] else ('<span class="math-inline">'+fragment+'</span>')
        replacements[marker]=(fragment,item['display'])
        text=text[:item['start']]+('\n\n'+marker+'\n\n' if item['display'] else marker)+text[item['end']:]
    renderer=Renderer(doc,targets)
    markdown=mistune.create_markdown(renderer=renderer,plugins=['table','footnotes','url','strikethrough'])
    body=markdown(text)
    for marker,(fragment,display) in replacements.items():
        if display:body=body.replace('<p>'+marker+'</p>',fragment)
        body=body.replace(marker,fragment)
    counts={}
    def unique_footnote(match):
        key=match[1];count=counts.get(key,0);counts[key]=count+1
        return 'id="'+key+('-'+str(count) if count else '')+'"'
    body=re.sub(r'id="(fnref-\d+)"',unique_footnote,body)
    return body,len(replacements)


def navigation(docs,current=''):
    content=[];group=None
    for d in docs:
        if not d['chapter']:continue
        if group!=d['group']:
            group=d['group'];content.append('<div class="nav-group">'+html.escape(group)+'</div>')
        href=d['key']+'.html'
        content.append(f'<a class="{"current" if d["key"]==current else ""}" href="{href}">{html.escape(d["title"])}</a>')
    home='../阅读入口.html'
    return '<aside class="sidebar"><div class="brand">BIST 实操手册</div><div class="sub">MemoryBIST · LogicBIST<br>原理、计算、脚本与验证</div><a href="'+quote(home)+'">返回阅读入口</a><details class="mobile"><summary>展开章节目录</summary></details><nav>'+''.join(content)+'</nav></aside>'


def page(title,body,nav,source):
    source_url=quote(os.path.relpath(source,ROOT/'html').replace(os.sep,'/'),safe='/._-')
    source_link='<p><a href="'+source_url+'" download>下载本页 Markdown 源文件</a></p>'
    return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+' · BIST 实操手册</title><link rel="stylesheet" href="book.css"></head><body>'+nav+'<div class="reading"><main class="paper"><div class="eyebrow">TESSENT · BIST HANDBOOK</div>'+source_link+body+'<div class="footer">研究资料检索截至 2026-11-20。公式与插图可离线阅读；工程脚本及实验结果见配套目录。</div></main></div></body></html>'


def main():
    docs=collect();targets={d['path'].resolve():d for d in docs}
    unique={}
    for d in docs:
        for item in math_items(strip_frontmatter(d['raw'])):unique.setdefault((item['tex'],item['display']),len(unique))
    items=[dict(tex=tex,display=display) for tex,display in unique]
    with tempfile.TemporaryDirectory(prefix='bist_math_') as td:
        input_path=Path(td)/'input.json';output_path=Path(td)/'output.json'
        input_path.write_text(json.dumps(items,ensure_ascii=False))
        subprocess.run([shutil.which('node') or 'node',str(ROOT/'tools/render_math.js'),str(input_path),str(output_path)],check=True)
        rendered=json.loads(output_path.read_text())
    folder=ROOT/'html';folder.mkdir(exist_ok=True)
    (folder/'book.css').write_text(CSS)
    reports=[]
    for d in docs:
        body,count=make_body(d,targets,rendered,unique)
        destination=folder/(d['key']+'.html')
        destination.write_text(page(d['title'],body,navigation(docs,d['key']),d['path']),encoding='utf-8')
        reports.append(dict(source=d['source'],html=destination.relative_to(ROOT).as_posix(),title=d['title'],group=d['group'],key=d['key'],chapter=d['chapter'],math_count=count,source_sha256=hashlib.sha256(d['raw'].encode()).hexdigest()))
    groups=[]
    descriptions={"背景与实验准备":"系统结构、工程输入和实验环境。","MBIST":"宏识别、March 算法、可编程控制器、分组、修复和实现。","LBIST":"PRPG、扫描、MISR、测试点、覆盖率和 Tessent 流程。","联合设计与研究":"联合集成、近期学术研究、版本与资料说明。"}
    for group in dict.fromkeys(d['group'] for d in docs if d['chapter']):
        cards=[]
        for d in docs:
            if d['chapter'] and d['group']==group:
                cards.append('<a class="card" href="html/'+d['key']+'.html"><div class="number">'+html.escape(group)+'</div><h3>'+html.escape(d['title'])+'</h3><p>'+descriptions[group]+'</p></a>')
        groups.append('<h2>'+html.escape(group)+'</h2><div class="cards">'+''.join(cards)+'</div>')
    landing='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BIST 原理与 Tessent 实操手册</title><link rel="stylesheet" href="html/book.css"></head><body><main class="landing"><section class="hero"><div class="eyebrow">MEMORYBIST · LOGICBIST</div><h1>BIST 原理与 Tessent 实操手册</h1><p>从故障激活与响应观察出发，计算测试算法，组织工具工程，并通过可执行程序检查每个关键步骤。</p><div class="actions"><a class="button" href="html/common_01.html">从背景开始阅读</a><a class="button secondary" href="html/index_mbist.html">MBIST 章节目录</a><a class="button secondary" href="html/index_lbist.html">LBIST 章节目录</a><a class="button secondary" href="html/index.html">脚本与实验入口</a><a class="button secondary" href="插图索引.html">查看技术插图</a></div><div class="meta">10 章 MBIST · 8 章 LBIST · 背景、集成与研究 · Markdown 与离线 HTML</div></section>'''+''.join(groups)+'''<div class="footer">配套 Tcl、Python、SystemVerilog、CSV 轨迹和检查结果均位于解压目录中。保持目录结构即可离线阅读。</div></main></body></html>'''
    (ROOT/'阅读入口.html').write_text(landing,encoding='utf-8')
    gallery=[]
    import xml.etree.ElementTree as ET
    for group in ['common','mbist','lbist']:
        for p in sorted((ROOT/'assets'/group).glob('*.svg')):
            tree=ET.parse(p);t=tree.findtext('{http://www.w3.org/2000/svg}title') or tree.getroot().get('aria-label') or p.stem
            rel=p.relative_to(ROOT).as_posix()
            gallery.append('<section class="gallery"><h2>'+html.escape(t)+'</h2><img src="'+quote(rel)+'" alt="'+html.escape(t,quote=True)+'"><p><a href="'+quote(rel)+'">SVG 源文件</a> · <a href="'+quote(str(Path(rel).with_suffix('.png')))+'">PNG 文件</a></p></section>')
    (ROOT/'插图索引.html').write_text('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BIST 技术插图</title><link rel="stylesheet" href="html/book.css"></head><body><main class="landing"><h1>BIST 技术插图</h1><p><a href="阅读入口.html">返回阅读入口</a></p>'+''.join(gallery)+'</main></body></html>',encoding='utf-8')
    manifest=dict(chapters=sum(d['chapter'] for d in docs),pages=reports,unique_formulas=len(items),formula_occurrences=sum(r['math_count'] for r in reports),figures=len(gallery),offline=True)
    (ROOT/'checks/html_export.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f"Built {len(reports)} reading pages, {manifest['chapters']} chapters, {len(items)} unique formulas, {len(gallery)} figures.")


if __name__=='__main__':main()
