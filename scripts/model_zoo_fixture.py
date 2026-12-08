"""Render the real Model Zoo from pinned public catalogue and model-card data."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'scripts/fixtures/model-zoo'


def capture_model_zoo(scratch, settle, save):
    from PySide6 import QtCore, QtWidgets
    from EmbeddingsArea.controllers.model_zoo_dialog_controller import ModelZooDialogController, _human_size
    from EmbeddingsArea.model_catalog import ModelCatalog, _group_from_collection_payload, _model_package_size_at_revision

    snapshot = json.loads((FIXTURE/'catalog.json').read_text())
    model_id = snapshot['selected_model']
    revision = snapshot['repository_revision']
    for name, expected in snapshot['sha256'].items():
        if hashlib.sha256((FIXTURE/name).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f'Pinned public model file changed: {name}')
    files = tuple(sorted((item['rfilename'], item['size']) for item in snapshot['files']))
    groups = [_group_from_collection_payload(group, '', frozenset()) for group in snapshot['collections']]
    if any(group is None for group in groups):
        raise RuntimeError('A pinned public collection could not be parsed')
    selected_entry = next(entry for group in groups for entry in group.models if entry.id == model_id)

    def read_pinned_file(repo_id, remote_path, *, revision='main'):
        if repo_id != model_id or remote_path not in ('README.md', 'config.yaml') or revision not in ('main', snapshot['repository_revision']):
            raise RuntimeError('Only the selected public model card and configuration are cached')
        return (FIXTURE/remote_path).read_text()

    class PinnedCatalog(ModelCatalog):
        def list_discoverable_model_groups(self, **_):
            return groups

        def fetch_discoverable_model_size(self, entry):
            if entry.id != model_id:
                raise RuntimeError('Only the selected model has pinned size metadata')
            return _model_package_size_at_revision(model_id, revision, files)

    class FixtureInstaller(QtCore.QObject):
        changed = QtCore.Signal(str)
        completed = QtCore.Signal(object, object)
        def pending(self, _): return None
        def start(self, *_): raise RuntimeError('Documentation fixtures must not install models')

    installer = FixtureInstaller()
    catalog = PinnedCatalog(roots=(scratch/'models',), fallback_models=())
    with patch('EmbeddingsArea.controllers.model_zoo_dialog_controller.ModelCatalog', return_value=catalog), \
         patch('EmbeddingsArea.model_catalog._read_huggingface_text_file', side_effect=read_pinned_file):
        controller = ModelZooDialogController(install_coordinator=installer)
        controller.set_session(SimpleNamespace(catalog=catalog))
        # Restore the intended selection through the controller's existing lookup.
        controller._selected_model_id = model_id
        dialog = controller.dialog
        try:
            controller.show()
            dialog.resize(920, 580)
            controller.splitter.setSizes([280, 600])
            settle(lambda: not controller._catalog_loading and bool(controller._card_cache)
                   and bool(controller._size_cache) and not controller._loading_card_key
                   and not controller._loading_size_key)
            selected = controller.tree.currentItem()
            if selected is None or selected.text(0) != selected_entry.label:
                raise RuntimeError('Expected the published ResNet model to be selected')
            # Keep all headings and image models visible by collapsing other groups.
            for row in range(controller.tree.topLevelItemCount()):
                group = controller.tree.topLevelItem(row)
                group.setExpanded(group is selected.parent())
            controller.tree.scrollToItem(selected, QtWidgets.QAbstractItemView.ScrollHint.EnsureVisible)
            settle()
            expected_size = catalog.fetch_discoverable_model_size(selected_entry)
            if controller.install_button.text() != 'Install model' or not controller.install_button.isEnabled():
                raise RuntimeError('Expected an enabled Install model button')
            if controller.size_label.text() != 'Download: '+_human_size(expected_size) or controller.status_label.text():
                raise RuntimeError('Model card and download size must finish loading')
            if controller._card_cache[controller._key(model_id)] != (FIXTURE/'README.md').read_text():
                raise RuntimeError('Model card must be the exact published README')
            if 'ResNet-50 IN1k' not in controller.card.toPlainText():
                raise RuntimeError('Published model title is missing')
            if controller.card.horizontalScrollBar().maximum():
                raise RuntimeError(f'The model card exceeds its pane by {controller.card.horizontalScrollBar().maximum()} logical pixels')
            for row in range(controller.tree.topLevelItemCount()):
                group = controller.tree.topLevelItem(row)
                visible = [group] + ([group.child(i) for i in range(group.childCount())] if group.isExpanded() else [])
                for item in visible:
                    rect = controller.tree.visualItemRect(item)
                    if not controller.tree.viewport().rect().contains(rect):
                        raise RuntimeError('Visible catalogue entry is clipped')
                    text_width = controller.tree.fontMetrics().horizontalAdvance(item.text(0))
                    if rect.x()+text_width+8 > controller.tree.viewport().width():
                        raise RuntimeError('Model label is clipped')
            if controller.size_label.fontMetrics().horizontalAdvance(controller.size_label.text()) > controller.size_label.contentsRect().width():
                raise RuntimeError('Download size is clipped')
            if controller.install_button.width() < controller.install_button.sizeHint().width():
                raise RuntimeError('Install model button is clipped')
            save(dialog, 'model-zoo', ['tree_model_zoo', 'browser_model_card', 'button_install_model', 'label_download_size'],
                 ['src/EmbeddingsArea/ui/model_zoo_dialog.ui',
                  'src/EmbeddingsArea/controllers/model_zoo_dialog_controller.py',
                  'src/EmbeddingsArea/domain.py', 'src/EmbeddingsArea/model_catalog.py',
                  'src/EmbeddingsArea/model_package.py', 'src/shared/qt/background_tasks.py'],
                 'Published EIDORA collections with ResNet50_IN1k selected and uninstalled. Exact pinned public README rendered by the real controller; download size calculated from the pinned configuration and file metadata using application code. Other collections collapsed through the tree. Capture runs offline; no weights, installation, model execution or personal data accessed.',
                 {'requested_size': [920, 580], 'requested_splitter_sizes': [280, 600],
                  'actual_splitter_sizes': controller.splitter.sizes(),
                  'reason': 'Preserve the actual two-column dialog and full catalogue labels; give the real model card a readable viewport and retain its normal vertical scrollbar.',
                  'public_model': {'repository': model_id, 'revision': revision,
                                   'card_url': f'https://huggingface.co/{model_id}/blob/{revision}/README.md',
                                   'download_size_bytes': expected_size,
                                   'retrieved_on': snapshot['provenance']['retrieved_on']},
                  'card_scroll_value': controller.card.verticalScrollBar().value(),
                  'card_scroll_maximum': controller.card.verticalScrollBar().maximum(),
                  'checks': ['published model selected', 'enabled Install model', 'exact pinned README loaded',
                             'application package-size calculation', 'visible catalogue entries unclipped']})
        finally:
            controller.shutdown()
            dialog.close()
