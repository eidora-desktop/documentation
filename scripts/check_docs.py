"""Check local guide structure, links, screenshots, provenance, and privacy."""
from pathlib import Path
from collections import Counter
import csv
import math
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib
import json
import re
import struct
import xml.etree.ElementTree as ET
from update_navigation import guide_pages, navigation, related

ROOT = Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.refs, self.images, self.current, self.sections = [], [], [], [], []
        self.h1 = 0
        self.search_bodies, self.search_triggers, self.search_sections = 0, 0, []
        self.moved, self.enlargements = set(), []
        self.feed(path.read_text())
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if tag == 'a' and 'id' in a and a.get('href', '').endswith('#' + a['id']):
            self.moved.add(a['id'])
        if tag == 'a' and 'image-link' in a.get('class', '').split() and self.sections:
            self.enlargements.append((a['href'], self.sections[-1]))
        for key in ('href', 'src'):
            if key in a: self.refs.append(a[key])
        if tag == 'img': self.images.append(a)
        if tag == 'h1': self.h1 += 1
        if tag == 'section': self.sections.append(a.get('id'))
        if 'data-pagefind-body' in a: self.search_bodies += 1
        if 'search-trigger' in a.get('class', '').split(): self.search_triggers += 1
        if tag == 'section': self.search_sections.append((a.get('id'), a.get('data-pagefind-title')))
        if a.get('aria-current') == 'page': self.current.append(a.get('href'))

paths = [*ROOT.glob('*.html'), *ROOT.glob('assets/images/*-view.html')]
pages = {p.resolve(): Page(p) for p in paths}
groups = json.loads((ROOT/'navigation.json').read_text())
order = list(guide_pages(groups))
guides = [ROOT / n for n, _ in order]
errors, references = [], 0
coverage = json.loads((ROOT/'docs/coverage.json').read_text())['pages']
tasks = {entry['page']: [(t['anchor'], t['title']) for t in entry['tasks']] for entry in coverage}
if set(tasks) != {name for name, _ in order}:
    errors.append('Guide pages in navigation.json and docs/coverage.json differ')
for path, page in pages.items():
    if len(page.ids) != len(set(page.ids)): errors.append(f'Duplicate ID: {path.name}')
    if path in guides:
        source = path.read_text()
        if navigation(path.name, groups) not in source or related(order, guides.index(path)) not in source:
            errors.append(f'Stale navigation: {path.name} (run scripts/update_navigation.py)')
        if page.h1 != 1 or page.current != [path.name]: errors.append(f'Navigation/heading: {path.name}')
        if page.search_bodies != 1 or page.search_triggers != 1 or 'search.js' not in page.refs:
            errors.append(f'Missing search integration: {path.name}')
        if page.search_sections != tasks.get(path.name):
            errors.append(f'Search titles or sections differ from docs/coverage.json: {path.name}')
        for anchor in page.sections:
            if page.refs.count('#'+anchor) < 2: errors.append(f'Section contents: {path.name}#{anchor}')
        for image, anchor in page.enlargements:
            view = pages.get((path.parent / image).resolve())
            if not view or f'../../{path.name}#{anchor}' not in view.refs:
                errors.append(f'Enlargement should return to {path.name}#{anchor}: {image}')
    elif page.search_bodies:
        errors.append(f'Non-guide page included in search: {path.name}')
    if re.search(r'/Users/|\\Users\\|screenshot-placeholder|\bTODO\b|\bTBD\b', path.read_text()):
        errors.append(f'Private path or unfinished content: {path.name}')
    for ref in page.refs:
        u = urlsplit(ref)
        if u.scheme or u.netloc: continue
        target = (path.parent / unquote(u.path)).resolve() if u.path else path
        references += 1
        if not target.is_file(): errors.append(f'Missing file: {path.name}: {ref}')
        elif u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:
            errors.append(f'Missing anchor: {path.name}: {ref}')
        elif u.fragment and target in pages and unquote(u.fragment) in pages[target].moved:
            errors.append(f'Link directly to the moved section: {path.name}: {ref}')
    for img in page.images:
        if 'alt' not in img: errors.append(f'Missing alt: {path.name}')
        src = img.get('src','')
        if src.endswith('.png') and 'assets/images/' in src and path in guides:
            target = path.parent / src
            if target.is_file():
                size = struct.unpack('>II', target.read_bytes()[16:24])
                if (img.get('width'),img.get('height')) != tuple(map(str,size)):
                    errors.append(f'Incorrect image dimensions: {path.name}: {src}')

