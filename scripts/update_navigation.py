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


def guide_pages(groups):
    """Read each workspace followed by its optional single level of topics."""
    for group in groups:
        for url, label, *topics in group['pages']:
            yield url, label
            if topics:
                yield from topics[0]


def navigation(current, groups):
    def link(url, label, workspace=None):
        active = ' aria-current="page"' if current == url else ''
        name = f' aria-label="Overview of {html.escape(workspace)}"' if workspace else ''
        return f'<a href="{html.escape(url)}"{name}{active}>{html.escape(label)}</a>'

    parts = ['<details class="docs-menu" open>', '<summary>Contents</summary>',
             '<nav aria-label="Documentation">']
    for group in groups:
        parts.append(f'<p class="nav-caption">{html.escape(group["title"])}</p>')
        for url, label, *topics in group['pages']:
            if not topics:
                parts.append(link(url, label))
                continue
            expanded = ' open' if current == url or any(current == path for path, _ in topics[0]) else ''
            parts.extend([f'<details class="workspace-nav"{expanded}>',
                          f'<summary>{html.escape(label)}</summary>', '<div>'])
            parts.append(link(url, 'Overview', label))
            parts.extend(link(*child) for child in topics[0])
            parts.extend(['</div>', '</details>'])
    parts.extend(['</nav>', '</details>'])
    return '\n'.join(parts)


def related(pages, index):
    parts = ['<nav class="related" aria-label="Guide navigation" data-pagefind-ignore>']
    for offset, rel, direction in [(-1, 'prev', 'Previous'), (1, 'next', 'Next')]:
        if 0 <= index + offset < len(pages):
            url, label = pages[index + offset]
            parts.append(f'<a href="{html.escape(url)}" rel="{rel}"><span>{direction}</span>{html.escape(label)}</a>')
    return '\n'.join([*parts, '</nav>'])


def main():
    groups = json.loads((ROOT / 'navigation.json').read_text())
    pages = list(guide_pages(groups))
    for index, (url, _) in enumerate(pages):
        page = ROOT / url
        if not page.is_file():
            raise ValueError(f'Missing navigation page: {page.name}')
        updated, count = re.subn(
            r'<aside class="sidebar">.*?</aside>',
            lambda _: '<aside class="sidebar">\n' + navigation(page.name, groups) + '\n</aside>',
            page.read_text(), flags=re.S,
        )
        if count != 1:
            raise ValueError(f'Expected one sidebar in {page.name}')
        updated, count = re.subn(r'<nav class="related"[^>]*>.*?</nav>',
                                 lambda _: related(pages, index), updated, flags=re.S)
        if count != 1:
            raise ValueError(f'Expected one guide navigation in {page.name}')
        updated = search_hooks(updated)
        page.write_text('\n'.join(line.rstrip() for line in updated.splitlines()) + '\n')
    print(f'Updated navigation in {len(pages)} pages.')


if __name__ == '__main__':
    main()
