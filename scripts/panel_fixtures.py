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
                'metadata-overview': metadata, 'pins-settings': pins,
                'figures-overview': figures, 'animation-timeline': figures}
    handlers[view](view, scratch, settle, save)


def mount(host, name, widget):
    from PySide6 import QtWidgets
    from shared.qt.widgets import add_widget_to_container
    add_widget_to_container(host.findChild(QtWidgets.QWidget, name), widget)


def media(view, scratch, settle, save):
    from PySide6 import QtWidgets
    from MediaArea.controllers.main_controller import MediaAreaController
    from MediaArea.controllers.preview_asset_row_controller import PreviewAssetRowController
    from MediaArea.domain import ProcessInputKind, ProcessInputReference, ProcessRecord, ProcessState
    from EmbeddingsArea.domain import MediaSource, MediaSourceKind, MediaContentType, MediaSourceSummary
    controller = MediaAreaController()
    host = controller.widget
    sources = controller._media_sources_panel
    sources._project = NS(paths=NS(metadata_database=Path('/example/projects/Botanical_collection/metadata/metadata.db')))
    sources._can_create_thumbnails = lambda _: True
    sources._column_labels = {'image_path':'Image path'}
    source = MediaSource('images','Plates',Path('/example/media/plates'),MediaSourceKind.DIRECTORY,MediaContentType.IMAGE)
    summary = MediaSourceSummary(source=source,asset_count=72,linked_count=72,unlinked_count=0,missing_count=0,error_count=0,metadata_columns=('image_path',))
    with patch('project.item_repository.ItemRepository.has_items', return_value=True):
        sources._render_summaries([summary])
    previews = controller._thumbnails_panel
    previews._tree.clear()
    item = ProcessInputReference(ProcessInputKind.MEDIA_SOURCE,'images','Plates','image',72)
    record = ProcessRecord('example-previews','thumbnails','Create previews',item,'plates','Plate thumbnails',
                           {'sizes':[32,64,128,256],'resize_mode':'original_aspect','image_quality':85},
                           ProcessState.COMPLETED,100,created_at='2026-01-15T10:00:00',generated_files=72)
    row = PreviewAssetRowController(previews._tree,record)
    row.update(record,cancellable=False)
    host.resize(1040,320);host.show();settle()
    row.item.setExpanded(True);row.sync_expansion();settle()
    try:
        save(host,view,['panel_media_sources_host','panel_thumbnails_host'],
             ['src/MediaArea/ui/'+p+'.ui' for p in ('media_area','media_sources_panel','media_source_row','thumbnails_panel','preview_asset_row')] +
             ['src/MediaArea/controllers/'+p+'.py' for p in ('main_controller','media_sources_panel_controller','media_source_row_controller','thumbnails_panel_controller','preview_asset_row_controller')],
             'One virtual source with 72 linked image files and one completed 72-Item preview set. Real source and preview row binders; no files indexed or previews generated.',
             {'requested_size':[1040,320],'reason':'Real Media parent with equal source/preview columns; expanded card keeps its normal scrollable detail height.'})
    finally: controller.shutdown();host.close()


def embeddings(view, scratch, settle, save):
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
        def active_reduction(self,*_):return None
        def reduction_state(self,*_):return None
        def reduction_card_runs(self):return []
    coordinator=Coordinator()
    catalog=NS(list_installed_models=lambda:[])
    with patch('EmbeddingsArea.controllers.models_panel_controller.EmbeddingCatalogServiceFallback',return_value=catalog):
        models=LocalModelsPanelController(install_coordinator=coordinator)
    model=ModelRowController(models._local_models,'example-model','installed')
    model.set_summary('Example image model','image · 80 MB','Synthetic installed-model entry for orientation; no model package loaded.')
    model.set_installing(None)
    vectors=VectorDataPanelController(coordinator=coordinator)
    vectors._tree.clear()
    card=vectors._create_card('botanical-vectors')
    run=EmbeddingRun('botanical-vectors','Botanical vectors',EmbeddingRunState.COMPLETED,prepared_input_count=72,processed_items=72)
    dataset=EmbeddingDataset(run_id=run.id,name=run.label,dimensions=64,item_count=72)
    records=[{'id':'example-clusters','label':'Botanical groups','state':'completed','method':'kmeans','cluster_count':3,'item_count':72,'parameters':{'n_clusters':3}}]
    card.update(run,dataset,records,'Example image model',lambda:[('Items',72),('Dimensions',64),('Precision','float32'),('Origin','Example image model')])
    vectors._import.setEnabled(True)
    host=load_ui('EmbeddingsArea','ui/embeddings_area.ui')
    mount(host,'panel_local_models',models.widget);mount(host,'panel_vector_data_host',vectors.widget)
    host.resize(1000,430)
    host.findChild(QtWidgets.QSplitter,'splitter_embeddings_main').setSizes([410,590])
    host.show();card.toggle.setChecked(True);card.tabs.setCurrentWidget(card.clusters_tab);settle()
    vectors._resize_card(run.id);settle()
    try:
        assert card.cluster_tree.topLevelItemCount()==1
        save(host,view,['panel_local_models','tabs_run_details','button_add_clustering'],
             ['src/EmbeddingsArea/ui/'+p+'.ui' for p in ('embeddings_area','local_models_panel','model_row','vector_data_panel','embedding_run_row')] +
             ['src/EmbeddingsArea/controllers/'+p+'.py' for p in ('models_panel_controller','model_row_controller','vector_data_panel_controller','vector_data_card_controller')],
             'Synthetic installed image model, completed 72×64 vector set and three-group clustering result. Real row and card controllers, no model installation or calculation.',
             {'requested_size':[1000,430],'reason':'Real Embeddings splitter with sufficient width for expanded Vector Data tabs and the clustering action.'})
    finally: vectors.shutdown();models.shutdown();host.close()


