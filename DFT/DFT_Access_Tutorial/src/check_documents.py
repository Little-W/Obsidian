"""Validate local document structure, references, and illustration assets."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = ["落地", "钉死", "门禁", "链路", "夹具", "探针", "基线", "收掉", "追溯", "冒烟", "烟测",
             "全量", "验收矩阵", "颗粒度", "口径", "证据", "关键一刀", "约定", "合同"]


class PageElements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.images = [], [], []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "a" and "href" in values:
            self.links.append(values["href"])
        if tag == "img" and "src" in values:
            self.images.append(values["src"])


def check_html():
    records = []
    paths = [ROOT/"阅读入口.html"] + sorted((ROOT/"html").glob("*.html")) + [ROOT/"插图索引.html"]
    for path in paths:
        page = PageElements()
        page.feed(path.read_text())
        assert len(page.ids) == len(set(page.ids)), (path.name, "duplicate IDs")
        for target in page.links:
            parts = urlsplit(target)
            if parts.scheme:
                continue
            if parts.path:
                assert (path.parent/unquote(parts.path)).exists(), (path.name, target)
            elif parts.fragment:
                assert unquote(parts.fragment) in page.ids, (path.name, target)
        for source in page.images:
            if not source.startswith("data:"):
                assert (path.parent/unquote(source)).exists(), (path.name, source)
        records.append({"file":path.relative_to(ROOT).as_posix(), "anchors":len(page.ids),
                        "images":len(page.images), "passed":True})
    (ROOT/"checks"/"html_checks.json").write_text(json.dumps(
        {"pages":len(records),"checks":records,"passed":True},ensure_ascii=False,indent=2)+'\n')
    return len(records)


def check():
    chapters = sorted(p for p in ROOT.glob("*.md") if re.match(r"\d\d_", p.name))
    assert len(chapters) == 14
    records, all_definitions = [], set()
    for path in chapters + [ROOT / "README.md"]:
        text = path.read_text()
        assert len(re.findall(r"^# ", text, re.M)) == 1, path.name
        for word in FORBIDDEN:
            assert word not in text, (path.name, word)
        definitions = re.findall(r"^\[\^([^\]]+)\]:", text, re.M)
        assert len(definitions) == len(set(definitions)), path.name
        used = set(re.findall(r"\[\^([^\]]+)\](?!:)", text))
        assert used <= set(definitions), (path.name, used-set(definitions))
        assert not all_definitions.intersection(definitions), (path.name, "duplicate cross-chapter footnote")
        all_definitions.update(definitions)
        links = re.findall(r"!?\[[^\]\n]*\]\(([^)\n]+)\)", text)
        local_count = 0
        for target in links:
            parsed = urlsplit(target)
            if parsed.scheme or not parsed.path:
                continue
            target_path = path.parent / unquote(parsed.path)
            assert target_path.exists(), (path.name, target)
            local_count += 1
        records.append({"file":path.name, "footnotes":len(definitions),
                        "local_links":local_count, "passed":True})
    svgs = sorted((ROOT / "assets" / "svg").glob("*.svg"))
    assert len(svgs) == 21
    for path in svgs:
        node = ET.parse(path).getroot()
        assert node.tag.endswith("svg") and "viewBox" in node.attrib, path.name
        assert (ROOT / "assets" / "png" / (path.stem+'.png')).exists(), path.name
    html = (ROOT / "阅读入口.html").read_text()
    assert not re.search(r'<(?:script|link)[^>]+(?:src|href)="https?://', html)
    assert len(re.findall(r'<img[^>]+src="data:image/svg\+xml;base64,', html)) >= 21
    assert "<math" in html
    html_pages = check_html()
    data = {"chapters":len(chapters), "figures":len(svgs), "footnotes":len(all_definitions), "html_pages":html_pages,
            "markdown":records, "offline_html":True, "passed":True}
    (ROOT / "checks" / "document_checks.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    print(f"Document checks passed: {len(chapters)} chapters, {len(svgs)} figures, {len(all_definitions)} footnotes")


if __name__ == "__main__":
    check()
