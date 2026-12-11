"""Focused introductions to controls in the release UI, with no live projects or actions."""
import csv
import io
import json
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from zipfile import ZipFile

from PySide6 import QtCore, QtGui, QtWidgets

ROOT = Path(__file__).resolve().parents[1]


def rect(host, child, part=None):
    """Measure after parent layout, including sub-controls such as a single tab."""
    if isinstance(child, str):
        child = host.findChild(QtWidgets.QWidget, child)
    if not child or not child.isVisibleTo(host):
        raise ValueError('Missing or hidden control')
    part = part or child.rect()
    return QtCore.QRect(child.mapTo(host, part.topLeft()), part.size())


def tab(host, tabs, index):
    bar = tabs.tabBar()
    return rect(host, bar, bar.tabRect(index))


def capture_menu(host, view, menu, anchor, actions, dependencies, state, settle, save,
                 *, context=None, position=None, padding=8):
    """Open the real QMenu and capture it with its owner, without invoking any action."""
    box = rect(host, anchor) if isinstance(anchor, str) else anchor
    menu.ensurePolished()
    menu.adjustSize()
    size = menu.sizeHint()
    # The virtual offscreen desktop can be smaller than the fixture. Keep the
    # real popup beside its trigger within the host, independent of that desktop.
    pos = position or QtCore.QPoint(box.x(), box.bottom()+2)
    x = min(pos.x(), host.width()-size.width()-6)
    y = min(pos.y(), host.height()-size.height()-6)
    menu.move(host.mapToGlobal(QtCore.QPoint(x, y)))
    menu.show()
    try:
        settle()
        origin = host.mapFromGlobal(menu.pos())
        popup = QtCore.QRect(origin, menu.size())
        bounds = popup.united(context or box).adjusted(-padding, -padding, padding, padding)
        targets = {'trigger':box}
        for name, label in actions.items():
            action, = [a for a in menu.actions() if a.text().replace('&&','&') == label]
            if not action.isEnabled():
                raise RuntimeError(f'{label} is unavailable')
            targets[name] = menu.actionGeometry(action).translated(origin)
        save(host, view, targets, dependencies, state,
             {'reason':'Crop around the real control and its owned menu. The offscreen popup is positioned within the parent to avoid virtual screen clipping.',
              'popup_rect':list(popup.getRect())}, popups=(menu,), region=bounds.intersected(host.rect()))
    finally:
        menu.close()


def shell(view, settle, save):
    from shared.qt.ui_loader import load_ui
    from MainWindow.controllers.project_panel_controller import ProjectPanelController
    from MainWindow.controllers.help_panel_controller import HelpPanelController
    from project.domain import Project
    window = load_ui('MainWindow', 'ui/main_window.ui')
    def unused(*_):
        raise AssertionError('Fixture must never invoke a menu action')
    project = ProjectPanelController(window, switch=unused, rename=unused, export=unused,
                                     delete=unused, methods=unused)
    project.set_project(Project('MET_Example', Path('/example/projects/MET_Example'), 1))
    help_panel = HelpPanelController(window, open_settings=unused)
    help_panel.tour_action.setEnabled(True)
    window.findChild(QtWidgets.QPushButton,'button_retry_project_save').hide()
    window.resize(1010,400)
    window.show()
    try:
        settle()
        is_project = view == 'project-menu'
        name = 'project_label' if is_project else 'button_settings'
        button = window.findChild(QtWidgets.QPushButton, name)
        actions = {'bundle':'Export Bundle…','methods':'Methods & Citations…'} if is_project else {
            'settings':'Settings…', 'diagnostics':'Diagnostics…'}
        deps = ['src/MainWindow/ui/main_window.ui', 'src/MainWindow/controllers/project_panel_controller.py',
                'src/MainWindow/controllers/help_panel_controller.py']
        context = rect(window,'panel_main_navigation') if is_project else rect(window,'project_label').united(rect(window,button))
        capture_menu(window, view, button.menu(), name, actions, deps,
                     'Example project label and real application menus. No project opened or actions invoked.',
                     settle, save, context=context)
    finally:
        project.shutdown()
        window.close()