def metadata(view, scratch, settle, save):
    from PySide6 import QtWidgets
    from MetadataArea.controllers.main_controller import MetadataAreaController
    from MetadataArea.domain import MetadataColumn,MetadataRow,MetadataTable,MetadataGroupSet,MetadataGroupSetMode,MetadataGroup,MetadataGroupSetView
    data=list(csv.DictReader((ROOT/'assets/examples/linking-metadata.csv').open()))[:4]
    columns=[MetadataColumn('id','int',display_name='Item ID'),MetadataColumn('catalogue_number',display_name='Catalogue number'),MetadataColumn('title',display_name='Title'),MetadataColumn('year','int',display_name='Year')]
    rows=[MetadataRow(i,dict(row,id=i)) for i,row in enumerate(data,1)]
    service=NS(fetch_rows=lambda **_:rows,list_columns=lambda:columns,count_rows=lambda:4)
    group=MetadataGroupSet('example','Botanical overview',MetadataGroupSetMode.OVERLAPPING)
    groups=[MetadataGroupSetView(group,(MetadataGroup('leaf','example','Leaf studies',3),MetadataGroup('flower','example','Flower studies',2)),4,False)]
    gs=NS(list_panel_group_sets=lambda _:groups,list_nearest_neighbor_groups=lambda:[],list_groups=lambda:[1])
    owner=MetadataAreaController()
    project=NS(paths=NS(metadata_database=Path('/example/projects/Botanical_collection/metadata/metadata.db')))
    owner._project=project
    owner._metadata_service=lambda:service
    owner._columns=columns;owner._row_count=4
    gp=owner._metadata_groups_panel
    gp._service=lambda:gs
    gp.set_project(project);gp._tabs.setCurrentIndex(1);gp._tree.expandAll()
    store=NS(linked_table_ids=lambda:{'catalogue'})
    relationships=NS(can_link=lambda:True)
    with patch('MetadataArea.controllers.tables_panel_controller.list_tables',return_value=[MetadataTable('metadata','Items'),MetadataTable('catalogue','Botanical catalogue')]), \
         patch('MetadataArea.controllers.tables_panel_controller.MetadataTableRepository',return_value=store), \
         patch('MetadataArea.controllers.tables_panel_controller.MetadataRelationshipService',return_value=relationships), \
         patch('MetadataArea.source_repository.MetadataSourceRepository',return_value=NS(sources=lambda:{'catalogue':('/example/data/catalogue.csv','')})):
        owner._tables_panel.refresh()
        owner._render_table()
    host=owner.widget;host.resize(1040,350)
    host.findChild(QtWidgets.QSplitter,'splitter_metadata').setSizes([660,380])
    host.show();settle(lambda:len(owner._table_model._cache)>0)
    owner._table.resizeColumnsToContents();settle()
    try:
        assert owner._table_model.rowCount()==4 and owner._tables_panel.tabs.count()==2
        save(host,view,['tabs_metadata','table_metadata','tabs_metadata_groups'],
             ['src/MetadataArea/ui/'+p+'.ui' for p in ('metadata_area','metadata_table','metadata_groups_panel')] +
             ['src/MetadataArea/controllers/'+p+'.py' for p in ('main_controller','tables_panel_controller','metadata_groups_panel_controller')] +['src/MetadataArea/table_model.py'],
             'Four existing example Items and a linked Botanical catalogue source tab; two overlapping Manual groups. Real paged table model and panel binders with in-memory services; no database read or write.',
             {'requested_size':[1040,350],'reason':'Actual Metadata splitter; source tabs, four Item rows and all three group tabs remain visible.'})
    finally:owner.shutdown();host.close()


def pins(view, scratch, settle, save):
    from PySide6 import QtWidgets
    from shared.qt.ui_loader import load_ui
    from DiscoveryArea.controllers.layers_setting_panel_controller import LayersSettingPanelController
    from DiscoveryArea.controllers.canvas_layers_panel_controller import CanvasLayersPanelController
    settings=LayersSettingPanelController();layers=CanvasLayersPanelController()
    settings._active_thumbnail_variants=[('plates','Plate thumbnails')]
    settings.set_metadata_fields(['catalogue_number','title','year'],labels={'catalogue_number':'Catalogue number','title':'Title','year':'Year'},pin_checked=['title','year'],tooltip_checked=['title'])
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
             'Pin settings for synthetic title/year fields and Plate thumbnails. Real layer settings popover; no project or pin saved.',
             {'reason':'Capture the actual popover body, excluding transparent shadow margins. The connector-width spin box clips its value at the form width with the shared font; enforce its sizeHint minimum and let the parent layout resolve the popup size. Source defect recorded separately.', 'connector_width_before':original_width, 'connector_width_after':spin.width()})
    finally:settings.shutdown();layers.shutdown();host.close()


def figures(view, scratch, settle, save):
    from figure_panel_fixtures import capture_figures
    capture_figures(view,scratch,settle,save)
