"""Workspace orientation fixtures: actual forms/controllers, in-memory example data.

No project is opened or created. Repository-facing adapters return deterministic
records; mutation actions are never invoked. All source paths shown are examples.
"""
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import csv

ROOT = Path(__file__).resolve().parents[1]


def capture_panel(view, scratch, settle, save):
    handlers = {'media-overview': media, 'embeddings-overview': embeddings,
                'metadata-overview': metadata, 'pins-settings': pins, 'canvas-previews': canvas_previews,
                'figures-overview': figures, 'animation-timeline': figures}
    handlers[view](view, scratch, settle, save)


def mount(host, name, widget):
    from PySide6 import QtWidgets
    from shared.qt.widgets import add_widget_to_container
    add_widget_to_container(host.findChild(QtWidgets.QWidget, name), widget)


def media(view, scratch, settle, save):
    from entry_fixtures import rect
    from PySide6 import QtWidgets
    from MediaArea.controllers.main_controller import MediaAreaController
    from MediaArea.controllers.preview_asset_row_controller import PreviewAssetRowController
    from MediaArea.domain import ProcessInputKind, ProcessInputReference, ProcessRecord, ProcessState
    from EmbeddingsArea.domain import MediaSource, MediaSourceKind, MediaContentType, MediaSourceSummary
    controller = MediaAreaController()
    host = controller.widget
    sources = controller._media_sources_panel
    sources._project = NS(paths=NS(metadata_database=Path('/example/projects/MET_Example/metadata/metadata.db')))
    sources._can_create_thumbnails = lambda _: True
    sources._column_labels = {'image_filename':'image_filename'}
    source = MediaSource('images','MET_artworks',Path('/example/media/MET_artworks'),MediaSourceKind.DIRECTORY,MediaContentType.IMAGE)
    summary = MediaSourceSummary(source=source,asset_count=5400,linked_count=5400,unlinked_count=0,missing_count=0,error_count=0,metadata_columns=('image_filename',))
    if view == 'media-unlinked':
        from dataclasses import replace
        summary = replace(summary, linked_count=0, unlinked_count=5400, metadata_columns=())
    with patch('project.item_repository.ItemRepository.has_items', return_value=True):
        sources._render_summaries([summary])
    previews = controller._thumbnails_panel
    previews._tree.clear()
    item = ProcessInputReference(ProcessInputKind.MEDIA_SOURCE,'images','MET_artworks','image',5400)
    record = ProcessRecord('example-previews','thumbnails','Create previews',item,'met','MET thumbnails',
                           {'sizes':[32,64,128,256],'resize_mode':'original_aspect','image_quality':85},
                           ProcessState.COMPLETED,100,created_at='2026-01-15T10:00:00',generated_files=21600)
    row = PreviewAssetRowController(previews._tree,record)
    row.update(record,cancellable=False)
    host.resize(1110,340)
    host.findChild(QtWidgets.QSplitter,'splitter_hz').setSizes([645,455])
    host.show();settle()
    row.item.setExpanded(True);row.sync_expansion();settle()
    try:
        dependencies = (['src/MediaArea/ui/'+p+'.ui' for p in ('media_area','media_sources_panel','media_source_row','thumbnails_panel','preview_asset_row')] +
                        ['src/MediaArea/controllers/'+p+'.py' for p in ('main_controller','media_sources_panel_controller','media_source_row_controller','thumbnails_panel_controller','preview_asset_row_controller')])
        source_row = sources._rows['images']
        if view == 'media-unlinked':
            assert source_row.link.isEnabled() and source_row.link.isVisible()
            area = rect(host,'panel_media_sources_host')
            area.setBottom(rect(host,source_row.widget).bottom()+4)
            return save(host,view,{'button_link':None,'source_row':rect(host,source_row.widget)},dependencies,
                        'Registered MET artwork folder with 5,400 files and zero matches. Items are available for linking.',
                        {'reason':'Detail of the unlinked row within the standard Media parent.'},region=area)
        save(host,view,{'panel_media_sources_host':None,'panel_thumbnails_host':None,
                        'button_import_media_file':None,'button_import_media_folder':None,
                        'source_row':rect(host,source_row.widget),'source_options':rect(host,source_row.options),
                        'button_create_previews':None,'button_toggle_details':None,'button_run_options':None},dependencies,
             'One virtual source with 5,400 linked MET artwork files and one completed 5,400-Item preview set. Real source and preview row binders; no files indexed or previews generated.',
             {'requested_size':[1110,340],'reason':'Real Media parent with 645/455 source/preview split for the complete source name and linked count; expanded card keeps its normal scrollable detail height.'})
    finally: controller.shutdown();host.close()


