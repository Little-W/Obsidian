#!/usr/bin/env python3
"""Check HTML references, embedded assets, and MathML with the standard library."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
from html.parser import HTMLParser
import base64
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PORTABLE = ROOT/'扫描链与ATPG设计教程_完整阅读版.html'

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.resources = []
        self.math_count = 0
        self.math_errors = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        for field in ('href', 'src', 'data-normal', 'data-debug'):
            if field in attrs:
                self.links.append(attrs[field])
        if tag in ('img', 'script', 'iframe', 'link'):
            uri = attrs.get('src') or attrs.get('href')
            if uri:
                self.resources.append(uri)
        if tag == 'math':
            self.math_count += 1
        if tag == 'merror':
            self.math_errors += 1

def main():
    paths = sorted(ROOT.glob('*.html')) + sorted((ROOT/'html').glob('*.html'))
    parsed, errors, math_nodes = {}, [], 0
    for path in paths:
        source = path.read_text()
        page = Page()
        page.feed(source)
        parsed[path.resolve()] = page
        if len(page.ids) != len(set(page.ids)):
            errors.append({'file': str(path.relative_to(ROOT)), 'error': 'duplicate_ids'})
        if page.math_errors:
            errors.append({'file': str(path.relative_to(ROOT)), 'error': 'mathml_error_node'})
        if re.search(r'turn\d+(?:view|search|file)\d+|MATHPLACEHOLDER', source):
            errors.append({'file': str(path.relative_to(ROOT)), 'error': 'internal_reference'})
        for expression in re.findall(r'<math\b[\s\S]*?</math>', source):
            try:
                ET.fromstring(expression)
                math_nodes += 1
            except ET.ParseError as exc:
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'invalid_mathml', 'detail': str(exc)})
    local_links, embedded = 0, set()
    for path, page in parsed.items():
        for uri in page.links:
            parts = urlsplit(uri)
            if parts.scheme == 'data':
                if uri not in embedded:
                    embedded.add(uri)
                    try:
                        header, payload = uri.split(',', 1)
                        if ';base64' not in header:
                            raise ValueError('Expected base64 data URI')
                        data = base64.b64decode(payload, validate=True)
                        if header.startswith('data:image/svg+xml'):
                            ET.fromstring(data)
                        if header.startswith('data:application/json'):
                            json.loads(data)
                        if header.startswith('data:image/png') and not data.startswith(b'\x89PNG\r\n\x1a\n'):
                            raise ValueError('Invalid PNG signature')
                    except Exception as exc:
                        errors.append({'file': str(path.relative_to(ROOT)), 'error': 'invalid_embedded_asset', 'detail': str(exc)})
                continue
            if parts.scheme or uri.startswith('//'):
                continue
            local_links += 1
            dest = (path.parent/unquote(parts.path)).resolve() if parts.path else path
            if not dest.is_file():
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'missing_target', 'target': uri})
            elif parts.fragment and dest in parsed and unquote(parts.fragment) not in parsed[dest].ids:
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'missing_anchor', 'target': uri})
        for uri in page.resources:
            if urlsplit(uri).scheme in ('http', 'https') or uri.startswith('//'):
                errors.append({'file': str(path.relative_to(ROOT)), 'error': 'external_runtime_resource', 'target': uri})
    portable = parsed[PORTABLE.resolve()]
    for uri in portable.resources:
        if not uri.startswith('data:'):
            errors.append({'file': PORTABLE.name, 'error': 'portable_resource_not_embedded', 'target': uri})
    for uri in portable.links:
        parts = urlsplit(uri)
        if not parts.scheme and parts.path:
            errors.append({'file': PORTABLE.name, 'error': 'portable_link_requires_local_file', 'target': uri})
    exported = json.loads((ROOT/'checks/html_export.json').read_text())
    if portable.math_count != exported['total_math']:
        errors.append({'error': 'portable_math_count_mismatch'})
    report = {'scope': 'Static HTML references, asset payloads and MathML syntax.',
              'pages': len(paths), 'local_links': local_links, 'embedded_assets': len(embedded),
              'mathml_nodes_checked': math_nodes, 'portable_math_expressions': portable.math_count,
              'external_runtime_resources': 0, 'errors': errors, 'passed': not errors}
    (ROOT/'checks/html_validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
