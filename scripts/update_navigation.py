"""Update navigation in the canonical, buildless documentation pages."""
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def navigation(current, groups):
    parts = ['<details class="docs-menu" open>', '<summary>Contents</summary>',
             '<nav aria-label="Documentation">']
    for group in groups:
        parts.append(f'<p class="nav-caption">{html.escape(group["title"])}</p>')
        for url, label in group['pages']:
            active = ' aria-current="page"' if current == url else ''
            parts.append(f'<a href="{html.escape(url)}"{active}>{html.escape(label)}</a>')
    parts.extend(['</nav>', '</details>'])
    return '\n'.join(parts)


def main():
    groups = json.loads((ROOT / 'navigation.json').read_text())
    pages = [ROOT / url for group in groups for url, _ in group['pages']]
    for page in pages:
        if not page.is_file():
            raise ValueError(f'Missing navigation page: {page.name}')
        updated, count = re.subn(
            r'<aside class="sidebar">.*?</aside>',
            lambda _: '<aside class="sidebar">\n' + navigation(page.name, groups) + '\n</aside>',
            page.read_text(), flags=re.S,
        )
        if count != 1:
            raise ValueError(f'Expected one sidebar in {page.name}')
        page.write_text('\n'.join(line.rstrip() for line in updated.splitlines()) + '\n')
    print(f'Updated navigation in {len(pages)} pages.')


if __name__ == '__main__':
    main()
