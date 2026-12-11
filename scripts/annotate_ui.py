"""Build geometry-based overlays and enlargement pages without changing UI pixels."""
from pathlib import Path
import html
import json
from control_details import FAVICONS, generate_details

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/images'
manifest = json.loads((OUT / 'capture-manifest.json').read_text())
images = {i['file'].removesuffix('.png'): i for i in manifest['images']}
SPECS = {
    'discovery-layers': ('discovery-met', 'Find the Layers bar above the Discovery canvas', 'layers-and-framing.html#layers', [
        ('checkbox_show_thumbnails', 'Check Previews to show thumbnails on the map.'),
        ('button_previews_settings', 'Use the arrow beside Previews to choose an image set, size and density.')]),
    'canvas-previews': ('canvas-previews', 'Choose thumbnails for the Discovery canvas', 'tooltips-and-previews.html#density', [
        ('combo_render_options', 'Select an image set under Preview Assets.'),
        ('slider_preview_thumbnail_size', 'Use the upper slider to change thumbnail size.'),
        ('slider_preview_thumbnail_density', 'Use the lower slider to set the maximum number of visible images.'),
        ('button_auto_density', 'Use the chain button to let image size control density automatically.')]),
    'storage-settings': ('storage-settings', 'Check what each storage action removes', 'project-settings.html#free-space', [('button_remove_projects', 'Delete all projects… applies to the projects in the displayed folder'), ('button_remove_models', 'Remove downloads… keeps manually installed models and projects'), ('button_clear_cache', 'Clear cache removes rebuildable files')]),
    'vector-export': ('vector-export', 'Export vectors with their identifiers', 'exporting-vectors.html#export', [('combo_export_format', 'NumPy archive stores the matrix and identifiers together'), ('combo_metadata', 'Source identifier uses the image filenames in MET_Example'), ('spin_export_shard_size', 'Single file keeps the vector set together'), ('label_export_output_plan', 'Check the number of files and raw data size before exporting')]),
    'filter-simple': ('filter-simple', 'Build Simple filters', 'filtering.html#filters', [('button_add_filter_rule', 'Use add filter to choose a rule type, then set its field and condition'), ('rule_apply_button', 'Click a rule’s play button to enable it; pause suspends that rule without deleting it'), ('combo_matching', 'Choose match all for every active condition, or match any for at least one')]),
    'new-projection': ('new-projection', 'Create a projection', 'projections.html#projections', [('projection_inputs', 'Vector data and optional Filter: choose the input Items'), ('combo_discovery_method', 'Method: choose how to arrange the vectors'), ('edit_run_name', 'Output name: name the projection'), ('tree_parameters', 'Parameters and readiness check: review settings, estimated memory and readiness'), ('button_run', 'Create Projection: start the calculation')]),
    'model-execution': ('model-execution', 'Review an image embedding run', 'running-models.html#run', [('combo_input_image', 'Media Source: choose the registered images to process'), ('edit_output_name', 'Output name: name the resulting vector set'), ('execution_device', 'Execution device: Auto is selected; choices depend on the model and computer'), ('tree_parameters', 'Preparation settings: review resizing, interpolation and cropping'), ('button_run', 'Run Model: start after reviewing the inputs and settings')]),
    'discovery-met': ('discovery-met', 'Explore the MET collection', 'quick-start.html#explore', [('list_projections', 'Projections: switch between prepared calculated projections'), ('button_pan_tool', 'Pan mode: drag the map and scroll to zoom'), ('button_selection_tool', 'Item selection: click an Item to open its details')]),
    'model-zoo': ('model-zoo', 'Choose a model for your collection', 'model-zoo.html#models', [('tree_model_zoo', 'Model list: select a model that supports your media type'), ('browser_model_card', 'Model information: review the selected model card and download size below it'), ('button_install_model', 'Install model: start installing the selected model')]),
    'media-overview': ('media-overview', 'Find the Media panels', 'assets.html#panels', [('panel_media_sources_host', 'Media Sources: register and link originals'), ('panel_thumbnails_host', 'Preview Assets: inspect generated sets and jobs')]),
    'embeddings-overview': ('embeddings-overview', 'Find the Embeddings panels', 'embeddings.html#panels', [('panel_local_models', 'Models: install, inspect and run models'), ('tabs_run_details', 'Vector Data: expand Progress, Info and Clusters'), ('button_add_clustering', 'Add a clustering calculation to this vector set')]),
    'metadata-overview': ('metadata-overview', 'Find the Metadata panels', 'metadata.html#panels', [('tabs_metadata', 'Switch between Items and imported source tables'), ('table_metadata', 'Inspect the selected table'), ('tabs_metadata_groups', 'Browse Clusters, Manual and Nearest Neighbors groups')]),
    'discovery-overview': ('discovery-overview', 'Find the Discovery panels', 'discovery.html#panels', [('splitter_discovery_left', 'Left: Projections, Transform and Filters'), ('panel_canvas_center', 'Center: canvas tools, layers, camera and crop'), ('panel_slicer_host', 'Below the canvas: Slicer'), ('splitter_discovery_sidebar', 'Right: Snapshots and Appearance')]),
    'pins-settings': ('pins-settings', 'Configure pin contents and styling', 'item-details.html#pin-settings', [('list_pin_selected_metadata_fields', 'Choose and order Info Fields'), ('panel_pin_box_controls', 'Style the pin box'), ('panel_pin_connector_controls', 'Choose the connector anchor, width and color')]),
    'figures-overview': ('figures-overview', 'Find the Figures controls', 'figures.html#panels', [('panel_snapshots_host', 'Drag a source snapshot into a plot'), ('button_plot_settings_0_0', 'Open Presets for this plot'), ('panel_plot_presets', 'Override one plot component at a time'), ('panel_figure_settings_host', 'Set page-wide Layout, Text, Markers and Legend options')]),
    'animation-timeline': ('animation-timeline', 'Arrange and time animation frames', 'animations.html#animation', [('list_animation_sequence', 'Drag frames to change their order; select a frame to inspect it'), ('spin_speed_ms', 'Set the time between frames'), ('combo_repeat_style', 'Choose looping, ping pong or a single pass')]),
    'project-chooser': ('project-chooser', 'Choose a project', 'opening-projects.html#create', [('button_new_project', 'Start a new project'), ('list_projects', 'Select a listed project'), ('button_open_project', 'Open the selection')]),
    'project-chooser-empty': ('project-chooser-empty', 'Open the example collection', 'quick-start.html#example', [('button_download_example', 'Download MET Example prepares the example collection for this walkthrough'), ('button_new_project', 'New Project starts an empty collection for your own material')]),
    'snapshots-panel': ('snapshots-panel', 'Save and restore your view', 'quick-start.html#save', [('button_add_snapshot', 'add new: name and save the current view'), ('saved_snapshot', 'Saved snapshot: select the entry to restore its view and settings'), ('button_update_snapshot_0', 'update: save changes to the selected snapshot, replacing its earlier view and settings. Changes are not saved automatically.')]),
    'metadata-link': ('metadata-link', 'Link metadata to existing Items', 'linking-records.html#link', [('combo_source_column', 'Source identifier'), ('combo_target_column', 'Items identifier'), ('label_match_coverage', 'Review matched and unmatched records'), ('button_link', 'Already linked confirms the existing relationship')]),
    'preview-settings': ('preview-settings', 'Create image previews', 'preview-assets.html#thumbnails', [('combo_preview_kind', 'Preview type'), ('edit_thumbnail_variant_name', 'Output name'), ('tree_parameters', 'Image sizing and image quality')]),
    'discovery-colors': ('discovery-colors', 'Map metadata to point colors', 'colors-and-sizes.html#appearance', [('documentation_native_canvas', 'Canvas: inspect the colored Items'), ('combo_point_color_column', 'Appearance: choose the field and adjust its colors')]),
    'discovery-lasso': ('discovery-lasso', 'Refine a saved lasso area', 'lasso-selection.html#refine', [('button_lasso_tool', 'Use Lasso mode to show saved areas'), ('lasso_corner_handle', 'Drag a corner to refine the outline')]),
    'figure-settings': ('figure-settings', 'Set the figure layout', 'figure-layout.html#layout', [('panel_page_buttons', 'Settings pages'), ('tree_figure_parameters', 'Figure and subplot dimensions')]),
    'vector-reduction': ('vector-reduction', 'Reduce vector dimensions', 'dimensionality-reduction.html#reduce', [('combo_reduction_method', 'Choose the reduction method'), ('spin_reduction_dimensions', 'Set the output dimensions'), ('label_reduction_storage', 'Compare vector-size estimates')]),
    'group-export': ('group-export', 'Export overlapping groups', 'exporting-metadata.html#preview', [('tabs_export_groups', 'Select groups to include'), ('combo_export_memberships', 'Choose the membership representation'), ('table_export_group_preview', 'Check identifiers and overlapping memberships')]),
    'filter-query': ('filter-query', 'Build an Advanced filter', 'filtering.html#advanced-query', [('combo_query_field', 'Choose a field, value or operator, then use insert field, insert value or insert operator'), ('edit_advanced_query', 'Type or edit the query directly in this box; you can also use the insert buttons'), ('button_apply_advanced_query', 'Click apply to activate filtering and check the matching count; click pause to suspend it. Apply/pause is new in EIDORA 0.3.2.'), ('spin_filtered_point_opacity_2', 'Keep excluded points faintly visible, or hide them at zero')]),
    'slicer-controls': ('slicer-controls', 'Set the Slicer range and step', 'slicer.html#slicer', [('panel_slicer_start', 'Starting value: 1900'), ('panel_slicer_spread', 'Interval width: 20, including both endpoints'), ('panel_slicer_steps', 'Advance per step: 10')]),
    'vector-import': ('vector-import', 'Check vector identities before importing', 'importing-vectors.html#met-preview', [('combo_vector_source', 'Select the 384 numeric vector columns'), ('combo_identifier_source', 'Choose object_id as the identifier'), ('table_import_embedding_preview', 'Review the proposed Items')]),
    'item-details': ('item-details', 'Inspect an Item and keep a pin', 'item-details.html#inspect', [('label_metadata_thumbnail', 'Inspect the linked example media'), ('tree_metadata_excerpt', 'Check the Item identity and metadata'), ('button_pin_menu', 'Keep an annotation using the pin control')]),
}
for n, mode in enumerate(('pan', 'selection', 'zoom', 'lasso'), 1):
    SPECS['canvas-' + mode] = ('canvas-tools', ('Pan', 'Item selection', 'Zoom', 'Lasso selection')[n-1], 'canvas-tools.html#navigate', [('button_' + mode + '_tool', str(n))])

