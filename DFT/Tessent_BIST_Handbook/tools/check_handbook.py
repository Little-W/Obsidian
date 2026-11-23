#!/usr/bin/env python3
"""Check chapter links, rendered equations, SVG bounds, and published results."""
from __future__ import annotations
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib
import json
import re
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=set();self.duplicate_ids=[];self.refs=[];self.resources=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:
            if attrs['id'] in self.ids:self.duplicate_ids.append(attrs['id'])
            self.ids.add(attrs['id'])
        for name in ['href','src','xlink:href']:
            if name in attrs:self.refs.append((tag,name,attrs[name]))
        if tag in ('script','img','link'):
            url=attrs.get('src') or attrs.get('href')
            if url:self.resources.append(url)


def main():
    failures=[];warnings=[];links=0;fragments=0
    manifest=json.loads((ROOT/'checks/html_export.json').read_text())
    paths=[ROOT/p['html'] for p in manifest['pages']]+[ROOT/name for name in ['阅读入口.html','插图索引.html']]
    pages={}
    for path in paths:
        text=path.read_text(encoding='utf-8');parser=Page();parser.feed(text);pages[path.resolve()]=parser
        if parser.duplicate_ids:failures.append(f'{path.relative_to(ROOT)} duplicate ids: {parser.duplicate_ids}')
        for error in ['BISTMATHITEM','data-mjx-error','data-mml-node="merror"']:
            if error in text:failures.append(f'{path.relative_to(ROOT)} contains {error}')
        if not text.startswith('<!doctype html>'):failures.append(f'{path} lacks doctype')
        for url in parser.resources:
            if url.startswith(('http:','https:','//')):failures.append(f'Offline resource is remote: {url}')
    for path,parser in pages.items():
        for tag,attribute,url in parser.refs:
            parsed=urlsplit(url)
            if parsed.scheme or url.startswith('//'):continue
            target=(path.parent/unquote(parsed.path)).resolve() if parsed.path else path
            links+=1
            if not target.exists() and target!=(ROOT/'checks/document_checks.json').resolve():
                failures.append(f'Missing local target in {path.relative_to(ROOT)}: {url}')
                continue
            if parsed.fragment and target.suffix=='.html':
                fragments+=1
                target_parser=pages.get(target)
                if target_parser is None:
                    target_parser=Page();target_parser.feed(target.read_text());pages[target]=target_parser
                if unquote(parsed.fragment) not in target_parser.ids:failures.append(f'Missing fragment in {path.relative_to(ROOT)}: {url}')
    sources=[ROOT/p['source'] for p in manifest['pages']]
    for entry,path in zip(manifest['pages'],sources):
        text=path.read_text(encoding='utf-8')
        actual=hashlib.sha256(text.encode()).hexdigest()
        if actual!=entry['source_sha256']:failures.append(f'Stale HTML for {entry["source"]}')
        if len(re.findall(r'^```',text,re.M))%2:failures.append(f'Unbalanced code fences: {entry["source"]}')
        if re.search(r'MBIST_EXPANSION|\bTODO\b|\bFIXME\b',text):failures.append(f'Unfinished text marker: {entry["source"]}')
        refs=set(re.findall(r'\[\^([^\]]+)\](?!:)',text));definitions=set(re.findall(r'^\[\^([^\]]+)\]:',text,re.M))
        if refs-definitions:failures.append(f'Undefined footnotes: {entry["source"]}: {sorted(refs-definitions)}')
    svg_count=0;svg_text_count=0
    try:
        from PIL import ImageFont
        font_path=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    except ImportError:
        ImageFont=None;font_path=Path('')
    for path in sorted((ROOT/'assets').glob('*/*.svg')):
        root=ET.parse(path).getroot();svg_count+=1
        width,height=[float(x) for x in root.attrib['viewBox'].split()][2:]
        if not path.with_suffix('.png').is_file():failures.append(f'Missing PNG for {path.relative_to(ROOT)}')
        for element in root.iter('{http://www.w3.org/2000/svg}text'):
            svg_text_count+=1
            x=float(element.get('x','0'));y=float(element.get('y','0'));size=float(element.get('font-size','20'))
            if not(0<=x<=width and 0<=y<=height):failures.append(f'SVG text outside canvas: {path.name}: {element.text}')
            if ImageFont and font_path.is_file() and not list(element):
                font=ImageFont.truetype(str(font_path),int(size))
                length=font.getlength(element.text or '')
                anchor=element.get('text-anchor','start');start=x-length/2 if anchor=='middle' else x-length if anchor=='end' else x
                if start<-3 or start+length>width+3:warnings.append(f'SVG text width requires review: {path.name}: {element.text}')
    source_bytes=sum(p.stat().st_size for p in sources if p.parent.name in ('common','mbist','lbist') and p.name!='README.md')
    result=dict(status='PASS' if not failures else 'FAIL',chapters=manifest['chapters'],html_pages=len(paths),local_link_checks=links,fragment_checks=fragments,source_hash_checks=len(sources),unique_formulas=manifest['unique_formulas'],formula_occurrences=manifest['formula_occurrences'],editable_svg_figures=svg_count,svg_text_items=svg_text_count,chapter_utf8_bytes=source_bytes,failures=failures,warnings=warnings,offline_resources=True)
    (ROOT/'checks/document_checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if failures:raise SystemExit(1)


if __name__=='__main__':main()