def embeddings(view, scratch, settle, save):
    from entry_fixtures import rect, tab, vector_menu, vector_details
    from PySide6 import QtCore, QtWidgets
    from shared.qt.ui_loader import load_ui
    from EmbeddingsArea.controllers.models_panel_controller import LocalModelsPanelController
    from EmbeddingsArea.controllers.model_row_controller import ModelRowController
    from EmbeddingsArea.controllers.vector_data_panel_controller import VectorDataPanelController
    from EmbeddingsArea.domain import EmbeddingRun, EmbeddingRunState, EmbeddingDataset
    class Coordinator(QtCore.QObject):
        changed=QtCore.Signal();progress=QtCore.Signal(str,str,int,str);output_ready=QtCore.Signal(str)
        reduction_started=QtCore.Signal(str);reduction_memory_warning=QtCore.Signal(str);groups_changed=QtCore.Signal()
        progress_changed=QtCore.Signal(str)
        def pending_installs(self): return []
        def state(self,*_):return None
        def states(self):return []
        def reduction_source_busy(self,*_):return False
        def active_reduction(self,*_):return None
        def reduction_state(self,*_):return None
        def reduction_card_runs(self):return []
    coordinator=Coordinator()
    catalog=NS(list_installed_models=lambda:[])
    with patch('EmbeddingsArea.controllers.models_panel_controller.EmbeddingCatalogServiceFallback',return_value=catalog):
        models=LocalModelsPanelController(install_coordinator=coordinator)
    model=ModelRowController(models._local_models,'example-model','installed')
    model.set_summary('DINO_ViTS16_IN1k','image','Example model row for orientation. No model package loaded.')
    model.set_installing(None)
    vectors=VectorDataPanelController(coordinator=coordinator)
    vectors._tree.clear()
    card=vectors._create_card('met-vectors')
    run=EmbeddingRun('met-vectors','DINO_ViTS16_IN1k Embeddings',EmbeddingRunState.COMPLETED,selected_model_id='DINO_ViTS16_IN1k',prepared_input_count=5400,processed_items=5400)
    dataset=EmbeddingDataset(run_id=run.id,name=run.label,dimensions=384,item_count=5400)
    records=[{'id':'example-clusters','label':'k-means_DINO_ViTS16_IN1k-Embeddings','state':'completed','method':'kmeans','cluster_count':8,'item_count':5400,'parameters':{'n_clusters':8}}]
    card.update(run,dataset,records,'DINO_ViTS16_IN1k',lambda:vector_details(scratch, run, dataset))
    vectors._import.setEnabled(True)
    host=load_ui('EmbeddingsArea','ui/embeddings_area.ui')
    mount(host,'panel_local_models',models.widget);mount(host,'panel_vector_data_host',vectors.widget)
    host.resize(1100,430)
    host.findChild(QtWidgets.QSplitter,'splitter_embeddings_main').setSizes([346,744])
    host.show();card.toggle.setChecked(True);card.tabs.setCurrentWidget(card.clusters_tab);settle()
    vectors._resize_card(run.id);settle()
    try:
        assert card.cluster_tree.topLevelItemCount()==1
        deps = (['src/EmbeddingsArea/ui/'+p+'.ui' for p in ('embeddings_area','local_models_panel','model_row','vector_data_panel','embedding_run_row')] +
                ['src/EmbeddingsArea/controllers/'+p+'.py' for p in ('models_panel_controller','model_row_controller','vector_data_panel_controller','vector_data_card_controller')])
        if view == 'vector-actions':
            return vector_menu(host, vectors, card, run, dataset, deps, settle, save)
        if view == 'vector-info':
            card.tabs.setCurrentWidget(card.info_tab)
            settle(lambda:card.info.topLevelItemCount()>=5)
            vectors._resize_card(run.id);settle()
            targets = {'info_tab':tab(host,card.tabs,card.tabs.indexOf(card.info_tab))}
            for index, name in ((3,'vectors'),(4,'dimensions')):
                row=card.info.topLevelItem(index)
                assert row.text(0).rstrip(':').lower()==name
                targets[name]=rect(host,card.info.viewport(),card.info.visualItemRect(row))
            area=rect(host,card.widget)
            area.setBottom(targets['dimensions'].bottom()+2)
            return save(host,view,targets,deps+['src/EmbeddingsArea/reporting.py','src/EmbeddingsArea/runtime/readers.py'],
                        'Completed MET vector card. Real Info row formatter, dataset summary and 5,400 × 384 values.',
                        {'reason':'Show the beginning of Info through Dimensions.'},region=area)
        save(host,view,{'panel_local_models':None,'tabs_run_details':None,'button_add_clustering':None,
                        'button_browse_model_zoo':None,'button_run':None,'button_import_embeddings':None,
                        'model_row':rect(host,model.widget),'vector_card':rect(host,card.widget),
                        'clusters_tab':tab(host,card.tabs,card.tabs.indexOf(card.clusters_tab)),
                        'button_toggle_details':None,'button_run_options':None},deps,
             'Illustrative installed-model row, MET Example 5,400×384 vector set and eight-group k-means result. Real row and card controllers, no model installation or calculation.',
             {'requested_size':[1100,430],'reason':'Real Embeddings splitter with 346/744 panel sizes to keep the MET cluster name and result visible.'})
    finally: vectors.shutdown();models.shutdown();host.close()


