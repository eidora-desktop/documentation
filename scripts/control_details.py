"""Focused views of controls. Keep each original PNG intact and reuse it at both sizes."""
from collections import defaultdict
from html import escape
import re

FAVICONS = '\n'.join(
    f'<link rel="icon" type="image/png" sizes="{size}x{size}" href="../brand/favicon-{size}.png">'
    for size in (16, 32)
)

# The crop is (left, top, width, height) in the original logical pixels.
# Outlines always use measured targets. A suffix such as :2l places a step
# number to the left. Alternative choices can share a step number.
DETAILS = {
    'project-name': ('project-menu', None, 'trigger',
                     'Project name menu to the right of the five workspace buttons'),
    'bundle': ('project-menu', (682, 0, 328, 189), 'trigger:1l bundle:2l',
               'MET_Example menu with Export Bundle… highlighted'),
    'methods': ('project-menu', (682, 0, 328, 189), 'trigger:1l methods:2l',
                'MET_Example menu with Methods & Citations… highlighted'),
    'settings': ('eidora-menu', None, 'trigger:1l settings:2l',
                 'EIDORA menu with Settings… highlighted'),
    'diagnostics': ('eidora-menu', None, 'trigger:1l diagnostics:2l',
                    'EIDORA menu with Diagnostics… highlighted'),
    'media-import': ('media-overview', (0, 0, 646, 38), 'button_import_media_file button_import_media_folder',
                     'Import File... and Import Folder... on the Media Sources header'),
    'link-media': ('media-unlinked', None, 'button_link',
                   'Link... on the MET_artworks row with zero linked images'),
    'create-previews': ('media-overview', (0, 0, 646, 139), 'button_create_previews',
                        'Create Previews… on the MET_artworks row with all 5,400 images linked'),
    'preview-card': ('media-overview', (655, 0, 455, 340), 'button_toggle_details button_run_options',
                     'Expanded MET thumbnails card with the disclosure arrow and options menu highlighted'),
    'source-options': ('media-overview', (0, 0, 646, 139), 'source_options',
                       'Media source options button to the right of Create Previews…'),
    'model-browser': ('embeddings-overview', (0, 0, 360, 38), 'button_browse_model_zoo',
                      'Model Zoo... at the right end of the Models header'),
    'run-model': ('embeddings-overview', (0, 0, 360, 137), 'button_run',
                  'Run... beside the installed DINO_ViTS16_IN1k model'),
    'vector-info': ('vector-info', None, 'info_tab',
                    'Info tab on the expanded card showing 5,400 vectors and 384 dimensions'),
    'vector-import': ('embeddings-overview', (369, 0, 731, 122), 'button_import_embeddings',
                      'Import… in the Vector Data header above the first vector card'),
    'vector-export': ('vector-actions', None, 'trigger:1c export:2l',
                      'Vector card options menu with Export Data… highlighted'),
    'reduce': ('vector-actions', None, 'trigger:1c reduce:2l',
               'Vector card options menu with Reduce Dimensions… highlighted'),
    'clusters': ('embeddings-overview', (369, 38, 731, 380), 'clusters_tab:1r button_add_clustering:2l',
                 'Expanded vector card with the Clusters tab above the results and Add New... below'),
    'metadata-import': ('metadata-overview', (0, 0, 651, 94), 'button_import_metadata',
                        'Add Files on the Metadata Table header above Items and the source tab'),
    'link-records': ('metadata-source', None, 'source:1r button_link_tables:2b',
                     'MET_metadata.json selected with Link... enabled beside Add Files'),
    'bulk-edit': ('metadata-record-menu', None, 'set_value assign',
                  'Two selected records and their right-click commands Set Value… and Assign Source…'),
    'source-tab': ('metadata-tab-menu', None, 'trigger rename unlink',
                   'MET_metadata.json tab menu with Rename Table… and Unlink highlighted'),
    'group-tabs': ('metadata-overview', (660, 0, 380, 192), 'group_tabs',
                   'Groups tabs above the expanded projection and its two manual groups'),
    'export-table': ('metadata-tab-menu', None, 'trigger:1r export:2r',
                     'Right-click menu on the source tab with Export Table… highlighted'),
    'projection': ('discovery-overview', (0, 0, 279, 204), 'button_add_new_projection',
                   'The add new button below the Projections list'),
    'selection': ('canvas-tools', (1, 34, 37, 37), 'button_selection_tool',
                  'Item selection button on the canvas toolbar'),
    'lasso': ('canvas-tools', (1, 108, 37, 37), 'button_lasso_tool',
              'Lasso selection button on the canvas toolbar'),
    'fit': ('discovery-overview', (291, 459, 37, 37), 'button_fit_screen',
            'Fit canvas to items button on the canvas toolbar'),
    'find': ('discovery-overview', (291, 496, 37, 37), 'button_find_item',
             'Find item button on the canvas toolbar'),
    'background': ('discovery-overview', (291, 533, 37, 37), 'button_canvas_background',
                   'Canvas background color button on the canvas toolbar'),
    'quick-export': ('discovery-overview', (291, 570, 37, 37), 'button_quick_export',
                     'Quick canvas export button on the canvas toolbar'),
    'layer-settings': ('discovery-overview', (320, 0, 280, 34), 'button_tooltip_settings button_previews_settings',
                       'Arrows immediately to the right of Tooltip and Previews on the Layers bar'),
    'palette': ('discovery-colors', (515, 180, 305, 240), 'button_table_point_colors_palette_picker',
                'Palette picker below the color table for the medium field'),
    'transform': ('discovery-overview', (0, 213, 279, 157), 'button_apply_grid button_apply_overlap',
                  'Play buttons to the left of Snap To Grid and No Overlap in Transform'),
    'neighbors': ('neighbor-search', None, 'button_nearest_neighbors_page:1r button_save_nn_group:2l',
                  'Nearest Neighbors tab with ranked MET artwork matches and Save as Group… at the bottom right'),
    'still-figure': ('new-figure', None, 'new_tab:1r button_create_journal_plot:2t button_create_presentation_plot:2t',
                     'The plus tab and the journal / publication and presentation choices for still figures'),
    'animation': ('new-figure', None, 'new_tab:1r button_create_animation_plot:2t',
                  'The plus tab and the animation choice at the right of create new figure'),
    'presets': ('figures-overview', (280, 54, 511, 300), 'button_plot_settings_0_0',
                'Presets at the upper right of a plot, with All Items as its source snapshot'),
    'figure-tabs': ('figure-settings', (0, 0, 440, 68), 'button_plot_page button_legend_page',
                    'Markers and Legend beside Layout and Text in Figure Settings'),
    'comparison': ('comparison-layout', None, 'columns:1l button_apply_figure_settings:2r',
                   'Figure Settings with two columns under Subplots and apply at the bottom left'),
    'export-figure': ('figure-settings', (0, 436, 440, 34), 'button_export_figure',
                      'Figure Settings footer with apply on the left and export on the right'),
}