for name, (base, title, back, targets) in SPECS.items():
    info = images[base]
    w, h = info['logical_size']
    toolbar = base == 'canvas-tools'
    canvas_w = w + 26 if toolbar else w
    top_pad = 28 if base in {'slicer-controls', 'animation-timeline'} else 0
    bottom_pad = 28 if base == 'animation-timeline' else 0
    canvas_h = h + top_pad + bottom_pad
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_w} {canvas_h}" width="{canvas_w}" height="{canvas_h}">']
    badges = []
    for number, (target, label) in enumerate(targets, 1):
        x,y,rw,rh = info['targets'][target]
        y += top_pad
        if not name.endswith('-overview') and name not in {'discovery-colors', 'group-export', 'item-details', 'pins-settings', 'animation-timeline', 'model-zoo', 'new-projection', 'storage-settings', 'vector-export', 'canvas-previews', 'discovery-layers'} and target not in {'label_reduction_storage', 'list_projections','label_match_coverage'}:
            svg.append(f'<rect x="{x+1}" y="{y+1}" width="{rw-2}" height="{rh-2}" rx="3" fill="none" stroke="#28605a" stroke-width="2"/>')
        if toolbar:
            cx,cy,r,num = w+14,y+rh/2,10,label
            svg.append(f'<path d="M {x+rw} {cy} H {cx-10}" stroke="#28605a" stroke-width="2"/>')
        else:
            cx,cy,r,num = max(11,x-3),max(11,y-6),11,str(number)
            if name == 'discovery-layers':
                # Point to the square indicator at the start of the checkbox or the adjacent arrow.
                cx = x + (rh if target == 'checkbox_show_thumbnails' else rw) / 2
                bar = info['targets']['panel_canvas_layers_host']
                cy = bar[1] + bar[3] + 16
                svg.append(f'<path d="M {cx} {y+rh+1} V {cy-10}" stroke="#28605a" stroke-width="2"/>')
            if name == 'canvas-previews':
                cx, cy, r = 11, y + rh / 2, 9
                if target == 'button_auto_density':
                    cx, cy = x + rw / 2, y + rh + 14
            if name == 'storage-settings':
                cx,cy = x-18,y+rh/2
            if name == 'figure-settings':
                cx,cy = (x+rw+15,y+rh/2) if number == 1 else (x+rw-16,y-12)
            if name == 'vector-export':
                cx,cy = x+rw-12,y-15
                if target == 'label_export_output_plan': cx,cy = x+rw-12,y+rh/2
            if target == 'label_match_coverage': cx,cy=x+220,y+rh/2
            if target == "documentation_native_canvas": cx,cy = x+16,y+16
            if name == 'new-projection':
                cx,cy = x+rw-12,y-11
                if target == 'projection_inputs':
                    svg.append(f'<rect x="{x-2}" y="{y-2}" width="{rw+4}" height="{rh+4}" rx="3" fill="none" stroke="#28605a" stroke-width="1.5"/>')
                if target == 'tree_parameters':
                    ax,ay,aw,ah = info['targets']['panel_projection_assessment']
                    edge = max(x+rw,ax+aw)+7
                    cy = (y+rh+ay)/2
                    cx = edge-10
                    svg.append(f'<path d="M {edge-5} {y} H {edge} V {ay+ah} H {edge-5}" fill="none" stroke="#28605a" stroke-width="1.5"/>')
            if name == 'preview-settings':
                cx,cy = x+rw-12,y-9
                if target == 'tree_parameters': cx = x+rw-32
            if name == 'model-execution':
                cx,cy = x+rw-12,y-8
                if target == 'tree_parameters': cx = x+rw-28
            if name == 'discovery-met':
                if target == 'list_projections':
                    cx,cy = x+rw-42,y-21
                else:
                    cx,cy = x+rw+16,y+rh/2
                    svg.append(f'<path d="M {x+rw} {cy} H {cx-11}" stroke="#28605a" stroke-width="2"/>')
            if name == 'model-zoo':
                cx,cy = (x-16,y+rh/2) if target == 'button_install_model' else (x+rw-14,y+14)
                if target == 'browser_model_card': cx = x+rw-38
            if name == 'project-chooser-empty' and target == 'button_download_example':
                cx,cy = x-16,y+rh/2
            if name == 'snapshots-panel':
                if target == 'button_add_snapshot':
                    cx,cy = x+rw+15,y+rh/2
                elif target == 'button_update_snapshot_0':
                    cx,cy = x-14,y+rh/2
                else:
                    cx,cy = x+rw/2,y+rh+13
                    svg.append(f'<path d="M {cx} {y+rh} V {cy-11}" stroke="#28605a" stroke-width="2"/>')
            # Above these controls, labels occupy the left edge. Anchor badges
            # over the clear right edge so they never cover the label text.
            if target in {'combo_reduction_method', 'label_reduction_storage',
                          'combo_export_memberships', 'table_export_group_preview',
                          'combo_query_field', 'edit_advanced_query', 'spin_filtered_point_opacity_2'}:
                cx = x+rw-12
            if target == 'spin_filtered_point_opacity_2':
                cx,cy = x-40,y+rh/2
            if target == 'button_apply_advanced_query':
                # Leave the adjacent excluded-item tooltip button unobscured.
                cx,cy = x+rw+50,y+rh/2
                svg.append(f'<path d="M {x+rw} {y+rh-2} H {cx} V {cy+11}" fill="none" stroke="#28605a" stroke-width="2"/>')
            if name == 'filter-simple':
                if target == 'button_add_filter_rule': cx,cy = x+rw+15,y+rh/2
                elif target == 'rule_apply_button': cx,cy = x+rw/2,y+rh+6
                else: cx,cy = x+rw-12,y-12
            if name == 'vector-import':
                cx,cy = (x+rw+14,y+rh/2) if target.startswith('combo_') else (x+rw-12,y-6)
            if name == 'item-details':
                if target == 'label_metadata_thumbnail': cx,cy = x+14,y+14
                elif target == 'tree_metadata_excerpt': cx,cy = x+rw-12,y-6
                else: cx,cy = x-14,y+rh/2
            if name.endswith('-overview'):
                cx,cy = x+rw-15,y+rh-15
                if target == 'panel_slicer_host': cx,cy=x+10,y-2
                if target == 'tabs_metadata': cx,cy=x+rw-15,y+16
                if target == 'table_metadata': cx,cy=x+rw-64,y+11
                if target == 'button_add_clustering': cx,cy=x-15,y+rh/2
                if target == 'button_plot_settings_0_0': cx,cy=x-15,y+rh/2
                if target == 'panel_plot_presets': cx,cy=x+rw-14,y+14
                if target in {'panel_snapshots_host', 'panel_figure_settings_host', 'splitter_discovery_left', 'splitter_discovery_sidebar'}:
                    cx,cy=x+rw-70,y+20
            if name == 'pins-settings': cx,cy=x+rw-10,y-10
            if target == 'panel_pin_connector_controls': cx,cy=x-10,y+rh/2
            if top_pad:
                cx,cy = x+rw/2,13
                if bottom_pad and target != 'list_animation_sequence':
                    cy = h+top_pad+15
                    svg.append(f'<path d="M {cx} {y+rh} V {cy-11}" stroke="#28605a" stroke-width="2"/>')
                else:
                    svg.append(f'<path d="M {cx} {cy+11} V {y}" stroke="#28605a" stroke-width="2"/>')
        badges.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#28605a" stroke="white" stroke-width="2"/><text x="{cx}" y="{cy}" dy=".35em" text-anchor="middle" fill="white" font-family="Arial,sans-serif" font-size="12" font-weight="700">{num}</text>')
    # Adjacent controls can share an edge. Keep outlines behind every number.
    svg.extend(badges)
    svg.append('</svg>')
    (OUT / f'{name}-annotations.svg').write_text('\n'.join(svg)+'\n')
    # The raw PNG and annotation SVG remain separate and share a coordinate system.
    notes = f'<p>The outline identifies {html.escape(title)}. Pan remains selected in this shared toolbar image.</p>' if toolbar else '<ol>' + ''.join('<li>'+html.escape(t[1])+'</li>' for t in targets) + '</ol>'
    width = canvas_w * 2
    base_offset = f';position:absolute;top:{top_pad*2}px' if top_pad else ''
    image_alt = 'Model Zoo with ResNet50_IN1k selected and its published model card' if name == 'model-zoo' else title + ' using example data'
    back_links = f'<a href="../../{back}">← Back to the guide</a>'
    if name == 'snapshots-panel':
        back_links = (f'<a href="../../{back}">← Quickstart</a> | '
                      '<a href="../../snapshots.html#snapshots">Snapshots and presets</a>')
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} | EIDORA</title>
{FAVICONS}
<style>body{{margin:24px;font:16px/1.6 system-ui,sans-serif;color:#293d36;background:#fff}}a{{color:#28605a}}h1{{font-size:24px}}.scroll{{max-width:100%;overflow:auto}}.image{{position:relative;width:{width}px;height:{canvas_h*2}px}}img{{display:block}}.base{{width:{w*2}px;height:{h*2}px{base_offset}}}.overlay{{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}}</style></head>
<body>{back_links}<h1>{title}</h1>{notes}<p>Full-resolution view. Scroll horizontally on small screens. You can also zoom in with your browser. <a href="{base}.png">Open the original image</a>.</p><div class="scroll"><div class="image"><img class="base" src="{base}.png" alt="{html.escape(image_alt)}"><img class="overlay" src="{name}-annotations.svg" alt="" aria-hidden="true"></div></div></body></html>'''
    (OUT / f'{name}-view.html').write_text(page+'\n')
print(f'Generated {len(SPECS)} overlays and annotated enlargement pages.')
generate_details(ROOT, images)
