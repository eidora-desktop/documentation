"""Render selected documentation fixtures through real EIDORA forms/controllers.

Uses isolated, read-only fixture services; never opens the user's application or
projects. Explicit --views makes each capture batch reproducible.
"""
from __future__ import annotations

import argparse
from zipfile import ZipFile
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import tempfile
import tarfile
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MET_VIEW = 'discovery-met'
VIEWS = ('project-chooser', 'project-chooser-empty', 'metadata-link', 'canvas-tools', 'preview-settings', 'figure-settings', 'discovery-colors', 'discovery-lasso', 'vector-reduction', 'group-export', 'filter-query', 'slicer-controls', 'item-details', 'vector-import')
VIEWS += ('media-overview', 'embeddings-overview', 'metadata-overview', 'discovery-overview', 'pins-settings', 'canvas-previews', 'figures-overview', 'animation-timeline', 'snapshots-panel')
VIEWS += (MET_VIEW,)
VIEWS += ('model-execution',)
VIEWS += ('new-projection',)
VIEWS += ('model-zoo',)
VIEWS += ('filter-simple', 'storage-settings', 'vector-export')
ENTRY_VIEWS = ('project-menu', 'eidora-menu', 'media-unlinked', 'vector-actions', 'vector-info',
               'metadata-source', 'metadata-record-menu', 'metadata-tab-menu', 'neighbor-search',
               'new-figure', 'comparison-layout')
VIEWS += ENTRY_VIEWS
MET_DATA = {'metadata-link', 'vector-import', 'vector-export', 'neighbor-search', 'vector-info',
            'metadata-source', 'metadata-tab-menu', 'metadata-record-menu'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'assets/images')
    parser.add_argument('--views', nargs='+', required=True, choices=VIEWS)
    parser.add_argument('--platform', choices=('offscreen', 'native'), default='offscreen')
    parser.add_argument('--revision', help='Render tracked source at this commit in temporary storage; reuse the native binary, recording its hash.')
    parser.add_argument('--met-archive', type=Path, help='Pinned public MET ZIP for views using the original example data. Never installed as a project.')
    args = parser.parse_args()
    if (MET_DATA | {MET_VIEW}).intersection(args.views) and not args.met_archive:
        parser.error('Pass --met-archive with the pinned public MET ZIP for this view.')
    if any(v.startswith('discovery-') or v == 'snapshots-panel' for v in args.views) and args.platform != 'native':
        parser.error('Discovery captures require --platform native and a working graphics session.')
    source = args.source.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    sys.dont_write_bytecode = True
    os.environ['QT_QPA_PLATFORM'] = 'offscreen' if args.platform == 'offscreen' else ('cocoa' if sys.platform == 'darwin' else 'windows' if sys.platform == 'win32' else 'xcb')
    os.environ['QT_SCALE_FACTOR'] = '2' if args.platform == 'offscreen' else '1'
    os.environ['EIDORA_DISCOVERY_QUICK_HOST'] = 'widget'
    with tempfile.TemporaryDirectory(prefix='eidora-docs-fixtures-') as scratch:
        scratch = Path(scratch)
        revision = subprocess.check_output(['git', '-C', str(source), 'rev-parse', args.revision or 'HEAD'], text=True).strip()
        if args.revision:
            frozen = scratch / 'source'
            frozen.mkdir()
            archive = subprocess.check_output(['git', '-C', str(source), 'archive', revision, 'src'])
            with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
                bundle.extractall(frozen, filter='data')
            native = Path('src/DiscoveryArea/canvas/native')
            for relative in (native/'packaged/DiscoveryRenderer', native/'build/DiscoveryRenderer', Path('build/discovery_renderer/DiscoveryRenderer')):
                if (source/relative).is_dir():
                    shutil.copytree(source/relative, frozen/relative, dirs_exist_ok=True)
            source = frozen
        sys.path.insert(0, str(source / 'src'))
        render(args.views, source, output, scratch, revision, args.met_archive)