def overlay(info, crop, markers):
    left, top, width, height = crop
    w, h = info['logical_size']
    if not (0 <= left < left+width <= w and 0 <= top < top+height <= h):
        raise ValueError(f'Invalid crop for {info["file"]}')
    shapes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">']
    badges = []
    spans = []
    for marker in markers.split():
        key, _, step = marker.partition(':')
        x, y, rw, rh = info['targets'][key]
        x -= left
        y -= top
        if not (0 <= x < x+rw <= width and 0 <= y < y+rh <= height):
            raise ValueError(f'Clipped control in {info["file"]}: {key}')
        spans.append((x, x+rw))
        # A white halo keeps the green border clear over both gray tabs and white menus.
        for color, stroke in (('white', 4), ('#126355', 2)):
            shapes.append(f'<rect x="{x}" y="{y}" width="{rw}" height="{rh}" rx="4" fill="none" stroke="{color}" stroke-width="{stroke}"/>')
        if not step:
            continue
        number, side = step
        cx, cy = {'l': (x-15, y+rh/2), 'r': (x+rw+15, y+rh/2),
                  't': (x+rw/2, y-14), 'b': (x+rw/2, y+rh+14),
                  'c': (x-12, y-7)}[side]
        if not (12 <= cx <= width-12 and 12 <= cy <= height-12):
            raise ValueError(f'Clipped badge in {info["file"]}: {key}')
        spans[-1] = min(x, cx-12), max(x+rw, cx+12)
        badges.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#126355" stroke="white" stroke-width="2"/>'
                      f'<text x="{cx}" y="{cy}" dy=".35em" text-anchor="middle" fill="white" font-family="Arial,sans-serif" font-size="12" font-weight="700">{number}</text>')
    # The full-resolution viewer starts at the marks, even on a narrow screen.
    first = sum(spans[0])
    start = min(a for a, b in spans) * 2
    end = max(b for a, b in spans) * 2
    return '\n'.join(shapes + badges + ['</svg>', '']), (first, start, end)


