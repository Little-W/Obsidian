#!/usr/bin/env python3
"""Measure SVG glyphs with Inkscape and check the explicit drawing geometry."""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from validate_precise_figures import validate

ROOT = Path(__file__).resolve().parents[1]
NS = {'s': 'http://www.w3.org/2000/svg'}


def coordinates(text):
    values = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', text)]
    return [values[i:i + 2] for i in range(0, len(values), 2)]


def dataset(element):
    out = {}
    for k, value in element.attrib.items():
        if k.startswith('data-'):
            chunks = k[5:].split('-')
            out[chunks[0] + ''.join(x.title() for x in chunks[1:])] = value
    return out


def inspect(path):
    proc = subprocess.run(['inkscape', str(path), '--query-all'], text=True, capture_output=True, check=True)
    boxes = {}
    for line in proc.stdout.splitlines():
        fields = line.split(',')
        if len(fields) == 5:
            boxes[fields[0]] = list(map(float, fields[1:]))
    tree = ET.parse(path).getroot()
    vb = list(map(float, tree.attrib['viewBox'].split()))
    v = {'width': vb[2], 'height': vb[3], 'texts': [], 'rects': [],
         'connectors': [], 'rules': [], 'junctions': [], 'raster_images': 0, 'markers': []}
    for e in tree.iter():
        tag = e.tag.split('}')[-1]
        a = e.attrib
        if tag == 'text':
            if a['id'] not in boxes:
                raise ValueError('Missing rendered text: ' + a['id'])
            v['texts'].append({'id': a['id'], 'text': ''.join(e.itertext()), 'box': boxes[a['id']],
                               'size': float(a['font-size']), 'owner': a.get('data-owner'),
                               'padding': float(a.get('data-padding', 0))})
        elif tag == 'rect' and 'data-kind' in a:
            v['rects'].append({'id': a['id'], 'box': [float(a[k]) for k in ['x', 'y', 'width', 'height']],
                               'kind': a['data-kind'], 'stroke': a.get('stroke', 'none'),
                               'stroke_width': float(a.get('stroke-width', 0))})
        elif tag == 'polyline':
            item = {'id': a['id'], 'points': coordinates(a['points']), 'width': float(a.get('stroke-width', 1))}
            if a.get('data-kind') == 'connector':
                item.update(arrow='marker-end' in a, data=dataset(e))
                v['connectors'].append(item)
            else:
                v['rules'].append(item)
        elif tag == 'circle' and a.get('data-kind') == 'junction':
            v['junctions'].append({'id': a['id'], 'x': float(a['cx']), 'y': float(a['cy'])})
        elif tag == 'image':
            v['raster_images'] += 1
        elif tag == 'marker':
            v['markers'].append({'id': a['id'], 'refX': a['refX']})
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--png', action='store_true')
    args = ap.parse_args()
    if not shutil.which('inkscape'):
        raise SystemExit('Install Inkscape to measure and render the SVG figures.')
    report, measurements = [], {}
    for path in sorted((ROOT/'assets').glob('*.svg')):
        relative = str(path.relative_to(ROOT))
        v = inspect(path)
        issues = validate(v)
        if v['raster_images']:
            issues.append({'kind': 'embedded_raster'})
        if any(float(m['refX']) != 14 for m in v['markers']):
            issues.append({'kind': 'arrow_marker_tip_mismatch'})
        if args.png:
            dest = path.parent/'png'/path.with_suffix('.png').name
            dest.parent.mkdir(exist_ok=True)
            subprocess.run(['inkscape', str(path), '--export-type=png', '--export-filename=' + str(dest)],
                           text=True, capture_output=True, check=True)
        measurements[relative] = v
        report.append({'file': relative, 'text_objects': len(v['texts']), 'connectors': len(v['connectors']),
                       'arrowheads': sum(e['arrow'] for e in v['connectors']), 'issues': issues})
        print(relative, 'PASS' if not issues else issues)
    result = {'method': 'Inkscape rendered glyph bounds and exact SVG port/segment geometry',
              'figures': len(report), 'text_objects': sum(x['text_objects'] for x in report),
              'connectors': sum(x['connectors'] for x in report),
              'arrowheads': sum(x['arrowheads'] for x in report),
              'issue_count': sum(len(x['issues']) for x in report), 'results': report}
    result['passed'] = result['issue_count'] == 0
    (ROOT/'checks/precise_geometry_validation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    (ROOT/'checks/rendered_figure_geometry.json').write_text(json.dumps(measurements, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'results'}, ensure_ascii=False))
    if not result['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