def metadata(view, scratch, settle, save):
    from entry_fixtures import metadata_detail, tab
    from PySide6 import QtWidgets
    from MetadataArea.controllers.main_controller import MetadataAreaController
    from MetadataArea.domain import MetadataColumn,MetadataRow,MetadataTable,MetadataGroupSet,MetadataGroupSetMode,MetadataGroup,MetadataGroupSetView
    with (ROOT/'assets/examples/linking-metadata.csv').open(encoding='utf-8') as stream:
        data = list(csv.DictReader(stream))
    with (ROOT/'assets/examples/discovery-example.csv').open() as stream:
        item_ids = {r['object_id']:int(r['item_id']) for r in csv.DictReader(stream)}
    columns=[MetadataColumn('id','int',display_name='Item ID'),MetadataColumn('object_id',display_name='object_id'),MetadataColumn('title',display_name='Title'),MetadataColumn('year','int',display_name='Year')]
    rows=[MetadataRow(item_ids[r['object_id']],dict(r,id=item_ids[r['object_id']])) for r in data]
    if view != 'metadata-overview':
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(scratch/'met-data/metadata/metadata.db')) as db:
            db.row_factory = sqlite3.Row
            rows = [MetadataRow(r['id'],dict(r)) for r in db.execute(
                'SELECT id,object_id,title,year FROM table_29e67080cca147159ba5a6d66316ce55 ORDER BY id')]
    service=NS(fetch_rows=lambda offset,limit,**_:rows[offset:offset+limit],list_columns=lambda:columns,count_rows=lambda:len(rows))
    group=MetadataGroupSet('example','DINO_ViTS16_IN1k t-SNE',MetadataGroupSetMode.OVERLAPPING)
    groups=[MetadataGroupSetView(group,(MetadataGroup('shortlist','example','Shortlist',3),MetadataGroup('figure','example','Figure 1',2)),4,False)]
    gs=NS(list_panel_group_sets=lambda _:groups,list_nearest_neighbor_groups=lambda:[],list_groups=lambda:[1])
    owner=MetadataAreaController()
    project=NS(paths=NS(metadata_database=Path('/example/projects/MET_Example/metadata/metadata.db')))
    owner._project=project
    owner._metadata_service=lambda:service
    owner._columns=columns;owner._row_count=len(rows)
    gp=owner._metadata_groups_panel
    gp._service=lambda:gs
    gp.set_project(project);gp._tabs.setCurrentIndex(1);gp._tree.expandAll()
    if view != 'metadata-overview':
        owner._table_id='catalogue'
        columns[0]=MetadataColumn('id','int',display_name='ID')
    store=NS(database=project.paths.metadata_database,
             linked_table_ids=lambda:set() if view=='metadata-source' else {'catalogue'})
    relationships=NS(can_link=lambda:True,can_unlink=lambda _:True)
    with patch('MetadataArea.controllers.tables_panel_controller.list_tables',return_value=[MetadataTable('metadata','Items'),MetadataTable('catalogue','MET_metadata.json')]), \
         patch('MetadataArea.controllers.tables_panel_controller.MetadataTableRepository',return_value=store), \
         patch('MetadataArea.controllers.tables_panel_controller.MetadataRelationshipService',return_value=relationships), \
         patch('MetadataArea.source_repository.MetadataSourceRepository',return_value=NS(sources=lambda:{'catalogue':('/example/data/MET_metadata.json','')})):
        owner._tables_panel.refresh()
        owner._render_table()
    host=owner.widget;host.resize(1040,350)
    host.findChild(QtWidgets.QSplitter,'splitter_metadata').setSizes([660,380])
    host.show();settle(lambda:len(owner._table_model._cache)>0)
    owner._table.resizeColumnsToContents();settle()
    try:
        assert owner._table_model.rowCount()==5400 and owner._tables_panel.tabs.count()==2
        deps = (['src/MetadataArea/ui/'+p+'.ui' for p in ('metadata_area','metadata_table','metadata_groups_panel')] +
                ['src/MetadataArea/controllers/'+p+'.py' for p in ('main_controller','tables_panel_controller','metadata_groups_panel_controller')] +['src/MetadataArea/table_model.py'])
        if view != 'metadata-overview':
            with patch('MetadataArea.controllers.tables_panel_controller.MetadataTableRepository',return_value=store), \
                 patch('MetadataArea.controllers.tables_panel_controller.MetadataRelationshipService',return_value=relationships):
                return metadata_detail(view, owner, deps, settle, save)
        save(host,view,{'tabs_metadata':None,'table_metadata':None,'tabs_metadata_groups':None,
                        'button_import_metadata':None,'button_group_options':None,
                        'group_tabs':tab(host,gp._tabs,0).united(tab(host,gp._tabs,2))},deps,
             '5,400 MET_Example Items with their actual IDs and linked MET_metadata.json tab. Two illustrative Manual groups. Real paged table model and panel binders with in-memory services; no database read or write.',
             {'requested_size':[1040,350],'reason':'Actual Metadata splitter; source tabs, the first Item rows and all three group tabs remain visible.'})
    finally:owner.shutdown();host.close()