def generate_details(root, images):
    """Refresh only the marked links, leaving captions and placement in the guide."""
    out = root / 'assets/images'
    uses = defaultdict(list)
    views = {}
    focus = {}
    for name, (base, region, markers, label) in DETAILS.items():
        info = images[base]
        w, h = info['logical_size']
        crop = region or (0, 0, w, h)
        x, y, width, height = crop
        alt = escape(label)
        stem = f'control-{name}'
        svg, focus[name] = overlay(info, crop, markers)
        (out / f'{stem}-annotations.svg').write_text(svg)
        style = f'--w:{width};--h:{height};--x:{x};--y:{y};--source:{w}'
        views[name] = (stem, style, alt, base)

    def layers(name, prefix):
        stem, _, alt, base = views[name]
        pw, ph = images[base]['pixel_size']
        return (f'<img class="control-source" src="{prefix}{base}.png" width="{pw}" height="{ph}" alt="{alt}" loading="lazy">'
                f'<img class="annotations" src="{prefix}{stem}-annotations.svg" alt="" aria-hidden="true" loading="lazy">')

    for path in sorted(root.glob('*.html')):
        content = path.read_text()
        if 'data-control="' not in content:
            continue
        title = re.search(r'<h1>(.*?)</h1>', content)[1]

        def link(match):
            name = match[1]
            stem, style, alt, base = views[name]
            section = content[:match.start()].rsplit('<section id="', 1)[-1]
            anchor = section.split('"', 1)[0]
            uses[name].append((f'{path.name}#{anchor}', title))
            return (f'<a data-control="{name}" class="image-link control-detail" data-pagefind-ignore '
                    f'href="assets/images/{stem}-view.html" style="{style}" aria-label="Enlarge {alt}">'
                    f'{layers(name, "assets/images/")}</a>')

        updated = re.sub(r'<a data-control="([^"]+)"[^>]*>.*?</a>', link, content, flags=re.S)
        if updated != content:
            path.write_text(updated)

    for name, (stem, style, alt, base) in views.items():
        if not uses[name]:
            raise ValueError('No placement for ' + name)
        links = ' | '.join(f'<a href="../../{back}">{title}</a>' for back, title in uses[name])
        first, start, end = focus[name]
        (out / f'{stem}-view.html').write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{alt} | EIDORA</title>
{FAVICONS}
<link rel="stylesheet" href="../../styles.css"><script defer src="control-view.js"></script></head>
<body class="control-view"><nav aria-label="Return to the guide">{links}</nav>
<h1>{alt}</h1><p>Scroll to see the full detail on a small screen. <a href="{base}.png">Open the original image</a>.</p>
<div class="control-scroll" tabindex="0" role="region" aria-label="Enlarged screenshot" data-first="{first}" data-start="{start}" data-end="{end}">
<div class="image-link control-detail" style="{style}">{layers(name, '')}</div></div></body></html>
''')
    print(f'Generated {len(views)} focused views for {sum(map(len, uses.values()))} placements.')
