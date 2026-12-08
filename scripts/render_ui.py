"""Render selected documentation fixtures through real EIDORA forms/controllers.

Uses isolated, read-only fixture services; never opens the user's application or
projects. Explicit --views makes each capture batch reproducible.
"""
from __future__ import annotations

import argparse
import csv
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
VIEWS += ('media-overview', 'embeddings-overview', 'metadata-overview', 'discovery-overview', 'pins-settings', 'figures-overview', 'animation-timeline', 'snapshots-panel')
VIEWS += (MET_VIEW,)
VIEWS += ('model-execution',)
VIEWS += ('new-projection',)
VIEWS += ('model-zoo',)
VIEWS += ('filter-simple',)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'assets/images')
    parser.add_argument('--views', nargs='+', required=True, choices=VIEWS)
    parser.add_argument('--platform', choices=('offscreen', 'native'), default='offscreen')
    parser.add_argument('--revision', help='Render tracked source at this commit in temporary storage; reuse the native binary, recording its hash.')
    parser.add_argument('--met-archive', type=Path, help='Pinned public MET ZIP; required only for discovery-met. Never installed as a project.')
    args = parser.parse_args()
    if MET_VIEW in args.views and not args.met_archive:
        parser.error('discovery-met requires --met-archive pointing to the pinned public MET ZIP.')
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

    def save(widget, view, targets, dependencies, state, sizing=None, popups=()):
        widget.ensurePolished()
        theme.apply_to(widget)
        if widget.layout():
            widget.layout().activate()
        settle()
        text = visible_text(widget)
        bounds = widget.rect()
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
            rectangles[name] = [pos.x(), pos.y(), rect.width(), rect.height()]
        filename = view + '.png'
        pixmap = widget.grab()
        # QWidget.grab omits native tooltip windows. Grab only these owned
        # fixture widgets at their real positions; never capture the desktop.
        for popup in popups:
            if not popup.isVisible() or popup.parentWidget() is not widget:
                raise RuntimeError('Expected a visible fixture-owned popup')
            text.extend(visible_text(popup))
            pos = widget.mapFromGlobal(popup.pos())
            if not bounds.contains(QtCore.QRect(pos, popup.size())):
                raise RuntimeError('Fixture popup extends outside the capture')
            painter = QtGui.QPainter(pixmap)
            painter.drawPixmap(pos, popup.grab())
            painter.end()
        if pixmap.width() != 2 * widget.width() or pixmap.height() != 2 * widget.height():
            raise RuntimeError('Expected an exact 2x capture')
        if not pixmap.save(str(output / filename), 'PNG'):
            raise RuntimeError('Could not write fixture render')
        paths = sorted(set(common_sources + dependencies))
        images.append({
            'capture_platform': app.platformName(), 'render_style': 'Fusion / Arial 16 logical px / light / 2x',
            'file': filename, 'logical_size': [widget.width(), widget.height()],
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
                return [Project('MET_Example', self.workspace_root/'MET_Example', 1),
                        Project('Botanical_collection', self.workspace_root/'Botanical_collection', 1)]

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
        state = 'Two example projects; first project selected; only /example/projects paths.'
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

    def metadata():
        from MetadataArea.controllers.link_tables_dialog_controller import LinkTablesDialogController
        from MetadataArea.domain import MetadataColumn, MetadataTable, TableLinkRequest, TableLinkPreview

        # Same fixture files offered in the worked user-guide example.
        with (ROOT/'assets/examples/linking-vectors.csv').open() as f:
            items = list(csv.DictReader(f))
        with (ROOT/'assets/examples/linking-metadata.csv').open() as f:
            records = list(csv.DictReader(f))
        key = 'catalogue_number'
        lookup = {row[key]: i for i, row in enumerate(items, 1)}
        tables = [MetadataTable('metadata', 'Items'), MetadataTable('catalogue', 'Botanical catalogue')]

        class ExampleRelationships:
            repository = None

            def __init__(self):
                self.repository = self

            def can_link(self):
                return True

            def list_columns(self, table_id):
                names = ('id', key) if table_id == 'metadata' else ('id', *records[0].keys())
                return [MetadataColumn(name) for name in names]

            def best_match(self, _table_id, cancelled):
                return TableLinkRequest('catalogue', key, 'metadata', key, 'Catalogue to Items')

            def preview(self, request, row_filter):
                rows = [(i, row[key], lookup.get(row[key]), 'Matched' if row[key] in lookup else 'Missing')
                        for i, row in enumerate(records, 1)]
                matched = sum(row[3] == 'Matched' for row in rows)
                shown = [r for r in rows if row_filter == 'all' or (row_filter == 'unmatched' and r[3] == 'Missing')]
                return TableLinkPreview(request, 1, matched, len(rows)-matched, 0, 0, matched,
                                        tuple(shown), tuple(r[1] if r[3] == 'Matched' else '' for r in shown),
                                        tuple(1 if r[3] == 'Matched' else 0 for r in shown))

            def link(self, _preview):
                raise RuntimeError('Documentation fixture is read-only')

        with patch('MetadataArea.controllers.link_tables_dialog_controller.MetadataRelationshipService',
                   return_value=ExampleRelationships()), \
             patch('MetadataArea.controllers.link_tables_dialog_controller.list_tables', return_value=tables):
            controller = LinkTablesDialogController(None, 'catalogue')
        try:
            controller.dialog.resize(760, 720)
            controller.dialog.show()
            controller._suggest()
            settle(lambda: controller.preview is not None and controller.link_button.isEnabled())
            assert controller.preview.matched_count == 4 and controller.preview.missing_count == 1
            preview = controller.preview_table
            minimum = preview.horizontalHeader().height() + sum(preview.rowHeight(i) for i in range(preview.rowCount())) + 12
            preview.setMinimumHeight(minimum)
            controller.dialog.layout().activate()
            settle()
            if preview.visualItemRect(preview.item(4, 1)).bottom() >= preview.viewport().height():
                raise RuntimeError('The unmatched example row is clipped')
            save(controller.dialog, 'metadata-link', ['combo_source_column', 'combo_target_column',
                 'label_match_coverage', 'table_match_preview', 'label_preview_count', 'button_link'],
                 ['src/MetadataArea/ui/link_tables_dialog.ui',
                  'src/MetadataArea/controllers/link_tables_dialog_controller.py', 'src/shared/qt/table_preview.py'],
                 'Botanical catalogue → Items by catalogue_number. Four matches; BOT-005 has no Item; linking not applied.',
                 {'requested_dialog': [760, 720], 'preview_minimum_height': minimum,
                  'reason': 'Keep every example row and its count visible; no hidden rows or reduced fonts.'})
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
        item = ProcessInputReference(ProcessInputKind.MEDIA_SOURCE, 'example-video', 'Botanical videos', 'video', 24)
        controller = NewThumbnailsDialogController([item], set(), preselected_input=item, fixed_input=True)
        combo = controller._kind
        for i in range(combo.count()):
            if 'Video clips' in combo.itemText(i): combo.setCurrentIndex(i); break
        controller.dialog.findChild(QtWidgets.QLineEdit, 'edit_thumbnail_variant_name').setText('Clips 5s')
        tree = controller.dialog.findChild(QtWidgets.QTreeWidget, 'tree_parameters')
        for i in range(tree.topLevelItemCount()):
            if tree.topLevelItem(i).text(0) == 'Advanced': tree.topLevelItem(i).setExpanded(False)
        controller.dialog.resize(600, 440)
        controller.dialog.show()
        controller.dialog.clearFocus()
        settle()
        save(controller.dialog, 'preview-settings', ['combo_preview_kind', 'edit_thumbnail_variant_name', 'tree_parameters', 'button_run_thumbnail_processing'],
             ['src/MediaArea/ui/new_thumbnails_dialog.ui','src/MediaArea/controllers/new_thumbnails_dialog_controller.py','src/MediaArea/controllers/preview_parameters_panel_controller.py'],
             '24 linked example videos; video-clip preview settings. No processing job submitted.', {'requested_dialog': [600, 440], 'reason': 'Keep output name and codec summary readable; advanced settings collapsed using the real tree control.'})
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
        save(controller.widget, 'figure-settings', ['panel_page_buttons', 'tree_figure_parameters'], ['src/FiguresArea/ui/plot_settings_panel.ui', 'src/FiguresArea/controllers/figure_settings_panel_controller.py'], 'Real figure settings panel for a new journal figure; no saved project.')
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
        for view in ('media-overview', 'embeddings-overview', 'metadata-overview', 'pins-settings', 'figures-overview', 'animation-timeline'):
            renderers[view] = lambda view=view: overview(view)
        for view in dict.fromkeys(views):
            renderers[view]()
    prior = json.loads((output/'capture-manifest.json').read_text()) if (output/'capture-manifest.json').exists() else {}
    refreshed = {item['file'] for item in images}
    retained = [item for item in prior.get('images', []) if item['file'] not in refreshed and item['file'].removesuffix('.png') in VIEWS]
    for item in retained:
        item.setdefault('capture_platform', 'offscreen')
        item.setdefault('render_style', 'Fusion / Arial 16 logical px / light / 2x')
    manifest = {
        'application_version': __version__, 'source_revision': revision, 'qt_version': QtCore.qVersion(),
        'renderer': 'Qt real widgets / Fusion / Arial 16 logical px / light / 2x; capture platform recorded per image',
        'review_stage': 'Documentation capture method approved; local review',
        'isolation': 'Read-only in-memory fixtures, isolated QSettings, no personal projects/preferences; Python socket connections blocked.',
        'capture_scope': 'Real form/controller renders, not native-platform appearance or end-to-end app validation.',
        'fixture_hashes': {f'assets/examples/{name}': hashlib.sha256((ROOT/'assets/examples'/name).read_bytes()).hexdigest()
                           for name in ('linking-vectors.csv', 'linking-metadata.csv', 'discovery-example.csv', 'curtis-botanical-plate-8620.jpg')},
        'images': retained + images,
    }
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