def pins(view, scratch, settle, save):
    from PySide6 import QtWidgets
    from shared.qt.ui_loader import load_ui
    from DiscoveryArea.controllers.layers_setting_panel_controller import LayersSettingPanelController
    from DiscoveryArea.controllers.canvas_layers_panel_controller import CanvasLayersPanelController
    settings=LayersSettingPanelController();layers=CanvasLayersPanelController()
    settings._active_thumbnail_variants=[('met','MET thumbnails')]
    settings.set_metadata_fields(['object_id','title','year'],labels={'object_id':'object_id','title':'Title','year':'Year'},pin_checked=['title','year'],tooltip_checked=['title'])
    host=load_ui('DiscoveryArea','ui/discovery_area.ui')
    mount(host,'panel_canvas_layers_host',layers.widget)
    # Use the same settings container as the application's layer popover.
    panel=settings.layer_settings_view('pins')
    layers.set_layer_settings_view_provider(settings.layer_settings_view)
    host.resize(1000,740);host.show();settle()
    layers._open_layer_settings('pins')
    settle()
    spin=panel.findChild(QtWidgets.QDoubleSpinBox,'spin_connector_width')
    original_width=spin.width()
    spin.setMinimumWidth(spin.sizeHint().width())
    panel.adjustSize();settle()
    frame=panel.findChild(QtWidgets.QFrame,'frame_layer_settings')
    try:
        save(frame,view,['list_pin_selected_metadata_fields','panel_pin_box_controls','panel_pin_connector_controls'],
             ['src/DiscoveryArea/ui/pins_settings.ui','src/DiscoveryArea/ui/canvas_layers.ui','src/DiscoveryArea/controllers/layers_setting_panel_controller.py','src/DiscoveryArea/controllers/canvas_layers_panel_controller.py','src/DiscoveryArea/domain.py'],
             'Pin settings for MET title/year fields and MET thumbnails. Real layer settings popover; no project or pin saved.',
             {'reason':'Capture the actual popover body, excluding transparent shadow margins. The connector-width spin box clips its value at the form width with the shared font; enforce its sizeHint minimum and let the parent layout resolve the popup size. Source defect recorded separately.', 'connector_width_before':original_width, 'connector_width_after':spin.width()})
    finally:settings.shutdown();layers.shutdown();host.close()


