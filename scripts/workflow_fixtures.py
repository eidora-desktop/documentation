"""Read-only workflow views through EIDORA's actual dialogs."""
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def capture_workflow(view, scratch, settle, save):
    with patch('shared.paths.application_data_root', return_value=scratch/'application-data'):
        if view == 'vector-import': return capture_import(scratch, settle, save)
        if view == 'item-details': return capture_item(settle, save)
        raise ValueError(view)


def capture_import(scratch, settle, save):
    from PySide6 import QtCore
    from EmbeddingsArea.controllers.embedding_import_dialog_controller import EmbeddingImportDialogController
    from EmbeddingsArea.exchange.service import EmbeddingExchangeService

    from MetadataArea.repository import MetadataRepository
    items = MetadataRepository(scratch / 'met-data/metadata/metadata.db')
    assert items.count_rows() == 5400 and [c.name for c in items.list_columns()] == ['id']
    exchange = EmbeddingExchangeService(SimpleNamespace(paths=SimpleNamespace(embeddings=scratch/'vectors')),
                                       SimpleNamespace(validate_run_label=lambda value: value), items)
    # Read the actual downloadable CSV; only staging files go into the temporary directory.
    path = ROOT/'assets/examples/linking-vectors.csv'
    probe = exchange.probe_import(path)
    inspection = exchange.prepare_import(probe, replace(probe.default_interpretation, identifier_key='object_id'))
    plan = exchange.preview_import_links(inspection)
    assert (inspection.row_count, inspection.dimensions, plan.matched_count, plan.unmatched_count)==(4,384,0,4)
    controller = EmbeddingImportDialogController(SimpleNamespace(exchange=exchange), Path('/example/data/linking-vectors.csv'))
    try:
        controller.probe, controller.inspection, controller.plan = probe, inspection, plan
        controller._populate_options(probe)
        with QtCore.QSignalBlocker(controller.identifier_combo):
            controller.identifier_combo.setCurrentIndex(controller.identifier_combo.findData('object_id'))
        controller.file_label.setText('linking-vectors.csv')
        controller.file_label.setToolTip('/example/data/linking-vectors.csv')
        controller.name_edit.setText('MET | DINO preview')
        controller._update_source_summary(inspection)
        controller.linking_label.setText(plan.message)
        controller.linking_label.show()
        controller._populate_preview(plan)
        controller.options_button.setChecked(True)
        controller._validate_name()
        controller.dialog.resize(640,520)
        controller.dialog.show(); settle()
        controller.name_edit.clearFocus()
        assert controller.apply_button.isEnabled() and controller.preview_model.rowCount()==4
        # The app sizes the sample column to the full vector excerpt. Use the
        # resizable header so the Item status stays visible for all four rows.
        table = controller.preview_table
        initial_width = table.columnWidth(2)
        status_width = max(table.columnWidth(3), table.horizontalHeader().defaultSectionSize())
        available = table.viewport().width() - table.columnWidth(0) - table.columnWidth(1) - status_width - 4
        table.setColumnWidth(2, min(initial_width, available))
        settle()
        last = controller.preview_table.visualRect(controller.preview_model.index(3,3))
        assert controller.preview_table.viewport().rect().contains(last), 'Import preview clipped'
        save(controller.dialog, 'vector-import', ['combo_vector_source','combo_identifier_source','table_import_embedding_preview'],
             ['src/EmbeddingsArea/ui/embedding_import_dialog.ui','src/EmbeddingsArea/controllers/embedding_import_dialog_controller.py','src/EmbeddingsArea/exchange/service.py','src/EmbeddingsArea/exchange/importer.py','src/MetadataArea/repository.py'],
             'Actual probe, preparation and Item-match preview of linking-vectors.csv against the 5,400 MET_Example Items. The catalogue owns object_id, so the importer proposes four new Items. Preview cancelled.',
             {'requested_size':[640,520], 'sample_column_before':initial_width,
              'sample_column_after':table.columnWidth(2),
              'reason':'Narrow the resizable Embedding sample column to show Item status. Qt elides the long float excerpt. All four rows and matching totals remain visible.'})
    finally:
        controller.timer.stop();controller.executor.shutdown(wait=True,cancel_futures=True)
        for signal, callback in reversed(controller.connections): signal.disconnect(callback)
        controller.dialog.removeEventFilter(controller)
        controller.dialog.close();exchange.cleanup_import(inspection)


def capture_item(settle, save):
    from PySide6 import QtCore, QtGui, QtWidgets
    from DiscoveryArea.controllers.selection_actions_dialog_controller import SelectionActionsDialogController, SelectionActionsDialogData
    from DiscoveryArea.thumbnails.service import DecodedThumbnail
    controller = SelectionActionsDialogController()
    media = QtGui.QImage(str(ROOT/'assets/examples/10465.webp'))
    assert not media.isNull(), 'Could not load the MET artwork'
    media = media.convertToFormat(QtGui.QImage.Format.Format_RGBA8888)
    failures=[]
    def request(target, metadata_id, variant_id, target_px, *_):
        payload=DecodedThumbnail(metadata_id,target_px,media.width(),media.height(),bytes(media.bits()),variant_id)
        QtCore.QTimer.singleShot(0,lambda: controller.apply_thumbnail(payload))
    def shown():
        try:
            dialog=controller._dialog
            dialog.resize(640,610)
            settle(lambda: not controller._pending and not controller._metadata_label.pixmap().isNull())
            tree=dialog.findChild(QtWidgets.QTreeWidget,'tree_metadata_excerpt')
            assert tree.topLevelItemCount()==6
            save(dialog,'item-details',['label_metadata_thumbnail','tree_metadata_excerpt','button_pin_menu'],
                 ['src/DiscoveryArea/ui/selection_actions_dialog.ui','src/DiscoveryArea/controllers/selection_actions_dialog_controller.py','src/DiscoveryArea/controllers/text_preview_panel_controller.py','src/DiscoveryArea/thumbnails/service.py'],
                 'MET Example Item 80, object 10465, Carmencita by William Merritt Chase (1890). Source: The Metropolitan Museum of Art, Open Access. Image delivered through the real thumbnail callback; virtual example original path. No personal media, file browser or pin/group write used.',
                 {'requested_size':[640,610], 'reason':'Keep the MET artwork and metadata readable in one real dialog.', 'fixture_image':'assets/examples/10465.webp'})
        except Exception as exc: failures.append(exc)
        finally: controller._dialog.reject()
    data=SelectionActionsDialogData(metadata_id=80,
         metadata_rows=(('object_id','10465'),('title','Carmencita'),('artist','William Merritt Chase'),('medium','Painting'),('date','1890'),('image_filename','10465.webp')),
         thumbnail_options=(), source_file_path='/example/media/MET_artworks/10465.webp', source_content_type='image',
         neighbor_embedding_options=(('example-vectors','DINO_ViTS16_IN1k Embeddings',5400),),neighbor_default_embedding_id='example-vectors')
    controller.exec(data, request_thumbnail=request, dialog_shown=shown, set_pin_scope=lambda _: True)
    if failures: raise failures[0]
