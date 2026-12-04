"""Update shared navigation and search hooks in the canonical guide pages."""
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def search_hooks(source):
    script = '<script src="search.js" defer></script>'
    if script not in source:
        source = source.replace('<script src="navigation.js" defer></script>',
                                '<script src="navigation.js" defer></script>\n' + script)
    button = '<button class="search-trigger" type="button" aria-haspopup="dialog" hidden>Search docs</button>'
    if button not in source:
        source = source.replace('<a class="website-link"', button + '\n<a class="website-link"')
    source = source.replace('<main class="article" id="content" tabindex="-1">',
                            '<main class="article" id="content" tabindex="-1" data-pagefind-body>')
    for tag, classname in [('p', 'breadcrumb'), ('p', 'page-meta'), ('details', 'page-contents')]:
        source = source.replace(f'<{tag} class="{classname}">',
                                f'<{tag} class="{classname}" data-pagefind-ignore>')
    # Keep existing section URLs. Pagefind can use a titled container as an anchor.
    def section_title(match):
        title = html.unescape(re.sub(r'<[^>]+>', '', match['title']))
        return (f'<section id="{match["id"]}" data-pagefind-title="{html.escape(title, quote=True)}">'
                f'{match["space"]}<h2>{match["title"]}</h2>')
    return re.sub(r'<section id="(?P<id>[^"]+)"(?: data-pagefind-title="[^"]*")?>'
                  r'(?P<space>\s*)<h2>(?P<title>.*?)</h2>', section_title, source, flags=re.S)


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
        updated = search_hooks(updated)
        page.write_text('\n'.join(line.rstrip() for line in updated.splitlines()) + '\n')
    print(f'Updated navigation in {len(pages)} pages.')


if __name__ == '__main__':
    main()