manifest = json.loads((ROOT/'assets/images/capture-manifest.json').read_text())
if re.search(r'/Users/|\\Users\\', json.dumps(manifest)): errors.append('Private path in manifest')
for relative, expected in manifest['fixture_hashes'].items():
    if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest() != expected:
        errors.append('Stale fixture hash: '+relative)

# Every guide example uses the same MET_Example project.
met = json.loads((ROOT/'scripts/fixtures/met-example.json').read_text())
if manifest.get('met_example') != met:
    errors.append('MET example provenance differs from the capture manifest')
def example_rows(name):
    with (ROOT/'assets/examples'/name).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))

vectors = example_rows('linking-vectors.csv')
catalogue = example_rows('linking-metadata.csv')
points = example_rows('discovery-example.csv')
vector_ids = [r['object_id'] for r in vectors]
if (vector_ids != met['vector_object_ids'] or len(set(vector_ids)) != 4 or
        len(catalogue) != met['catalogue_records'] or len(catalogue) != 5400 or
        [r['object_id'] for r in catalogue] != [r['object_id'] for r in points] or
        not set(vector_ids).issubset(r['object_id'] for r in catalogue)):
    errors.append('MET identifiers differ between the vector excerpt, catalogue and prepared map')
if any(list(row) != ['object_id', *(f'v{i}' for i in range(384))] or
       not all(math.isfinite(float(row[f'v{i}'])) for i in range(384)) for row in vectors):
    errors.append('The MET vector preview requires complete 384-dimensional vectors')
if (sum(r['medium'] == 'Painting' and int(r['year']) >= 1900 for r in catalogue) != 101 or
        sum(r['medium'] == 'Painting' or int(r['year']) >= 1900 for r in catalogue) != 3986 or
        sum(1900 <= int(r['year']) <= 1920 for r in catalogue) != 265):
    errors.append('Unexpected MET filter or Slicer counts')
if (len({r['item_id'] for r in points}) != 5400 or len({r['object_id'] for r in points}) != 5400
        or Counter(r['medium'] for r in points) != met['medium_counts']
        or not all(math.isfinite(float(r[k])) for r in points for k in ('x','y'))):
    errors.append('Expected the complete MET projection and medium counts')
for info in manifest['images']:
    data = (ROOT/'assets/images'/info['file']).read_bytes()
    if hashlib.sha256(data).hexdigest() != info['image_sha256']: errors.append('Stale capture hash: '+info['file'])
    if tuple(info['pixel_size']) != struct.unpack('>II',data[16:24]): errors.append('Capture size: '+info['file'])
    if info['pixel_size'] != [2*n for n in info['logical_size']]: errors.append('Not 2x: '+info['file'])
    if info['file'].startswith('discovery-') or info['file'] == 'snapshots-panel.png':
        checks = info['fixture_sizing']
        expected_points = 5400
        if (info.get('capture_platform') in ('offscreen','minimal') or not checks.get('backend','').startswith('qtquick_native_') or checks.get('uploaded_points') != expected_points or checks.get('completed_frames',0) < 2 or checks.get('colored_framebuffer_pixels',0) < 400):
            errors.append('Incomplete native capture checks: '+info['file'])
        if info['file'] == 'discovery-met.png' and (checks.get('archive_sha256') != '0e3501ff63bd37be09c679e403fb9bd488f005e48a4f8860b2f009c340b350b5' or checks.get('expected_items') != expected_points or not checks.get('archive_entry_hashes')):
            errors.append('Incomplete MET archive provenance')
        if not re.fullmatch('[a-f0-9]{64}', checks.get('native_binary_sha256','')):
            errors.append('Missing native binary hash: '+info['file'])
        if info['file'] == 'discovery-lasso.png' and not checks.get('lasso_frame_changed'):
            errors.append('Unchanged lasso framebuffer')
    w,h = info['logical_size']
    for name,(x,y,rw,rh) in info['targets'].items():
        if x < 0 or y < 0 or x+rw > w or y+rh > h: errors.append('Clipped target: '+name)
for path in ROOT.glob('assets/images/*-annotations.svg'): ET.parse(path)
if errors: raise SystemExit('\n'.join(errors))
print(json.dumps({'guides': len(guides), 'sections': sum(len(pages[p].sections) for p in guides), 'enlargement_pages': len(paths)-len(list(ROOT.glob('*.html'))), 'local_references': references, 'source_captures': len(manifest['images']), 'status':'passed'}))