def render(views, source, output, scratch, revision, met_archive=None):
    os.environ["MPLCONFIGDIR"] = str(scratch / "matplotlib")
    os.environ["XDG_CACHE_HOME"] = str(scratch / "cache")
    from PySide6 import QtCore, QtGui, QtWidgets
    from shared.qt.theme import install_theme
    from eidora_version import __version__

    QtCore.QSettings.setDefaultFormat(QtCore.QSettings.Format.IniFormat)
    for scope in (QtCore.QSettings.Scope.UserScope, QtCore.QSettings.Scope.SystemScope):
        QtCore.QSettings.setPath(QtCore.QSettings.Format.IniFormat, scope, str(scratch))
    app = QtWidgets.QApplication([])
    app.setApplicationName('EIDORA Documentation Fixtures')
    app.setOrganizationName('Documentation Fixtures')
    app.setQuitOnLastWindowClosed(False)
    app.setStyle('Fusion')
    font = QtGui.QFont('Arial', 12)
    font.setPixelSize(16)
    app.setFont(font)
    theme = install_theme(app)
    theme.set_preference('light')
    images = []
    common_sources = ['src/shared/qt/ui_loader.py', 'src/shared/qt/theme.py',
                      'src/shared/qt/icons.py', 'src/shared/qt/panel_controller.py']

    def settle(predicate=lambda: True, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            app.processEvents()
            if predicate():
                app.processEvents()
                return
            time.sleep(.01)
        raise RuntimeError('Fixture did not reach its expected UI state')

    def visible_text(widget):
        values = []
        for child in [widget, *widget.findChildren(QtWidgets.QWidget)]:
            if not child.isVisibleTo(widget):
                continue
            for key in ('toolTip', 'accessibleName'):
                value = getattr(child, key)()
                if value:
                    values.append(value)
            if isinstance(child, (QtWidgets.QLabel, QtWidgets.QLineEdit, QtWidgets.QAbstractButton)):
                values.append(child.text())
            if isinstance(child, (QtWidgets.QPlainTextEdit, QtWidgets.QTextEdit)):
                values.append(child.toPlainText())
            if isinstance(child, QtWidgets.QComboBox):
                values.extend(child.itemText(i) for i in range(child.count()))
            if isinstance(child, QtWidgets.QMenu):
                values.extend(action.text() for action in child.actions())
            if isinstance(child, QtWidgets.QTreeWidget):
                iterator = QtWidgets.QTreeWidgetItemIterator(child)
                while iterator.value() is not None:
                    item = iterator.value()
                    for column in range(child.columnCount()):
                        values.extend((item.text(column), item.toolTip(column)))
                    iterator += 1
            elif isinstance(child, QtWidgets.QAbstractItemView) and child.model():
                model = child.model()
                columns = 1 if isinstance(model, QtCore.QAbstractListModel) else model.columnCount(QtCore.QModelIndex())
                for row in range(min(model.rowCount(QtCore.QModelIndex()), 100)):
                    for column in range(columns):
                        value = model.data(model.index(row, column))
                        if value is not None:
                            values.append(str(value))
        values = list(dict.fromkeys(value for value in values if value))
        combined = '\n'.join(values)
        if any(value in combined for value in (str(Path.home()), str(source), str(output), str(scratch), '/Users/', '\\Users\\')):
            raise RuntimeError('Private local path found in fixture text')
        return values

    def save(widget, view, targets, dependencies, state, sizing=None, popups=(), region=None):
        widget.ensurePolished()
        theme.apply_to(widget)
        if widget.layout():
            widget.layout().activate()
        settle()
        text = visible_text(widget)
        bounds = widget.rect() if region is None else region
        if not widget.rect().contains(bounds):
            raise RuntimeError('Capture region outside the fixture')
        if region is not None:
            sizing = dict(sizing or {}, parent_size=[widget.width(), widget.height()],
                          capture_rect=list(bounds.getRect()))
        rectangles = {}
        for name in targets:
            supplied = targets.get(name) if isinstance(targets, dict) else None
            if isinstance(supplied, QtCore.QRect):
                rect = supplied
                pos = rect.topLeft()
            else:
                child = widget.findChild(QtWidgets.QWidget, name)
                if child is None or not child.isVisibleTo(widget):
                    raise RuntimeError(f'Missing visible screenshot target: {name}')
                pos = child.mapTo(widget, QtCore.QPoint(0, 0))
                rect = QtCore.QRect(pos, child.size())
            if not bounds.contains(rect):
                raise RuntimeError(f'Clipped screenshot target: {name}')
            rectangles[name] = [pos.x()-bounds.x(), pos.y()-bounds.y(), rect.width(), rect.height()]
        filename = view + '.png'
        pixmap = widget.grab(bounds)
        # QWidget.grab omits native tooltip windows. Grab only these owned
        # fixture widgets at their real positions; never capture the desktop.
        for popup in popups:
            parent = popup.parentWidget()
            while parent is not None and parent is not widget:
                parent = parent.parentWidget()
            if not popup.isVisible() or parent is None:
                raise RuntimeError('Expected a visible fixture-owned popup')
            text.extend(visible_text(popup))
            pos = widget.mapFromGlobal(popup.pos())
            if not bounds.contains(QtCore.QRect(pos, popup.size())):
                raise RuntimeError('Fixture popup extends outside the capture')
            painter = QtGui.QPainter(pixmap)
            painter.drawPixmap(pos - bounds.topLeft(), popup.grab())
            painter.end()
        if pixmap.width() != 2 * bounds.width() or pixmap.height() != 2 * bounds.height():
            raise RuntimeError('Expected an exact 2x capture')
        if not pixmap.save(str(output / filename), 'PNG'):
            raise RuntimeError('Could not write fixture render')
        paths = sorted(set(common_sources + dependencies))
        images.append({
            'capture_platform': app.platformName(), 'render_style': 'Fusion / Arial 16 logical px / light / 2x',
            'file': filename, 'logical_size': [bounds.width(), bounds.height()],
            'pixel_size': [pixmap.width(), pixmap.height()], 'targets': rectangles,
            'visible_text': text, 'fixture_state': state, 'fixture_sizing': sizing or {},
            'source_hashes': {p: hashlib.sha256((source/p).read_bytes()).hexdigest() for p in paths},
            'source_revision': revision,
            'image_sha256': hashlib.sha256((output/filename).read_bytes()).hexdigest(),
        })

    def chooser(empty=False):
        from MainWindow.controllers.project_chooser_controller import ProjectChooserController
        from project.domain import Project
        from project.service import ProjectService

        class ExampleProjects:
            workspace_root = Path('/example/projects')
            normalize_name = staticmethod(ProjectService.normalize_name)

            def list_known_projects(self, **_):
                if empty:
                    return []
                return [Project('MET_Example', self.workspace_root/'MET_Example', 1)]

        with patch('MainWindow.controllers.project_chooser_controller.report_repository',
                   return_value=SimpleNamespace(has_unreviewed_problem=lambda: False)):
            controller = ProjectChooserController(ExampleProjects())
        dialog = controller.dialog
        branding = dialog.findChild(QtWidgets.QWidget, 'panel_branding')
        label = dialog.findChild(QtWidgets.QLabel, 'label_instruction')
        width = max(220, label.fontMetrics().horizontalAdvance(label.text()) + 48)
        branding.setFixedWidth(width)
        dialog.resize(640 if empty else 880, 420)
        dialog.show()
        settle()
        if label.fontMetrics().horizontalAdvance(label.text()) > label.contentsRect().width():
            raise RuntimeError('Project chooser instruction would wrap')
        targets = ['button_new_project', 'list_projects', 'button_open_project', 'button_import_project']
        state = 'Only MET_Example is listed and selected in /example/projects.'
        sizing = {'branding_width': width, 'reason': 'Keep the chooser instruction on one line; fixture-only geometry.'}
        if empty:
            projects = dialog.findChild(QtWidgets.QListWidget, 'list_projects')
            panel = dialog.findChild(QtWidgets.QWidget, 'panel_no_projects')
            download = dialog.findChild(QtWidgets.QPushButton, 'button_download_example')
            open_button = dialog.findChild(QtWidgets.QPushButton, 'button_open_project')
            new_button = dialog.findChild(QtWidgets.QPushButton, 'button_new_project')
            if projects.count() or projects.isVisible() or not panel.isVisible() or not download.isEnabled() or open_button.isEnabled() or not new_button.isDefault():
                raise RuntimeError('Expected empty chooser with Download MET Example enabled and Open disabled')
            targets = ['button_download_example', 'button_new_project', 'label_instruction',
                       'label_no_projects', 'button_open_project', 'button_import_project', 'button_more_options']
            state = 'No known projects; Download MET Example available; New Project is the default action; Open disabled. No download or project creation invoked.'
            sizing.update({'requested_size': [640, 420], 'empty_state_checked': True,
                           'instruction_single_line_checked': True})
        save(dialog, 'project-chooser-empty' if empty else 'project-chooser', targets,
             ['src/MainWindow/ui/project_chooser.ui',
              'src/MainWindow/controllers/project_chooser_controller.py', 'src/MainWindow/controllers/project_chooser_row.py',
              'src/shared/qt/branding.py', 'src/shared/branding/eidora_logo_ui.png', 'src/shared/branding/eidora_wordmark.svg'],
             state, sizing)
        dialog.hide()
        controller.dispose()

    # Read the two public databases in isolation. No project is registered or
    # opened. Release repositories may initialize SQLite state on these copies.
    if MET_DATA.intersection(views):
        pin = json.loads((source / 'src/project/resources/starter-collection.json').read_text())
        with met_archive.open('rb') as stream:
            if (met_archive.stat().st_size != pin['archive_bytes'] or
                    hashlib.file_digest(stream, 'sha256').hexdigest() != pin['sha256']):
                raise ValueError('Unexpected MET Example archive')
        with ZipFile(met_archive) as archive:
            inputs = ['metadata/metadata.db', 'media/media_index.db']
            if {'vector-export', 'neighbor-search', 'vector-info'}.intersection(views):
                inputs.append('embeddings/embeddings.db')
                artifacts = [name for name in archive.namelist()
                             if name.startswith('MET_Example/embeddings/run_') and name.endswith('.npz')]
                if len(artifacts) != 1 or len(Path(artifacts[0]).parts) != 3:
                    raise ValueError('Expected one MET vector artifact')
                inputs.append(artifacts[0].removeprefix('MET_Example/'))
            for filename in inputs:
                target = scratch / 'met-data' / filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read('MET_Example/' + filename))

    def metadata():
        from MetadataArea.controllers.link_tables_dialog_controller import LinkTablesDialogController
        from MetadataArea.table_repository import list_tables

        database = scratch / 'met-data/metadata/metadata.db'
        catalogue = next(t for t in list_tables(database) if t.name == 'MET_metadata.json')
        controller = LinkTablesDialogController(database, catalogue.id)
        try:
            controller.dialog.resize(760, 720)
            controller.dialog.show()
            controller._suggest()
            settle(lambda: controller.preview is not None)
            combo = controller.preview_filter
            initial_width = combo.width()
            combo.setMinimumWidth(max(combo.fontMetrics().horizontalAdvance(combo.itemText(i))
                                      for i in range(combo.count())) + 40)
            settle()
            preview = controller.preview
            assert (preview.matched_count, preview.existing_count, preview.missing_count,
                    preview.ambiguous_count, preview.linkable_count) == (5400, 5400, 0, 0, 0)
            assert controller.source_column.currentText() == 'image_filename'
            assert controller.target_column.currentText() == 'Filename (MET_artworks)'
            assert controller.link_button.text() == 'Already linked' and not controller.link_button.isEnabled()
            save(controller.dialog, 'metadata-link', ['combo_source_column', 'combo_target_column',
                 'label_match_coverage', 'table_match_preview', 'label_preview_count', 'button_link'],
                 ['src/MetadataArea/ui/link_tables_dialog.ui',
                  'src/MetadataArea/controllers/link_tables_dialog_controller.py', 'src/shared/qt/table_preview.py',
                  'src/MetadataArea/relationship_repository.py', 'src/MetadataArea/relationship_service.py',
                  'src/MediaArea/item_reference_repository.py'],
                 'MET_metadata.json image_filename to Filename (MET_artworks). Release best match and preview found all 5,400 records already linked. No link applied.',
                 {'requested_dialog': [760, 720], 'filter_width_before': initial_width,
                  'filter_width_after': combo.width(),
                  'reason': 'The default width clips the count. Allow the full preview filter labels including totals, with the normal scrollable table.'})
        finally:
            controller.dispose()

    def canvas():
        from DiscoveryArea.controllers.canvas_tools_panel_controller import CanvasToolsPanelController
        controller = CanvasToolsPanelController()
        panel = controller.widget
        from shared.qt.ui_loader import load_ui
        from shared.qt.widgets import add_widget_to_container
        host = load_ui('DiscoveryArea', 'ui/discovery_area.ui')
        host.resize(1200, 720)
        add_widget_to_container(host.findChild(QtWidgets.QWidget, 'panel_canvas_tools_host'), panel)
        host.show()
        controller.set_active_mode('pan')
        settle()
        buttons = ['button_pan_tool', 'button_selection_tool', 'button_zoom_tool', 'button_lasso_tool',
                   'button_fit_screen', 'button_find_item', 'button_canvas_background', 'button_quick_export']
        for name in buttons:
            if panel.findChild(QtWidgets.QToolButton, name).icon().isNull():
                raise RuntimeError(f'Missing icon: {name}')
        save(panel.findChild(QtWidgets.QWidget, 'panel_upper_tools'), 'canvas-tools', buttons[:4],
             ['src/DiscoveryArea/ui/canvas_tools.ui', 'src/DiscoveryArea/ui/discovery_area.ui', 'src/DiscoveryArea/controllers/canvas_tools_panel_controller.py'] +
             ['src/shared/icons/material/'+n+'.svg' for n in ('canvas_pan','select','canvas_zoom','canvas_lasso','canvas_fit','find_item','fill_color','quick_export')],
             'Four mode buttons in native vertical order; Pan selected. Detail of the upper tool group, no canvas or project loaded.',
             {'reason': 'Toolbar width resolved by the real Discovery parent layout. Capture the upper mode group only, excluding the spacer and action buttons; no forced toolbar width.'})
        controller.shutdown()
        panel.close()
        host.close()

    def previews():
        from MediaArea.controllers.new_thumbnails_dialog_controller import NewThumbnailsDialogController
        from MediaArea.domain import ProcessInputKind, ProcessInputReference
        item = ProcessInputReference(ProcessInputKind.MEDIA_SOURCE, 'met-images', 'MET_artworks', 'image', 5400)
        controller = NewThumbnailsDialogController([item], set(), preselected_input=item, fixed_input=True)
        controller.dialog.findChild(QtWidgets.QLineEdit, 'edit_thumbnail_variant_name').setText('MET thumbnails')
        tree = controller.dialog.findChild(QtWidgets.QTreeWidget, 'tree_parameters')
        for i in range(tree.topLevelItemCount()):
            if tree.topLevelItem(i).text(0) == 'Advanced': tree.topLevelItem(i).setExpanded(True)
        controller.dialog.resize(600, 378)
        controller.dialog.show()
        controller.dialog.clearFocus()
        settle()
        save(controller.dialog, 'preview-settings', ['combo_preview_kind', 'edit_thumbnail_variant_name', 'tree_parameters', 'button_run_thumbnail_processing'],
             ['src/MediaArea/ui/new_thumbnails_dialog.ui','src/MediaArea/controllers/new_thumbnails_dialog_controller.py','src/MediaArea/controllers/preview_parameters_panel_controller.py'],
             '5,400 MET artwork images, with thumbnail settings. No processing job submitted.', {'requested_dialog': [600, 378], 'reason': 'Keep output name and image options readable; advanced image quality expanded using the real tree control.'})
        controller._disconnect()
        controller.dialog.close()

    def figure_settings():
        from FiguresArea.controllers.figure_settings_panel_controller import FigureSettingsPanelController
        from FiguresArea.controllers.plot_tab_controller import PlotTabController
        controller = FigureSettingsPanelController()
        plot = PlotTabController(project_root=None)
        controller.set_active_plot_tab(plot)
        controller.widget.resize(440, 470)
        controller.widget.show()
        settle(lambda: controller._measurement_future is None and not plot._preview_pending, timeout=30)
        save(controller.widget, 'figure-settings', ['panel_page_buttons', 'tree_figure_parameters',
             'button_plot_page', 'button_legend_page', 'button_apply_figure_settings', 'button_export_figure'],
             ['src/FiguresArea/ui/plot_settings_panel.ui', 'src/FiguresArea/controllers/figure_settings_panel_controller.py'], 'Real figure settings panel for a new journal figure; no saved project.')
        controller.shutdown();plot.shutdown();controller.widget.close();plot.widget.close()

    def discovery(view):
        if view == MET_VIEW:
            from met_discovery_fixture import capture_met_discovery
            return capture_met_discovery(met_archive, source, scratch, app, settle, save)
        from discovery_fixture import capture_discovery
        capture_discovery(view, source, scratch, app, settle, save)

    def workspace(view):
        from workspace_fixtures import capture_workspace
        capture_workspace(view, settle, save)

    def controls(view):
        from exploration_controls_fixture import capture_controls
        capture_controls(view, settle, save)

    def workflow(view):
        from workflow_fixtures import capture_workflow
        capture_workflow(view, scratch, settle, save)

    def overview(view):
        from panel_fixtures import capture_panel
        with patch('shared.paths.application_data_root', return_value=scratch/'application-data'):
            capture_panel(view, scratch, settle, save)

    def transfer(view):
        from transfer_fixtures import capture_transfer
        with patch('shared.paths.application_data_root', return_value=scratch/'application-data'):
            capture_transfer(view, source, scratch, settle, save)
        script = 'scripts/transfer_fixtures.py'
        images[-1]['fixture_hashes'] = {script: hashlib.sha256((ROOT/script).read_bytes()).hexdigest()}

    def entry(view):
        from entry_fixtures import capture_entry
        with patch('shared.paths.application_data_root', return_value=scratch/'application-data'):
            capture_entry(view, scratch, settle, save, met_archive)
        scripts = ['entry_fixtures.py']
        if view.startswith(('metadata-', 'media-', 'vector-')):
            scripts.append('panel_fixtures.py')
        if view == 'comparison-layout':
            scripts.append('figure_panel_fixtures.py')
        images[-1]['fixture_hashes'] = {
            'scripts/'+name: hashlib.sha256((ROOT/'scripts'/name).read_bytes()).hexdigest() for name in scripts}

    def model_execution():
        from model_execution_fixture import capture_model_execution
        capture_model_execution(scratch, settle, save)

    def new_projection():
        from projection_fixture import capture_projection
        capture_projection(settle, save, theme)

    def model_zoo():
        from model_zoo_fixture import capture_model_zoo
        capture_model_zoo(scratch, settle, save)
        images[-1]['fixture_hashes'] = {
            name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
            for name in ('scripts/model_zoo_fixture.py', 'scripts/fixtures/model-zoo/catalog.json',
                         'scripts/fixtures/model-zoo/README.md', 'scripts/fixtures/model-zoo/config.yaml')
        }

    def deny_network(*_, **__):
        raise RuntimeError('Network access is disabled for documentation fixtures')

    with patch.object(socket.socket, 'connect', deny_network), patch.object(socket, 'create_connection', deny_network):
        renderers = {'project-chooser': chooser, 'metadata-link': metadata, 'canvas-tools': canvas, 'preview-settings': previews, 'figure-settings': figure_settings,
                     'project-chooser-empty': lambda: chooser(empty=True),
                     'model-zoo': model_zoo,
                     'discovery-colors': lambda: discovery('discovery-colors'),
                     'discovery-lasso': lambda: discovery('discovery-lasso'),
                     'vector-reduction': lambda: workspace('vector-reduction'),
                     'group-export': lambda: workspace('group-export'),
                     'filter-query': lambda: controls('filter-query'),
                     'filter-simple': lambda: controls('filter-simple'),
                     'slicer-controls': lambda: controls('slicer-controls'),
                     'item-details': lambda: workflow('item-details'),
                     'vector-import': lambda: workflow('vector-import')}
        renderers['discovery-overview'] = lambda: discovery('discovery-overview')
        renderers[MET_VIEW] = lambda: discovery(MET_VIEW)
        renderers['snapshots-panel'] = lambda: discovery('snapshots-panel')
        renderers['model-execution'] = model_execution
        renderers['new-projection'] = new_projection
        for view in ENTRY_VIEWS:
            renderers[view] = lambda view=view: entry(view)
        for view in ('storage-settings', 'vector-export'):
            renderers[view] = lambda view=view: transfer(view)
        for view in ('media-overview', 'embeddings-overview', 'metadata-overview', 'pins-settings', 'canvas-previews', 'figures-overview', 'animation-timeline'):
            renderers[view] = lambda view=view: overview(view)
        for view in dict.fromkeys(views):
            renderers[view]()
    prior = json.loads((output/'capture-manifest.json').read_text()) if (output/'capture-manifest.json').exists() else {}
    # Preserve the position of an existing view when refreshing its geometry.
    captures = {item['file']: item for item in prior.get('images', [])
                if item['file'].removesuffix('.png') in VIEWS}
    captures.update((item['file'], item) for item in images)
    for item in captures.values():
        item.setdefault('capture_platform', 'offscreen')
        item.setdefault('render_style', 'Fusion / Arial 16 logical px / light / 2x')
    manifest = {
        'application_version': __version__, 'source_revision': revision, 'qt_version': QtCore.qVersion(),
        'renderer': 'Qt real widgets / Fusion / Arial 16 logical px / light / 2x; capture platform recorded per image',
        'review_stage': 'Documentation capture method approved; local review',
        'isolation': 'Isolated fixtures and temporary MET database copies, isolated QSettings, no personal projects/preferences; Python socket connections blocked.',
        'capture_scope': 'Real form/controller renders, not native-platform appearance or end-to-end app validation.',
        'fixture_hashes': {f'assets/examples/{name}': hashlib.sha256((ROOT/'assets/examples'/name).read_bytes()).hexdigest()
                           for name in ('linking-vectors.csv', 'linking-metadata.csv', 'discovery-example.csv', '10465.webp')},
        'images': list(captures.values()),
    }
    provenance = 'scripts/fixtures/met-example.json'
    manifest['fixture_hashes'][provenance] = hashlib.sha256((ROOT / provenance).read_bytes()).hexdigest()
    manifest['met_example'] = json.loads((ROOT / provenance).read_text())
    for item in manifest['images']:
        manifest['fixture_hashes'].update(item.get('fixture_hashes', {}))
        if item['file'] == 'model-execution.png':
            fixture = item['fixture_sizing']
            manifest['fixture_hashes'][fixture['fixture_file']] = fixture['fixture_sha256']
    (output/'capture-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps({'rendered': [i['file'] for i in images], 'sizes': {i['file']: i['pixel_size'] for i in images},
                      'privacy_check': 'passed', 'fixture_state_checks': 'passed'}))


if __name__ == '__main__':
    main()