def figure_choices(settle, save):
    from FiguresArea.controllers.main_controller import FiguresAreaController
    owner = FiguresAreaController()
    host = owner.widget
    host.resize(880,320)
    host.findChild(QtWidgets.QSplitter, 'splitter_figures_canvas').setSizes([540,330])
    host.show()
    try:
        settle()
        tabs = host.findChild(QtWidgets.QTabWidget, 'tabs_figures')
        group = rect(host,'group_new_figure')
        plus = tab(host,tabs,tabs.currentIndex())
        assert tabs.tabText(tabs.currentIndex()) == '+'
        choices = {'new_tab':plus, 'button_create_journal_plot':None,
                   'button_create_presentation_plot':None, 'button_create_animation_plot':None}
        save(host, 'new-figure', choices,
             ['src/FiguresArea/ui/figures_area.ui','src/FiguresArea/controllers/main_controller.py'],
             'The real figure-type chooser on the new figure tab. No project or figure created.',
             {'reason':'Include the plus tab and all three choices in their parent layout.'},
             region=plus.united(group).adjusted(-4,-4,4,4).intersected(host.rect()))
    finally:
        owner.shutdown()
        host.close()


def capture_entry(view, scratch, settle, save, archive):
    from panel_fixtures import embeddings, media, metadata
    from figure_panel_fixtures import capture_figures
    if view in ('project-menu','eidora-menu'):
        return shell(view, settle, save)
    if view == 'new-figure':
        return figure_choices(settle, save)
    if view == 'neighbor-search':
        return neighbors(archive, scratch, settle, save)
    if view == 'comparison-layout':
        return capture_figures(view, scratch, settle, save)
    panel = {'media':media, 'metadata':metadata, 'vector':embeddings}[view.split('-')[0]]
    panel(view, scratch, settle, save)


def vector_details(scratch, run, dataset):
    from EmbeddingsArea.reporting import vector_info_rows
    from EmbeddingsArea.runtime.readers import load_embedding_summary
    artifact, = (scratch/'met-data/embeddings').glob('*.npz')
    return vector_info_rows(run, dataset, load_embedding_summary(artifact), ['MET_artworks'],
                            'DINO_ViTS16_IN1k', ())


def vector_menu(host, vectors, card, run, dataset, deps, settle, save):
    vectors.set_session(NS(runs=NS(require_run=lambda _:run, inspect_run_checkpoint=lambda _:{}),
                           datasets=NS(list_datasets=lambda:[dataset])))
    card.toggle.setChecked(False)
    settle()
    def opened(menu, position):
        capture_menu(host, 'vector-actions', menu, 'button_run_options',
                     {'export':'Export Data…', 'reduce':'Reduce Dimensions…'}, deps,
                     'Real vector actions for the completed MET model run. No command selected.',
                     settle, save, context=rect(host,card.widget), position=host.mapFromGlobal(position))
    with menu_handler(opened):
        vectors._run_menu(run.id,card.options)


def menu_handler(opened):
    """Let the controller populate its QMenu, but never enter a blocking action loop."""
    class FixtureMenu(QtWidgets.QMenu):
        def exec(self, position):
            opened(self, position)
            return None
    return patch.object(QtWidgets,'QMenu',FixtureMenu)


def metadata_detail(view, owner, deps, settle, save):
    host = owner.widget
    panel = owner._tables_panel
    table = owner._table
    tabs = panel.tabs
    source = tab(host,tabs,1)
    assert tabs.currentIndex() == 1 and panel.link_button.isEnabled()
    header = rect(host,'button_import_metadata').united(rect(host,'button_link_tables')).united(source)
    header.setLeft(rect(host,tabs).left())
    header.setTop(0)
    state = '5,400 public MET catalogue records, source tab selected. No edits or file output.'
    if view == 'metadata-source':
        header.setBottom(rect(host,table.viewport()).top()+table.rowHeight(0)*2)
        return save(host,view,{'source':source,'button_link_tables':None},deps,state,
                    {'reason':'Show the unlinked source above the first records with Link enabled.'},
                    region=header.adjusted(0,0,4,0))
    records = view == 'metadata-record-menu'
    if records:
        selection = QtCore.QItemSelection(table.model().index(0,0),table.model().index(1,0))
        flags = QtCore.QItemSelectionModel.SelectionFlag
        table.selectionModel().select(selection, flags.ClearAndSelect | flags.Rows)
        settle()
        assert len(table.selectionModel().selectedRows()) == 2
        start = rect(host,table.viewport(),table.visualRect(table.model().index(0,1)))
        start.setBottom(start.bottom()+table.rowHeight(1))
        actions = {'set_value':'Set Value…','assign':'Assign Source…'}
    else:
        start = source
        actions = {'export':'Export Table…','unlink':'Unlink','rename':'Rename Table…'}
    def opened(menu, position):
        capture_menu(host,view,menu,start,actions,deps,state,settle,save,
                     context=header,position=QtCore.QPoint(start.right()+8,start.bottom()+1))
    with menu_handler(opened):
        if records:
            panel._record_menu(table.visualRect(table.model().index(1,1)).center())
        else:
            panel._tab_menu(tabs.tabBar().tabRect(1).center())



