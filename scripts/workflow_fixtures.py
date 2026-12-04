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

    class EmptyItems:
        table_id = 'metadata'
        database_path = ':memory:'
        def is_initialized(self): return False
        def count_rows(self): return 0
        def revision(self): return 0
        def list_columns(self): return []

    exchange = EmbeddingExchangeService(SimpleNamespace(paths=SimpleNamespace(embeddings=scratch/'vectors')),
                                       SimpleNamespace(validate_run_label=lambda value: value), EmptyItems())
    # Read the actual downloadable CSV; only staging files go into the temporary directory.
    path = ROOT/'assets/examples/linking-vectors.csv'
    probe = exchange.probe_import(path)
    inspection = exchange.prepare_import(probe, replace(probe.default_interpretation, identifier_key='catalogue_number'))
    plan = exchange.preview_import_links(inspection)
    assert (inspection.row_count, inspection.dimensions, plan.matched_count, plan.unmatched_count)==(4,3,0,4)
    controller = EmbeddingImportDialogController(SimpleNamespace(exchange=exchange), Path('/example/data/linking-vectors.csv'))
    try:
        controller.probe, controller.inspection, controller.plan = probe, inspection, plan
        controller._populate_options(probe)
        with QtCore.QSignalBlocker(controller.identifier_combo):
            controller.identifier_combo.setCurrentIndex(controller.identifier_combo.findData('catalogue_number'))
        controller.file_label.setText('linking-vectors.csv')
        controller.file_label.setToolTip('/example/data/linking-vectors.csv')
        controller.name_edit.setText('Botanical vectors')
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
        last = controller.preview_table.visualRect(controller.preview_model.index(3,3))
        assert controller.preview_table.viewport().rect().contains(last), 'Import preview clipped'
        save(controller.dialog, 'vector-import', ['combo_vector_source','combo_identifier_source','table_import_embedding_preview'],
             ['src/EmbeddingsArea/ui/embedding_import_dialog.ui','src/EmbeddingsArea/controllers/embedding_import_dialog_controller.py','src/EmbeddingsArea/exchange/service.py','src/EmbeddingsArea/exchange/importer.py'],
             'Actual probe, preparation and Item-match preview of linking-vectors.csv against an empty Items adapter. Four valid 3D vectors, four new Items proposed; nothing committed.',
             {'requested_size':[640,520], 'reason':'Show schema choices, all four sample rows and matching summary; only example source path displayed.'})
    finally:
        controller.timer.stop();controller.executor.shutdown(wait=True,cancel_futures=True)
        for signal, callback in reversed(controller.connections): signal.disconnect(callback)
        controller.dialog.close();exchange.cleanup_import(inspection)


def capture_item(settle, save):
    from PySide6 import QtCore, QtGui, QtWidgets
    from DiscoveryArea.controllers.selection_actions_dialog_controller import SelectionActionsDialogController, SelectionActionsDialogData
    from DiscoveryArea.thumbnails.service import DecodedThumbnail
    controller = SelectionActionsDialogController()
    media = QtGui.QImage(str(ROOT/'assets/examples/curtis-botanical-plate-8620.jpg'))
    assert not media.isNull(), 'Could not load the botanical plate fixture'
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
                 'EX-001 example Item with six metadata fields and a public-domain 1915 Curtis botanical plate, sourced from Biodiversity Heritage Library via My Modern Met. Image delivered through the real thumbnail callback; virtual example original path. No personal media, file browser or pin/group write used.',
                 {'requested_size':[640,610], 'reason':'Keep the portrait botanical plate and metadata readable in one real dialog.', 'fixture_image':'assets/examples/curtis-botanical-plate-8620.jpg'})
        except Exception as exc: failures.append(exc)
        finally: controller._dialog.reject()
    data=SelectionActionsDialogData(metadata_id=1,
         metadata_rows=(('Example Item ID','EX-001'),('Plate number','8620'),('Object type','Botanical illustration'),('Year','1915'),('Publication',"Curtis's Botanical Magazine"),('Source','Biodiversity Heritage Library')),
         thumbnail_options=(), source_file_path='/example/media/botanical-plate-8620.jpg', source_content_type='image',
         neighbor_embedding_options=(('example-vectors','Botanical vectors',72),),neighbor_default_embedding_id='example-vectors')
    controller.exec(data, request_thumbnail=request, dialog_shown=shown, set_pin_scope=lambda _: True)
    if failures: raise failures[0]