def figures(view, scratch, settle, save):
    from figure_panel_fixtures import capture_figures
    capture_figures(view,scratch,settle,save)

def canvas_previews(view, scratch, settle, save):
    from PySide6 import QtWidgets
    from shared.qt.ui_loader import load_ui
    from DiscoveryArea.controllers.layers_setting_panel_controller import LayersSettingPanelController
    from DiscoveryArea.controllers.canvas_layers_panel_controller import CanvasLayersPanelController
    from DiscoveryArea.thumbnail_config import automatic_thumbnail_limit_for_size
    from DiscoveryArea.thumbnails.repository import ThumbnailVariant

    settings = LayersSettingPanelController()
    layers = CanvasLayersPanelController()
    host = load_ui('DiscoveryArea', 'ui/discovery_area.ui')
    try:
        mount(host, 'panel_canvas_layers_host', layers.widget)
        layers.set_layer_settings_view_provider(settings.layer_settings_view)
        toggle = layers.widget.findChild(QtWidgets.QCheckBox, 'checkbox_show_thumbnails')
        toggle.toggled.connect(settings.set_previews_enabled)
        # Values from the pinned MET_Example thumbnail index, with an isolated source path.
        variant = ThumbnailVariant('met', 'MET_artworks (thumbs)', '/example/projects/MET_Example/media/media_sources/met_images',
                                   'metadata_row_id', (32, 64, 128, 256), '2026-12-03T10:10:43', generated_files=5400)
        settings.set_render_options([variant])
        settings.set_thumbnail_size_px(64)
        settings.set_thumbnail_limit(automatic_thumbnail_limit_for_size(64), automatic=True)
        host.resize(1000, 740)
        host.show()
        settle()
        toggle.click()
        layers._open_layer_settings('previews')
        settle()
        assert toggle.isChecked() and settings._render_combo.currentText() == variant.label
        assert settings._button_auto_density.isChecked()
        frame = settings.layer_settings_view('previews').findChild(QtWidgets.QFrame, 'frame_layer_settings')
        save(frame, view, ['combo_render_options', 'slider_preview_thumbnail_size',
                           'slider_preview_thumbnail_density', 'button_auto_density'],
             ['src/DiscoveryArea/ui/' + f for f in ('discovery_area.ui', 'canvas_layers.ui', 'previews_settings.ui')]
             + ['src/DiscoveryArea/controllers/' + f for f in ('layers_setting_panel_controller.py',
                'canvas_layers_panel_controller.py', 'main_controller.py')]
             + ['src/DiscoveryArea/thumbnail_config.py', 'src/DiscoveryArea/thumbnails/repository.py',
                'src/project/resources/starter-collection.json'],
             'Previews checked with MET_artworks (thumbs), 64 px and automatic density. Settings only. No canvas captured.',
             {'reason': 'Actual layer popup in the Discovery parent layout, excluding the shadow.', 'parent': [1000, 740]})
    finally:
        settings.shutdown()
        layers.shutdown()
        host.close()
