"""Build geometry-based overlays and enlargement pages without changing UI pixels."""
from pathlib import Path
import html
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/images'
manifest = json.loads((OUT / 'capture-manifest.json').read_text())
images = {i['file'].removesuffix('.png'): i for i in manifest['images']}
SPECS = {
    'project-chooser': ('project-chooser', 'Choose a project', 'projects.html#open', [('button_new_project', 'Start a new project'), ('list_projects', 'Select a listed project'), ('button_open_project', 'Open the selection')]),
    'metadata-link': ('metadata-link', 'Link metadata to existing Items', 'metadata.html#link', [('combo_source_column', 'Source identifier'), ('combo_target_column', 'Items identifier'), ('label_match_coverage', 'Review matched and unmatched records'), ('button_link', 'Create the link')]),
    'preview-settings': ('preview-settings', 'Create video previews', 'assets.html#previews', [('combo_preview_kind', 'Preview type'), ('edit_thumbnail_variant_name', 'Output name'), ('tree_parameters', 'Duration and position')]),
    'discovery-colors': ('discovery-colors', 'Map metadata to point colors', 'discovery.html#appearance', [('documentation_native_canvas', 'Canvas: inspect the colored Items'), ('combo_point_color_column', 'Appearance: choose the field and adjust its colors')]),
    'discovery-lasso': ('discovery-lasso', 'Refine a saved lasso area', 'discovery.html#groups', [('button_lasso_tool', 'Use Lasso mode to show saved areas'), ('lasso_corner_handle', 'Drag a corner to refine the outline')]),
    'figure-settings': ('figure-settings', 'Set the figure layout', 'figures.html#layout', [('panel_page_buttons', 'Settings pages'), ('tree_figure_parameters', 'Figure and subplot dimensions')]),
    'vector-reduction': ('vector-reduction', 'Reduce vector dimensions', 'embeddings.html#reduce', [('combo_reduction_method', 'Choose the reduction method'), ('spin_reduction_dimensions', 'Set the output dimensions'), ('label_reduction_storage', 'Compare vector-size estimates')]),
    'group-export': ('group-export', 'Export overlapping groups', 'metadata.html#export', [('tabs_export_groups', 'Select groups to include'), ('combo_export_memberships', 'Choose the membership representation'), ('table_export_group_preview', 'Check identifiers and overlapping memberships')]),
}
for n, mode in enumerate(('pan', 'selection', 'zoom', 'lasso'), 1):
    SPECS['canvas-' + mode] = ('canvas-tools', ('Pan', 'Item selection', 'Zoom', 'Lasso selection')[n-1], 'discovery.html#navigate', [('button_' + mode + '_tool', str(n))])

for name, (base, title, back, targets) in SPECS.items():
    info = images[base]
    w, h = info['logical_size']
    toolbar = base == 'canvas-tools'
    canvas_w = w + 26 if toolbar else w
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_w} {h}" width="{canvas_w}" height="{h}">']
    for number, (target, label) in enumerate(targets, 1):
        x,y,rw,rh = info['targets'][target]
        if name not in {'discovery-colors', 'group-export'} and target != 'label_reduction_storage':
            svg.append(f'<rect x="{x+1}" y="{y+1}" width="{rw-2}" height="{rh-2}" rx="3" fill="none" stroke="#28605a" stroke-width="2"/>')
        if toolbar:
            cx,cy,r,num = w+14,y+rh/2,10,label
            svg.append(f'<path d="M {x+rw} {cy} H {cx-10}" stroke="#28605a" stroke-width="2"/>')
        else:
            cx,cy,r,num = max(11,x-3),max(11,y-6),11,str(number)
            if target == "documentation_native_canvas": cx,cy = x+16,y+16
            # Above these controls, labels occupy the left edge. Anchor badges
            # over the clear right edge so they never cover the label text.
            if target in {'combo_reduction_method', 'label_reduction_storage',
                          'combo_export_memberships', 'table_export_group_preview'}:
                cx = x+rw-12
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#28605a" stroke="white" stroke-width="2"/><text x="{cx}" y="{cy}" dy=".35em" text-anchor="middle" fill="white" font-family="Arial,sans-serif" font-size="12" font-weight="700">{num}</text>')
    svg.append('</svg>')
    (OUT / f'{name}-annotations.svg').write_text('\n'.join(svg)+'\n')
    # The raw PNG and annotation SVG remain separate and share a coordinate system.
    notes = f'<p>The outline identifies {html.escape(title)}. Pan remains selected in this shared toolbar image.</p>' if toolbar else '<ol>' + ''.join('<li>'+html.escape(t[1])+'</li>' for t in targets) + '</ol>'
    width = canvas_w * 2
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} — EIDORA</title>
<style>body{{margin:24px;font:16px/1.6 system-ui,sans-serif;color:#293d36;background:#fff}}a{{color:#28605a}}h1{{font-size:24px}}.scroll{{max-width:100%;overflow:auto}}.image{{position:relative;width:{width}px;height:{h*2}px}}img{{display:block}}.base{{width:{w*2}px;height:{h*2}px}}.overlay{{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}}</style></head>
<body><a href="../../{back}">← Back to the guide</a><h1>{title}</h1>{notes}<p>Full-resolution view. Scroll horizontally on small screens; browser zoom is available. <a href="{base}.png">Open the original image</a>.</p><div class="scroll"><div class="image"><img class="base" src="{base}.png" alt="{html.escape(title)} using example data"><img class="overlay" src="{name}-annotations.svg" alt="" aria-hidden="true"></div></div></body></html>'''
    (OUT / f'{name}-view.html').write_text(page+'\n')
print(f'Generated {len(SPECS)} overlays and annotated enlargement pages.')
