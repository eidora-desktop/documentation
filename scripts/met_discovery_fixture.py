"""Render the pinned public MET data in an isolated, real Discovery view."""
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from unittest.mock import patch
import zipfile


def capture_met_discovery(archive_path, source, scratch, app, settle, save):
    import numpy as np
    from PySide6 import QtCore, QtGui, QtWidgets
    from shared.qt.ui_loader import load_ui
    from shared.qt.widgets import add_widget_to_container
    from DiscoveryArea.canvas.widget import DiscoveryCanvasWidget
    from DiscoveryArea.canvas.style_preparation import CanvasStyleRequest, build_canvas_style
    from DiscoveryArea.canvas.native.runtime import detect_native_renderer_runtime
    from DiscoveryArea.controllers.canvas_tools_panel_controller import CanvasToolsPanelController
    from DiscoveryArea.controllers.canvas_layers_panel_controller import CanvasLayersPanelController
    from DiscoveryArea.controllers.discovery_panel_controller import DiscoveryPanelController
    from DiscoveryArea.controllers.transform_panel_controller import TransformPanelController
    from DiscoveryArea.controllers.filters_panel_controller import FiltersPanelController
    from DiscoveryArea.controllers.main_controller import _CanvasTooltipPopup
    from DiscoveryArea.domain import DiscoveryOption

    if app.platformName() in ('offscreen', 'minimal'):
        raise RuntimeError('MET Discovery requires the native renderer; no fallback is permitted.')
    manifest_path = 'src/project/resources/starter-collection.json'
    manifest = json.loads((source / manifest_path).read_text())
    archive_path = Path(archive_path)
    with archive_path.open('rb') as stream:
        archive_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    if archive_hash != manifest['sha256'] or archive_path.stat().st_size != manifest['archive_bytes']:
        raise RuntimeError('MET ZIP differs from the selected application revision’s pinned archive')
    used_entries = {}
    with zipfile.ZipFile(archive_path) as archive:
        def read(relative):
            if Path(relative).is_absolute() or '..' in Path(relative).parts or '\\' in relative:
                raise RuntimeError('Unsafe archive reference')
            raw = archive.read('MET_Example/' + relative)
            used_entries[relative] = hashlib.sha256(raw).hexdigest()
            return raw

        def database(relative):
            # Extract only named public database inputs. Always query read-only;
            # never invoke project opening, schema migration or registration.
            target = scratch / 'met-inputs' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(read(relative))
            return closing(sqlite3.connect(target.as_uri() + '?mode=ro&immutable=1', uri=True))

        snapshot = json.loads(read('presets/snapshots/overview.json'))
        projection_paths = sorted(n.removeprefix('MET_Example/') for n in archive.namelist()
                                  if n.startswith('MET_Example/presets/discovery/') and n.endswith('.json'))
        projection_data = {p: json.loads(read(p)) for p in projection_paths}
        selected = projection_data[snapshot['discovery_key']]
        if selected['method_id'] != 'tsne' or selected['discovery_file'] != snapshot['discovery_ref']:
            raise RuntimeError('Expected the prepared Overview t-SNE projection')
        with database(selected['discovery_file']) as db:
            coordinates = db.execute('SELECT metadata_id,x,y FROM coordinates ORDER BY metadata_id').fetchall()
        ids = np.asarray([r[0] for r in coordinates], dtype=np.int64)
        points = np.asarray([r[1:] for r in coordinates], dtype=np.float32)
        with database('metadata/metadata.db') as db:
            item_ids = {r[0] for r in db.execute('SELECT id FROM metadata')}
            # Follow the real source-record link; source IDs and Item IDs differ.
            item = db.execute('''SELECT l.target_id,t.object_id,t.title,t.artist,t.date,t.medium,t.source_url
                FROM table_29e67080cca147159ba5a6d66316ce55 t
                JOIN metadata_record_links l ON l.source_id=t.id
                WHERE t.object_id='39799' ''').fetchone()
        expected = manifest['counts']['items']
        if len(ids) != expected or len(set(ids)) != expected or set(ids) != item_ids or not np.isfinite(points).all():
            raise RuntimeError('Prepared projection does not represent every MET Item exactly once')
        appearance = snapshot['states']['appearance']
        field = appearance['point_colors']['column']
        with database('metadata/groups.db') as db:
            memberships = db.execute('''SELECT m.metadata_id,g.name FROM group_memberships m
                JOIN groups g ON g.group_id=m.group_id WHERE g.group_set_id=?''', (field.split(':', 1)[1],)).fetchall()
        groups = dict(memberships)
        if len(groups) != expected or len(memberships) != expected or set(groups) != item_ids:
            raise RuntimeError('Expected one prepared k-means group per MET Item')
        rows = {int(i): {field: groups[int(i)]} for i in ids}
        with database('thumbnails/variants.db') as db:
            thumbnail_ref = db.execute('SELECT relative_path FROM thumbnail_variant_items WHERE metadata_id=? AND size_px=256', (item[0],)).fetchone()[0]
        thumbnail_bytes = read('thumbnails/' + thumbnail_ref)
    media = QtGui.QImage.fromData(thumbnail_bytes)
    if media.isNull():
        raise RuntimeError('The selected MET artwork preview did not decode')

    class FixtureMetadata:
        def columns(self): return []
        def distinct_values(self, _): return []
        def is_group_field(self, _): return False
        def canonical_field_payload(self, payload): return payload

    with patch('shared.paths.application_data_root', return_value=scratch / 'application-data'):
        host = load_ui('DiscoveryArea', 'ui/discovery_area.ui')
        tools, layers = CanvasToolsPanelController(), CanvasLayersPanelController()
        projections, transform, filters = DiscoveryPanelController(), TransformPanelController(), FiltersPanelController()
        controllers = [tools, layers, projections, transform, filters]
        popup = None
        canvas = DiscoveryCanvasWidget()
        canvas.setObjectName('documentation_native_canvas')
        canvas.set_background_color('#ffffff')
        try:
            for name, widget in [('panel_canvas_tools_host', tools.widget), ('panel_canvas_layers_host', layers.widget),
                                 ('panel_canvas_host', canvas), ('panel_projection_host', projections.widget),
                                 ('panel_transform_host', transform.widget), ('panel_filters_host', filters.widget)]:
                add_widget_to_container(host.findChild(QtWidgets.QWidget, name), widget)
            project = SimpleNamespace()
            projections.set_project(project)
            options = [DiscoveryOption(p, d['name'], d['type'], Path('/example/projects/MET_Example') / d['discovery_file'],
                                       parameters=d['parameters'], source=d['source']) for p, d in projection_data.items()]
            projections.set_discovery_options(options, enabled=True, selected_key=snapshot['discovery_key'])
            transform.set_projection(None, populated=True)
            filters.set_metadata_access(FixtureMetadata())
            filters.set_project(project)
            filters.set_filtered_item_counts(expected, expected)
            # Keep the actual left panels and Canvas; omit unrelated right panels
            # and Slicer through parent visibility, with no control relayout.
            for name in ('splitter_discovery_sidebar', 'panel_slicer_host'):
                host.findChild(QtWidgets.QWidget, name).hide()
            host.resize(1040, 620)
            host.findChild(QtWidgets.QSplitter, 'splitter_left_middle').setSizes([280, 750])
            host.findChild(QtWidgets.QSplitter, 'splitter_discovery_left').setSizes([185, 170, 245])
            host.show()
            tools.set_active_mode('selection')
            canvas.set_interaction_mode('selection')
            settle(lambda: canvas._render_backend is not None)
            if not canvas._render_backend_name.startswith('qtquick_native_'):
                raise RuntimeError('Native renderer unavailable; refusing a fallback MET image')
            frames = []
            canvas.render_timing_changed.connect(lambda duration: frames.append(duration))
            style = build_canvas_style(CanvasStyleRequest(1, ids, rows, appearance['point'], appearance['point_colors'], appearance['border'], (), '', (), 0, ()))
            canvas.set_points(points, colors=style.colors, size=style.point_size, metadata_ids=ids,
                              edge_color=style.edge_colors, edge_width=style.edge_widths)
            settle(lambda: canvas._last_native_upload_point_count == expected and len(frames) >= 2, timeout=15)
            canvas.fit_view()
            settle()
            if not canvas.select_metadata_id(item[0]) or canvas.selected_metadata_id() != item[0]:
                raise RuntimeError('The artwork Item could not be selected')
            framebuffer = canvas._quick.grabFramebuffer().convertToFormat(QtGui.QImage.Format.Format_RGBA8888)
            rgba = np.frombuffer(framebuffer.constBits(), dtype=np.uint8).reshape(framebuffer.height(), framebuffer.bytesPerLine() // 4, 4)
            colored = ((rgba[:, :, :3].max(axis=2) - rgba[:, :, :3].min(axis=2)) > 30) & (rgba[:, :, 3] > 200)
            if int(colored.sum()) < 4000:
                raise RuntimeError('MET native framebuffer contains too few colored pixels')
            # The real hover popup, populated from the matching public record and
            # its generated thumbnail. Compact size/fields are supported settings.
            popup = _CanvasTooltipPopup(host)
            popup.setObjectName('documentation_met_tooltip')
            popup.set_thumbnail_alignment('left')
            popup.set_thumbnail_size(180)
            popup.set_lines([f'Artist\t{item[3]}', f'Date\t{item[4]}', f'Medium\t{item[5]}'])
            popup.set_thumbnail_image(media)
            selected_index = int(np.flatnonzero(ids == item[0])[0])
            px, py = canvas._world_to_screen(points[selected_index])
            cursor = canvas.mapToGlobal(QtCore.QPoint(round(px), round(py)))
            popup.move(cursor + QtCore.QPoint(12, 16))
            popup.show()
            settle()
            local_popup = QtCore.QRect(host.mapFromGlobal(popup.pos()), popup.size())
            if not host.rect().contains(local_popup):
                raise RuntimeError('MET artwork popup does not fit within the fixture')
            for name in ('list_projections', 'button_pan_tool', 'button_selection_tool'):
                target = host.findChild(QtWidgets.QWidget, name)
                rect = QtCore.QRect(target.mapTo(host, QtCore.QPoint()), target.size())
                if rect.intersects(local_popup):
                    raise RuntimeError('Artwork popup covers a requested annotation target')
            runtime = detect_native_renderer_runtime()
            sizing = {
                'reason': 'Actual Discovery parent and splitters; right sidebar and Slicer hidden to focus on Projections and canvas tools. No control relayout.',
                'requested_size': [1040, 620], 'backend': canvas._render_backend_name.split(':', 1)[0],
                'native_binary_sha256': hashlib.sha256(runtime.library_path.read_bytes()).hexdigest(),
                'expected_items': expected, 'uploaded_points': canvas._last_native_upload_point_count,
                'completed_frames': len(frames), 'colored_framebuffer_pixels': int(colored.sum()),
                'archive': manifest['archive'], 'archive_url': manifest['url'], 'archive_sha256': archive_hash,
                'archive_entry_hashes': used_entries, 'projection': selected['name'],
                'selected_item': int(item[0]), 'artwork_object_id': item[1], 'artwork_source': item[6],
                'coordinate_identity_check': 'All 5,400 project Items occur once in the saved t-SNE coordinates.',
                'cluster_counts': dict(sorted(Counter(groups.values()).items())),
                'tooltip': {'thumbnail_size': 180, 'alignment': 'left', 'fields': ['Artist', 'Date', 'Medium'],
                            'geometry': [local_popup.x(), local_popup.y(), local_popup.width(), local_popup.height()],
                            'capture': 'Own native tooltip widget grabbed and composited at its real position; no desktop capture.'},
            }
            dependencies = [manifest_path, 'src/DiscoveryArea/domain.py', 'src/DiscoveryArea/canvas/widget.py',
                            'src/DiscoveryArea/canvas/style_preparation.py', 'src/DiscoveryArea/canvas/quick/discovery_canvas_native.qml',
                            'src/DiscoveryArea/controllers/main_controller.py', 'src/DiscoveryArea/controllers/tooltip_text_view.py']
            dependencies += ['src/DiscoveryArea/ui/' + n + '.ui' for n in ('discovery_area', 'canvas_tools', 'canvas_layers', 'projections_panel', 'transform_panel', 'transform_grid_element', 'transform_overlap_element', 'filters_panel', 'canvas_tooltip')]
            dependencies += ['src/DiscoveryArea/controllers/' + n + '.py' for n in ('canvas_tools_panel_controller', 'canvas_layers_panel_controller', 'discovery_panel_controller', 'transform_panel_controller', 'transform_element_controllers', 'filters_panel_controller')]
            save(host, 'discovery-met', {'list_projections': None, 'button_pan_tool': None, 'button_selection_tool': None,
                                        'panel_canvas_layers_host': None, 'checkbox_show_tooltips': None,
                                        'checkbox_show_pins': None, 'checkbox_show_thumbnails': None,
                                        'button_previews_settings': None,
                                        'documentation_native_canvas': None, 'documentation_met_tooltip': local_popup}, dependencies,
                 'All 5,400 Items from the verified public MET bundle in its prepared DINO_ViTS16_IN1k t-SNE projection, colored by its eight k-means groups. Item selection active; MET artwork 39799 selected with its real thumbnail and linked metadata in the hover popup. No calculation, project registration, or persistence.',
                 sizing, popups=(popup,))
        finally:
            if popup is not None: popup.close()
            for controller in controllers: controller.shutdown()
            canvas.close()
            host.close()
