"""Build Markdown, offline HTML, and individual chapter reading pages."""
from pathlib import Path
from html import escape
import base64
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TITLE = "IEEE 1149.1、1500与1687：DFT测试访问教程"
CSS = """
:root{--ink:#17324d;--blue:#145da0;--teal:#007f7a;--rule:#ccd8e3}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;color:var(--ink);background:#f3f6fa;font-family:'Noto Sans CJK SC','Microsoft YaHei',sans-serif;font-size:16px;line-height:1.9}
a{color:#145da0;text-underline-offset:3px}a:hover{color:#007f7a}nav{position:fixed;left:0;top:0;bottom:0;width:285px;overflow:auto;padding:26px 20px;background:#fff;border-right:1px solid var(--rule)}
nav h2{font-size:19px;margin:0 0 18px}nav a{display:block;font-size:14px;line-height:1.55;padding:8px 9px;text-decoration:none;border-radius:7px}nav a:hover{background:#eaf3fc}
main{max-width:1200px;margin:0 35px 0 320px;background:#fff;padding:44px 54px 80px;box-shadow:0 3px 15px #12345008}
header{border-bottom:3px solid var(--blue);padding-bottom:24px;margin-bottom:38px}header p{color:#50657a}h1{font-size:33px;line-height:1.5;margin:0 0 20px;color:#123d66}h2{font-size:29px;line-height:1.5;margin:64px 0 25px;border-bottom:2px solid var(--blue);padding-bottom:12px;color:#123d66}h3{font-size:23px;margin:40px 0 15px;color:#145da0}h4{font-size:19px;margin:26px 0 10px;color:#007f7a}h5{font-size:17px}
p{margin:13px 0}strong{font-weight:700}table{border-collapse:collapse;width:100%;margin:24px 0;font-size:14px;line-height:1.7;table-layout:auto}th,td{border:1px solid var(--rule);padding:10px 12px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#eaf3fc;color:#123d66}tr:nth-child(even) td{background:#f7f9fc}
code{font-family:'DejaVu Sans Mono',monospace;font-size:.91em;overflow-wrap:anywhere;background:#edf3f7;border-radius:3px;padding:1px 4px}pre{background:#f1f5fa;border-left:4px solid #6c8ead;padding:19px 21px;overflow:auto;font-size:14px;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}pre code{background:none;padding:0}
figure{margin:30px 0;break-inside:avoid}img{display:block;max-width:100%;height:auto;margin:24px auto}figure img{margin:0 auto}figcaption{font-size:14px;color:#50657a;line-height:1.7;margin-top:10px}blockquote{margin:20px 0;border-left:4px solid #007f7a;background:#eef8f5;padding:10px 20px}
math{font-size:1.1em}math[display=block]{overflow:auto;max-width:100%;padding:15px 0}.footnotes{font-size:13px;overflow-wrap:anywhere}sup{line-height:0}li{margin:6px 0}.chapter-anchor{scroll-margin-top:20px}.book-meta{padding:18px;background:#eaf3fc;border-radius:10px}.table-wrap{overflow:auto}
@media(max-width:1100px){nav{position:static;width:auto;border-right:0;border-bottom:1px solid var(--rule)}nav a{display:inline-block;max-width:48%;vertical-align:top}main{margin:0;padding:30px 24px;max-width:none}h1{font-size:27px}h2{font-size:25px}}
@page{size:A4;margin:17mm 16mm 18mm} @media print{html{scroll-behavior:auto}body{background:white;font-size:10.5pt;line-height:1.65}nav{display:none}main{box-shadow:none;margin:0;max-width:none;padding:0}header{margin-bottom:20px}h1{font-size:24pt}h2{break-before:page;font-size:21pt;margin:0 0 17pt}h3{font-size:15pt;margin:22pt 0 10pt}h4{font-size:12pt}h2,h3,h4,h5{break-after:avoid}p,li{orphans:3;widows:3}table{font-size:8.7pt;line-height:1.55}tr{break-inside:avoid}thead{display:table-header-group}th,td{padding:6pt}pre{font-size:8pt;line-height:1.5;break-inside:avoid}figure{break-inside:avoid;margin:15pt 0}img{max-height:218mm;object-fit:contain}figcaption{font-size:9pt}a{color:#17324d;text-decoration:none}.footnotes{font-size:8.5pt}.no-print{display:none}math[display=block]{overflow:visible}}
"""


def strip_metadata(text):
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()


def chapter_paths():
    return sorted(p for p in ROOT.glob("*.md") if re.match(r"\d\d_", p.name))


def pandoc(text):
    result = subprocess.run(["pandoc", "--from=markdown+tex_math_dollars+pipe_tables+footnotes+autolink_bare_uris",
                             "--to=html5", "--mathml", "--wrap=none"],
                            input=text, text=True, capture_output=True, check=True)
    if result.stderr.strip():
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def embedded_images(body):
    def replace(match):
        name = match.group(1)
        if name.startswith("data:"):
            return match.group(0)
        path = ROOT / name
        if not path.exists():
            raise FileNotFoundError(path)
        mime = "image/svg+xml" if path.suffix == ".svg" else "image/png"
        data = base64.b64encode(path.read_bytes()).decode()
        return 'src="data:' + mime + ';base64,' + data + '"'
    return re.sub(r'src="(assets/[^\"]+)"', replace, body)


