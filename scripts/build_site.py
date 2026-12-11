"""Stage only public files for Pages and local search previews."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '_site'

if DEST.exists():
    shutil.rmtree(DEST)
DEST.mkdir()
for source in [*ROOT.glob('*.html'), *[ROOT / name for name in
               ('styles.css', 'navigation.js', 'search.js', 'favicon.ico', 'CNAME')]]:
    if source.suffix == '.html':
        # Compact table/definition markup must not join adjacent words in search.
        content = re.sub(r'(</(?:td|th|dt|dd)>)(?=<)', r'\1\n', source.read_text())
        (DEST / source.name).write_text(content)
    else:
        shutil.copy2(source, DEST / source.name)
shutil.copytree(ROOT / 'assets', DEST / 'assets')
(DEST / '.nojekyll').touch()
print('Staged public HTML, styles, scripts and assets in _site/')
