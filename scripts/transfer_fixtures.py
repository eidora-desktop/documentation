"""Real read-only Storage and vector export views for the MET walkthrough."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def capture_transfer(view, source, scratch, settle, save):
    if view == 'storage-settings':
        return storage_settings(source, settle, save)
    if view == 'vector-export':
        return vector_export(scratch / 'met-data', settle, save)
    raise ValueError(view)


def storage_settings(source, settle, save):
    from MainWindow.controllers.settings_dialog_controller import SettingsDialogController
    from PySide6 import QtWidgets

    pin = json.loads((source / 'src/project/resources/starter-collection.json').read_text())
    sizes = {'projects': pin['extracted_bytes'], 'models': 0, 'cache': 0}
    storage = SimpleNamespace(workspace=Path('/example/projects'), models=Path('/example/models'),
                              cache=Path('/example/cache'), inspect=lambda **_: sizes.copy())
    preferences = SimpleNamespace(read=lambda: {'appearance': 'light', 'startup': 'chooser'})
    service = SimpleNamespace(storage=storage, preferences=preferences)
    with patch('MainWindow.controllers.settings_storage_panel_controller.get_env', return_value=''):
        controller = SettingsDialogController(None, service=service)
        try:
            controller.dialog.resize(930, 630)
            controller.select_tab('storage')
            controller.dialog.show()
            panel = controller._storage_panel
            settle(lambda: not panel._running and panel._sizes == sizes)
            page = controller.dialog.findChild(QtWidgets.QWidget, 'tab_storage')
            names = ['button_browse_projects', 'button_remove_projects', 'button_browse_models',
                     'button_remove_models', 'button_clear_cache']
            for name in names:
                button = page.findChild(QtWidgets.QPushButton, name)
                assert button.isEnabled() and button.width() >= button.fontMetrics().horizontalAdvance(button.text())
            save(page, 'storage-settings', names,
                 ['src/MainWindow/ui/settings_dialog.ui',
                  'src/MainWindow/controllers/settings_dialog_controller.py',
                  'src/MainWindow/controllers/settings_storage_panel_controller.py',
                  'src/application_settings/service.py', 'src/application_storage/service.py',
                  'src/project/resources/starter-collection.json'],
                 'Storage tab in the real Settings dialog. Example locations, MET_Example extracted size, no model downloads or cache. No personal preferences, inspection, relocation or cleanup.',
                 {'requested_dialog': [930, 630], 'reason': 'Keep both columns of actions visible in the real tab layout. Capture only the Storage page.'})
        finally:
            controller.dispose()
            controller.dialog.close()


def vector_export(root, settle, save):
    from EmbeddingsArea.controllers.embedding_export_dialog_controller import EmbeddingExportDialogController
    from EmbeddingsArea.exchange.service import EmbeddingExchangeService
    from EmbeddingsArea.repository import EmbeddingRunRepository
    from MetadataArea.repository import MetadataRepository

    runs = EmbeddingRunRepository(root / 'embeddings/embeddings.db', project_root=root)
    items = MetadataRepository(root / 'metadata/metadata.db')
    project = SimpleNamespace(root=root, paths=SimpleNamespace(embeddings=root / 'embeddings'))
    exchange = EmbeddingExchangeService(project, runs, items)
    run, = runs.list_runs()
    assert run.label == 'DINO_ViTS16_IN1k Embeddings'
    dialog = EmbeddingExportDialogController(SimpleNamespace(exchange=exchange), run.id)
    try:
        dialog.dialog.resize(690, 620)
        dialog.dialog.show()
        settle(lambda: dialog.future is None and dialog._last_preview is not None)
        dialog.format_combo.setCurrentIndex(dialog.format_combo.findData('.npz'))
        dialog.options_button.setChecked(True)
        settle(lambda: dialog.future is None and dialog.export_button.isEnabled())
        dialog.format_combo.clearFocus()
        # Scroll the real preview to the source keys instead of filling the
        # illustration with the dialog's repeated example coefficients.
        preview = dialog.preview_text
        lines = preview.toPlainText().splitlines()
        preview.verticalScrollBar().setValue(lines.index('identifiers'))
        settle()
        assert preview.firstVisibleBlock().text() == 'identifiers'
        assert '10028.webp' in preview.toPlainText()
        assert dialog.identifier_combo.currentText() == 'Source identifier'
        assert dialog.format_combo.currentText() == 'NumPy archive'
        assert dialog.shard_size.value() == 0 and dialog._identifier_valid
        assert dialog._last_preview['total'] == 5400 and dialog._last_preview['dimensions'] == 384
        assert '1 data file' in dialog.output_plan.text()
        save(dialog.dialog, 'vector-export',
             ['combo_export_format', 'combo_metadata', 'spin_export_shard_size', 'label_export_output_plan'],
             ['src/EmbeddingsArea/ui/embedding_export_dialog.ui',
              'src/EmbeddingsArea/controllers/embedding_export_dialog_controller.py',
              'src/EmbeddingsArea/exchange/service.py', 'src/EmbeddingsArea/exchange/formats.py',
              'src/EmbeddingsArea/repository.py', 'src/MetadataArea/repository.py',
              'src/project/resources/starter-collection.json'],
             'Archive preview for the prepared DINO vectors. Real source identifiers validated against all 5,400 inputs. EIDORA illustrates the file layout with placeholder coefficients. No export submitted.',
             {'requested_dialog': [690, 620], 'reason': 'Show the format, identifier and expanded output options together. Scroll the actual preview to identifiers.'})
    finally:
        dialog.shutdown()
        dialog.dialog.close()