def neighbors(archive, scratch, settle, save):
    """Run the release search over all pinned vectors and serve only MET artwork."""
    import numpy as np
    from DiscoveryArea.controllers.selection_actions_dialog_controller import (
        SelectionActionsDialogController, SelectionActionsDialogData)
    from DiscoveryArea.nearest_neighbors import build_neighbor_index, search_neighbors
    from DiscoveryArea.thumbnails.service import DecodedThumbnail

    with (ROOT/'assets/examples/discovery-example.csv').open() as stream:
        names = {int(row['item_id']):row['object_id']+'.webp' for row in csv.DictReader(stream)}
    identities = {v:k for k,v in names.items()}
    artifact, = (scratch/'met-data/embeddings').glob('*.npz')
    with np.load(artifact, allow_pickle=False) as data:
        ids = np.array([identities[str(f)] for f in data['filenames']])
        assert len(set(ids)) == 5400 and data['embeddings'].shape == (5400,384)
        index = build_neighbor_index(data['embeddings'], ids)
    controller = SelectionActionsDialogController()
    failures = []
    def query(request):
        result = search_neighbors(index, request)
        assert result.metric == 'cosine' and len(result.matches)==5399
        first = result.matches[0]
        assert names[first.metadata_id]=='437046.webp' and abs(first.score-0.611)<0.001
        QtCore.QTimer.singleShot(0, lambda:controller.apply_neighbor_result(1,result))
        return 1

    def request_image(target, metadata_id, variant_id, target_px, *_):
        raw = bundle.read('MET_Example/media/media_sources/met_images/'+names[metadata_id])
        image = QtGui.QImage.fromData(raw).convertToFormat(QtGui.QImage.Format.Format_RGBA8888)
        if image.isNull():
            raise ValueError('Missing MET artwork')
        payload = DecodedThumbnail(metadata_id,target_px,image.width(),image.height(),bytes(image.bits()),variant_id)
        QtCore.QTimer.singleShot(0,lambda:controller.apply_thumbnail(payload))

    def shown():
        dialog = controller._dialog
        try:
            dialog.resize(735,560)
            dialog.findChild(QtWidgets.QCheckBox,'checkbox_neighbors_visible_only').setChecked(False)
            dialog.findChild(QtWidgets.QAbstractButton,'button_nearest_neighbors_page').click()
            settle(lambda:controller._neighbor_results is not None and len(controller._neighbor_cards)>0
                   and not controller._pending, timeout=15)
            dialog.findChild(QtWidgets.QSpinBox,'spin_save_topk').setValue(1)
            settle(lambda:not controller._pending)
            selector = dialog.findChild(QtWidgets.QComboBox,'combo_embeddings')
            assert selector.width() >= selector.fontMetrics().horizontalAdvance(selector.currentText()) + 30
            assert dialog.findChild(QtWidgets.QPushButton,'button_save_nn_group').isEnabled()
            save(dialog,'neighbor-search',['button_nearest_neighbors_page','combo_embeddings',
                 'checkbox_neighbors_visible_only','button_save_nn_group','spin_save_topk'],
                 ['src/DiscoveryArea/ui/selection_actions_dialog.ui',
                  'src/DiscoveryArea/controllers/selection_actions_dialog_controller.py',
                  'src/DiscoveryArea/nearest_neighbors.py','src/DiscoveryArea/thumbnails/service.py',
                  'src/project/resources/starter-collection.json'],
                 'Cosine search for Carmencita against 5,399 other MET_Example Items. The first match is object 437046. Real artwork and 384-dimensional vectors from the pinned archive. No group saved.',
                 {'reason':'Keep the full vector name and metric readable at the dialog’s minimum height.',
                  'archive_sha256':json.loads((ROOT/'scripts/fixtures/met-example.json').read_text())['archive_sha256'],
                  'requested_size':[735,560]})
        except Exception as exc:
            failures.append(exc)
        finally:
            dialog.reject()

    data=SelectionActionsDialogData(metadata_id=80, metadata_rows=(('title','Carmencita'),),
         thumbnail_options=(('example-thumbs','MET thumbnails'),),
         neighbor_thumbnail_variant_id='example-thumbs', neighbor_visible_ids=tuple(names),
         neighbor_embedding_options=(('example-vectors','DINO_ViTS16_IN1k Embeddings',5400),),
         neighbor_default_embedding_id='example-vectors')
    with ZipFile(archive) as bundle:
        controller.exec(data, request_thumbnail=request_image, request_neighbors=query,
                        save_neighbor_group=lambda *_:False, dialog_shown=shown)
    if failures:
        raise failures[0]
