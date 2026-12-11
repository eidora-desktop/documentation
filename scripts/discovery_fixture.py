"""Example-only Discovery captures through the unmodified native Qt Quick renderer."""
from collections import Counter
import csv
import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def capture_discovery(view, source, scratch, app, settle, save):
    overview = view in ('discovery-overview', 'snapshots-panel')
    import numpy as np
    from PySide6 import QtCore, QtGui, QtWidgets
    from shared.qt.ui_loader import load_ui
    from shared.qt.widgets import add_widget_to_container
    from DiscoveryArea.canvas.widget import DiscoveryCanvasWidget
    from DiscoveryArea.canvas.style_preparation import CanvasStyleRequest, build_canvas_style
    from DiscoveryArea.controllers.appearance_panel_controller import AppearancePanelController
    from DiscoveryArea.controllers.canvas_tools_panel_controller import CanvasToolsPanelController
    from DiscoveryArea.controllers.canvas_layers_panel_controller import CanvasLayersPanelController
    from DiscoveryArea.canvas.native.runtime import detect_native_renderer_runtime

    if app.platformName() in ('offscreen', 'minimal'):
        raise RuntimeError('A native graphics session is required; do not bypass the renderer platform guard.')
    fixture_path = Path(__file__).resolve().parents[1] / 'assets/examples/discovery-example.csv'
    records = list(csv.DictReader(fixture_path.open()))
    ids = np.array([int(row['item_id']) for row in records], dtype=np.int64)
    points = np.array([[float(r['x']), float(r['y'])] for r in records], dtype=np.float32)
    rows = {int(i): r for i,r in zip(ids,records)}
    counts = dict(Counter(r['medium'] for r in records))
    mapping = {'Painting': '#318678', 'Color print': '#c9693a', 'Drawing / watercolor': '#657cc4'}

    if len(set(ids)) != 5400 or counts != {'Painting': 3780, 'Color print': 1080, 'Drawing / watercolor': 540}:
        raise ValueError('Expected the full MET Example projection')

    class ExampleMetadata:
        def columns(self):
            return [SimpleNamespace(name='medium', display_name='medium', selection_section='Metadata', value_type='text', unique_values=3)]
        def value_counts(self, _): return list(counts.items())
        def is_group_field(self, _): return False
        def canonical_field_payload(self, payload): return payload

    # Redirect the actual palette/gradient repositories before constructing controls.
    # No personal settings, saved palettes, project databases or recent files are read.
    with patch('shared.paths.application_data_root', return_value=scratch/'application-data'):
        extra_controllers = []
        host = load_ui('DiscoveryArea', 'ui/discovery_area.ui')
        tools = CanvasToolsPanelController()
        layers = CanvasLayersPanelController()
        appearance = AppearancePanelController(status_callback=lambda message: None)
        canvas = DiscoveryCanvasWidget()
        canvas.setObjectName('documentation_native_canvas')
        canvas.set_background_color('#ffffff')
        for name,widget in [('panel_canvas_tools_host',tools.widget),('panel_canvas_layers_host',layers.widget),('panel_appearance_host',appearance.widget),('panel_canvas_host',canvas)]:
            add_widget_to_container(host.findChild(QtWidgets.QWidget,name),widget)
        appearance.set_metadata_access(ExampleMetadata())
        appearance.set_project(SimpleNamespace())  # All metadata access supplied above.
        appearance.apply_preset_payload({'point':{'size':3,'opacity':1}, 'point_colors':{'appearance_mode':'mapped','mode':'categorical','column':'medium','mapping':mapping},'border':{'width':0}})
        settle(lambda: not appearance._metadata_options._pending and appearance._metadata_options._active is None)
        appearance.set_point_color_view_counts('medium',counts,len(ids),total_counts=counts,total=len(ids))
        if overview:
            from DiscoveryArea.controllers.discovery_panel_controller import DiscoveryPanelController
            from DiscoveryArea.controllers.transform_panel_controller import TransformPanelController
            from DiscoveryArea.controllers.filters_panel_controller import FiltersPanelController
            from DiscoveryArea.controllers.slicer_panel_controller import SlicerPanelController
            from DiscoveryArea.controllers.snapshots_panel_controller import SnapshotsPanelController
            from DiscoveryArea.domain import DiscoveryOption
            projections = DiscoveryPanelController()
            transform = TransformPanelController()
            filters = FiltersPanelController()
            slicer = SlicerPanelController()
            snapshots = SnapshotsPanelController()
            extra_controllers = [projections, transform, filters, slicer, snapshots]
            for name, controller in zip(('panel_projection_host','panel_transform_host','panel_filters_host','panel_slicer_host','panel_snapshots_host'),extra_controllers):
                add_widget_to_container(host.findChild(QtWidgets.QWidget,name),controller.widget)
            projections.set_project(SimpleNamespace())
            projections.set_discovery_options(
                [DiscoveryOption(method, 'DINO_ViTS16_IN1k ' + method, kind, None)
                 for method, kind in (('PCA', 'PCA'), ('t-SNE', 't-SNE'), ('UMAP', 'UMAP 0.6'))], enabled=True, selected_key='t-SNE')
            transform.set_projection(None,populated=True)
            class OverviewMetadata(ExampleMetadata):
                def distinct_values(self, name): return sorted(counts)
            for controller in (filters,slicer):
                controller.set_metadata_access(OverviewMetadata())
                controller.set_project(SimpleNamespace())
            filters.set_filtered_item_counts(len(ids),len(ids))
            snapshots.set_project(SimpleNamespace())
        # Use the actual splitters to collapse unrelated panels for a focused view.
        host.resize(1040, 550)
        host.findChild(QtWidgets.QSplitter,'splitter_left_middle').setSizes([0,660])
        host.findChild(QtWidgets.QSplitter,'splitter').setSizes([550,0])
        host.findChild(QtWidgets.QSplitter,'splitter_discovery_sidebar').setSizes([0,550])
        host.findChild(QtWidgets.QSplitter,'splitter_3').setSizes([650,380])
        if view == 'discovery-colors':
            # Omit unrelated panes, including their collapsed splitter handles.
            # The actual Canvas/Appearance layouts retain their own sizing rules.
            for name in ('splitter_discovery_left', 'panel_slicer_host', 'panel_snapshots_host', 'panel_canvas_layers_host'):
                host.findChild(QtWidgets.QWidget, name).hide()
            host.resize(820, 420)
            host.findChild(QtWidgets.QSplitter,'splitter_3').setSizes([506,305])
        elif overview:
            host.resize(1200,640)
            host.findChild(QtWidgets.QSplitter,'splitter_3').setSizes([880,310])
            host.findChild(QtWidgets.QSplitter,'splitter_left_middle').setSizes([310,560])
            host.findChild(QtWidgets.QSplitter,'splitter_discovery_left').setSizes([145,155,322])
            host.findChild(QtWidgets.QSplitter,'splitter_discovery_sidebar').setSizes([145,485])
            host.findChild(QtWidgets.QSplitter,'splitter').setSizes([580,50])
        host.show()
        tools.set_active_mode('pan')
        canvas.set_interaction_mode('pan')
        settle(lambda: canvas._render_backend is not None)
        if not canvas._render_backend_name.startswith('qtquick_native_'):
            raise RuntimeError('Native renderer not available; refusing a fallback screenshot')
        frames = []
        canvas.render_timing_changed.connect(lambda duration: frames.append(duration))
        style = build_canvas_style(CanvasStyleRequest(1,ids,rows,appearance.point_style(),appearance.point_color_style(),appearance.border_style(),(),'',(),0,()))
        canvas.set_points(points, colors=style.colors, size=style.point_size, metadata_ids=ids, edge_color=style.edge_colors, edge_width=style.edge_widths)
        settle(lambda: canvas._last_native_upload_point_count == len(ids) and len(frames) >= 2, timeout=15)
        canvas.set_camera_state({"x_min":-1.05,"x_max":1.05,"y_min":-1,"y_max":1}, preserve_aspect=True)
        canvas._quick.grabFramebuffer()
        settle()
        # Require actual non-background point pixels in the renderer's framebuffer.
        framebuffer = canvas._quick.grabFramebuffer().convertToFormat(QtGui.QImage.Format.Format_RGBA8888)
        rgba = np.frombuffer(framebuffer.constBits(),dtype=np.uint8).reshape(framebuffer.height(),framebuffer.bytesPerLine()//4,4)
        colored = ((rgba[:,:,:3].max(axis=2)-rgba[:,:,:3].min(axis=2))>30) & (rgba[:,:,3]>200)
        if int(colored.sum()) < 400:
            raise RuntimeError('Native framebuffer contains too few colored pixels; no screenshot saved')
        dependencies = ['src/DiscoveryArea/ui/discovery_area.ui','src/DiscoveryArea/ui/canvas_tools.ui','src/DiscoveryArea/ui/canvas_layers.ui','src/DiscoveryArea/ui/appearance_panel.ui','src/DiscoveryArea/controllers/canvas_tools_panel_controller.py','src/DiscoveryArea/controllers/canvas_layers_panel_controller.py','src/DiscoveryArea/controllers/appearance_panel_controller.py','src/DiscoveryArea/canvas/widget.py','src/DiscoveryArea/canvas/style_preparation.py','src/DiscoveryArea/canvas/quick/discovery_canvas_native.qml']
        runtime = detect_native_renderer_runtime()
        sizing = {'reason':'Actual Discovery parent and splitters; unrelated panels collapsed for this detail. No control relayout or renderer patch.', 'backend':canvas._render_backend_name.split(':',1)[0], 'native_binary_sha256':hashlib.sha256(runtime.library_path.read_bytes()).hexdigest(), 'uploaded_points':len(ids),'completed_frames':len(frames),'colored_framebuffer_pixels':int(colored.sum()),'fixture':'assets/examples/discovery-example.csv','logical_font_pixels':16}
        try:
            if overview:
                from DiscoveryArea.presets_repository import PresetEntry
                from shared.qt.thumbnail import square_thumbnail
                preview = QtGui.QPixmap.fromImage(framebuffer)
                with patch.object(snapshots, '_snapshot_pixmap', side_effect=lambda path, edge: square_thumbnail(preview,edge)):
                    snapshots.set_snapshot_entries([PresetEntry('All Items',Path('/example/projects/MET_Example/snapshots/All Items.json'),1768471200)])
                    settle()
                    dependencies += ['src/DiscoveryArea/ui/'+p+'.ui' for p in ('projections_panel','transform_panel','transform_grid_element','transform_overlap_element','filters_panel','slicer_panel','snapshots_panel')]
                    dependencies += ['src/DiscoveryArea/controllers/'+p+'.py' for p in ('discovery_panel_controller','transform_panel_controller','transform_element_controllers','filters_panel_controller','slicer_panel_controller','snapshots_panel_controller')]
                    sizing.update(reason='Complete real Discovery layout; all panels mounted, splitters sized for orientation. Saved-view thumbnail is the completed native fixture framebuffer. No project opened.',requested_size=[1200,640])
                    if view == 'snapshots-panel':
                        panel = snapshots.widget
                        entries = panel.findChild(QtWidgets.QListWidget, 'list_snapshots')
                        if entries.count() != 1:
                            raise RuntimeError('Expected exactly one example snapshot')
                        row = entries.visualItemRect(entries.item(0))
                        if not entries.viewport().rect().contains(row):
                            raise RuntimeError('The saved snapshot row is clipped')
                        row.moveTopLeft(entries.viewport().mapTo(panel, row.topLeft()))
                        sizing.update(reason='Detail of the Snapshots widget in the complete real Discovery parent layout; no panel resizing or control relayout. Thumbnail reuses the completed native fixture framebuffer.',
                                      parent_logical_size=[host.width(), host.height()],
                                      snapshot_count=entries.count())
                        dependencies += ['src/shared/qt/thumbnail.py', 'src/shared/qt/item_views.py',
                                         'src/DiscoveryArea/presets_repository.py', 'src/shared/qt/name_dialog.py',
                                         'src/shared/icons/material/snapshot.svg', 'src/shared/icons/material/snapshot_size.svg']
                        save(panel,view,{'button_add_snapshot':None, 'saved_snapshot':row,
                                        'button_snapshots_options':None, 'button_update_snapshot_0':None},dependencies,
                             'One in-memory snapshot named All Items, with a thumbnail from the completed native 5,400-Item MET canvas. add new enabled; update disabled because the view is unchanged. No project opened or snapshot persisted.',sizing)
                    else:
                        save(host,view,['splitter_discovery_left','panel_canvas_center','panel_slicer_host','splitter_discovery_sidebar',
                                        'panel_projection_host','button_add_new_projection','panel_transform_host',
                                        'button_apply_grid','button_apply_overlap','button_fit_screen','button_find_item',
                                        'button_canvas_background','button_quick_export','checkbox_show_tooltips',
                                        'button_tooltip_settings','button_previews_settings'],dependencies,
                             '5,400 MET Example vector-backed Items on the native canvas with all workspace panels, prepared t-SNE coordinates and one in-memory snapshot entry. All Items included; no filter, transform, group or snapshot persisted.',sizing)
            elif view == 'discovery-colors':
                panes = [host.findChild(QtWidgets.QWidget,n) for n in ('panel_canvas_center','panel_appearance_host')]
                edges = [(p.mapTo(host,QtCore.QPoint()).y(),p.height()) for p in panes]
                if edges[0] != edges[1]:
                    raise RuntimeError(f'Canvas/Appearance edges are not aligned: {edges}')
                sizing.update(reason='Actual parent layout with unrelated panes hidden for this focused detail; native splitter and all control sizing preserved.', requested_size=[820,420], aligned_panel_edges=list(edges[0]), panel_widths=[p.width() for p in panes])
                save(host,view,['combo_point_color_column','table_point_colors','documentation_native_canvas',
                                'button_table_point_colors_palette_picker'],dependencies,'5,400 MET Example Items; medium mapped to three colors through the real appearance style builder and native renderer. Prepared t-SNE coordinates.',sizing)
            else:
                before_lasso = canvas._quick.grabFramebuffer()
                polygon=[[-.84,-.42],[-.39,-.62],[-.18,-.28],[-.37,.06],[-.76,-.03]]
                tools.set_active_mode('lasso')
                canvas.set_interaction_mode('lasso')
                canvas.set_lasso_area_payloads([{'area_id':'example-area','label':'Study area','color_hex':'#318678','polygon':polygon}])
                canvas.set_lasso_selected_polygon_index(0)
                settle(lambda: canvas._quick.grabFramebuffer() != before_lasso, timeout=10)
                sizing["lasso_frame_changed"] = True
                center=host.findChild(QtWidgets.QWidget,'panel_canvas_center')
                handle = canvas._world_to_screen(np.array(polygon[3]))
                offset = canvas.mapTo(center,QtCore.QPoint(0,0))
                handle_rect = QtCore.QRect(round(handle[0])+offset.x()-12,round(handle[1])+offset.y()-12,24,24)
                for vertex in polygon:
                    sx,sy = canvas._world_to_screen(np.array(vertex))
                    if not (8 <= sx <= canvas.width()-8 and 8 <= sy <= canvas.height()-8):
                        raise RuntimeError('A lasso corner is clipped')
                save(center,view,{'button_lasso_tool':None,'lasso_corner_handle':handle_rect},dependencies,'The same MET t-SNE projection in Lasso mode with a saved example area. The area is loaded into the real native overlay renderer; no project or group is written.',sizing)
        finally:
            for controller in extra_controllers: controller.shutdown()
            appearance.shutdown();tools.shutdown();layers.shutdown();canvas.close();host.close()