def figure_captions(body):
    return re.sub(r'<p>(<img[^>]+/?>)</p>\s*<p><em>(.*?)</em></p>',
                  r'<figure>\1<figcaption>\2</figcaption></figure>', body, flags=re.S)


def layout(body, navigation, title=TITLE):
    return ("<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{escape(title)}</title><style>{CSS}</style></head><body>"
            f"<nav aria-label=\"章节导航\"><h2>DFT测试访问教程</h2>{navigation}</nav>"
            f"<main>{body}</main></body></html>")


def main():
    chapters = chapter_paths()
    mapping = {p.name:"chapter-"+p.name[:2] for p in chapters}
    mapping["README.md"] = "book-top"
    navigation = '<a href="#book-top">阅读导航</a>'
    combined = [f'<a id="book-top"></a>\n\n# {TITLE}\n\n',
                '**结合MBIST、LBIST与边界扫描，学习测试资源的选择、配置、启动和结果读取。**\n\n',
                '正文为14份分章文档，配套21张彩色矢量插图和可运行数字行为算例。资料核对日期：2026年11月20日。\n\n',
                '### 内容目录\n\n| 编号 | 章节 |\n|---|---|\n']
    for path in chapters:
        chapter_title = next(line[2:] for line in strip_metadata(path.read_text()).splitlines() if line.startswith('# '))
        combined.append(f'| {path.name[:2]} | [{chapter_title[3:]}](#{mapping[path.name]}) |\n')
    combined.append('\n')
    info = []
    for path in chapters:
        raw = strip_metadata(path.read_text())
        title = next(line[2:] for line in raw.splitlines() if line.startswith("# "))
        cid = mapping[path.name]
        navigation += f'<a href="#{cid}">{escape(title)}</a>'
        lines, in_code = [], False
        for line in raw.splitlines():
            if line.startswith("```"):
                in_code = not in_code
            if not in_code and re.match(r"^#{1,5} ", line):
                line = "#"+line
            lines.append(line)
        combined += [f'<a class="chapter-anchor" id="{cid}"></a>\n\n', "\n".join(lines), "\n\n"]
        info.append({"file":path.name, "title":title, "characters":len(raw),
                     "chinese_characters":len(re.findall(r"[\u4e00-\u9fff]", raw))})
    combined_text = "".join(combined)
    (ROOT / "完整教程.md").write_text(combined_text)
    body = figure_captions(embedded_images(pandoc(combined_text)))
    for filename, anchor in mapping.items():
        body = body.replace('href="'+filename+'"', 'href="#'+anchor+'"')
        from urllib.parse import quote
        body = body.replace('href="'+quote(filename)+'"', 'href="#'+anchor+'"')
    html = layout(body, navigation)
    (ROOT / "阅读入口.html").write_text(html)
    (ROOT / "html").mkdir(exist_ok=True)
    chapter_nav = ''.join(f'<a href="../html/{p.stem}.html">{escape(next(line[2:] for line in strip_metadata(p.read_text()).splitlines() if line.startswith("# ")))}</a>' for p in chapters)
    for path in chapters:
        local = figure_captions(pandoc(strip_metadata(path.read_text())))
        local = local.replace('src="assets/', 'src="../assets/')
        for target in chapters:
            local = local.replace(target.name, target.stem+'.html')
            local = local.replace(quote(target.name), quote(target.stem+'.html'))
        local = local.replace('href="README.md"', 'href="../阅读入口.html"')
        local = local.replace('href="src/', 'href="../src/').replace('href="checks/', 'href="../checks/')
        (ROOT / "html" / (path.stem+'.html')).write_text(layout(local, chapter_nav, path.stem))
    index = '<h1>插图索引</h1><p>所有插图提供SVG、PNG和生成源码。</p>'
    records = json.loads((ROOT / "checks" / "figure_checks.json").read_text())["figures"]
    for record in records:
        name = record["file"]
        index += f'<h3>{escape(record["title"])}</h3><p><a href="assets/svg/{name}">SVG</a> · <a href="assets/png/{name[:-4]}.png">PNG</a></p><img src="assets/svg/{name}" alt="{escape(record["title"])}">'
    (ROOT / "插图索引.html").write_text(layout(index, '<a href="阅读入口.html">返回阅读入口</a>', "插图索引"))
    (ROOT / "checks" / "book_manifest.json").write_text(json.dumps(
        {"title":TITLE, "chapter_count":len(chapters), "chapters":info,
         "chinese_characters":sum(item["chinese_characters"] for item in info),
         "html_bytes":len(html.encode()), "figure_count":len(records)}, ensure_ascii=False, indent=2)+'\n')
    print(f"Book generated: {len(chapters)} chapters, {len(records)} figures")


if __name__ == "__main__":
    main()
