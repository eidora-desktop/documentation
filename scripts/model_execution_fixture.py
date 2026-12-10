"""Render the real model-run dialog with a pinned image-model specification."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def capture_model_execution(scratch, settle, save):
    from PySide6 import QtCore
    from EmbeddingsArea.controllers.model_execution_dialog_controller import ModelExecutionDialogController
    from EmbeddingsArea.domain import (
        EmbeddingModelDescriptor, EmbeddingModelInputRequirement, EmbeddingRun,
        EmbeddingRunConfiguration, EmbeddingRunState, MediaContentType,
        MediaSource, MediaSourceKind, MediaSourceSummary,
    )
    from EmbeddingsArea.preparation_contract import model_parameters, parameter_definitions

    fixture_path = ROOT / 'scripts/fixtures/run-image-model.json'
    fixture = json.loads(fixture_path.read_text())
    contract = fixture['runtime_contract']
    parameter_definitions('image', contract['preparation'])
    model = EmbeddingModelDescriptor(
        id=fixture['id'], label=fixture['label'], version=fixture['version'],
        compatible_content_types=(MediaContentType.IMAGE,), backend='onnx',
        runtime_adapter_id='onnx_image', output_dimensions=fixture['output_dimensions'],
        input_requirements=(EmbeddingModelInputRequirement('image', MediaContentType.IMAGE, 'Images'),),
        preprocess_parameters=model_parameters(contract), runtime_contract=contract,
    )
    media = MediaSource('met-images', 'MET_artworks',
                        Path('/example/projects/MET_Example/media/media_sources/met_images'),
                        MediaSourceKind.DIRECTORY, MediaContentType.IMAGE)
    summary = MediaSourceSummary(media, asset_count=5400, linked_count=0,
                                 unlinked_count=5400, missing_count=0, error_count=0)
    run = EmbeddingRun('example-image-run', 'MET ResNet50 embeddings',
                       EmbeddingRunState.DRAFT, selected_model_id=model.id)
    configuration = EmbeddingRunConfiguration(run)
    # Supplying an existing in-memory draft avoids project creation and service writes.
    # No model catalog, thumbnail repository, media files or device probes are read.
    session = NS(
        service=NS(get_embedding_run_configuration=lambda _: configuration,
                   list_embedding_input_sources=lambda: [summary]),
        model_catalog=NS(get_model=lambda _: model), runs=NS(list_runs=lambda: [run]),
    )
    project = NS(paths=NS(root=Path('/example/projects/MET_Example')))
    with patch('shared.paths.application_data_root', return_value=scratch/'application-data'), \
         patch('EmbeddingsArea.controllers.model_execution_dialog_controller.ThumbnailVariantRepository',
               return_value=NS(list_variants=lambda: [])), \
         patch('EmbeddingsArea.runtime.adapters.onnx.execution_device_availability',
               return_value={'auto': True, 'cpu': True, 'cuda': False, 'coreml': False}), \
         patch('EmbeddingsArea.controllers.cuda_setup_controller.CudaSetupController._probe',
               side_effect=RuntimeError('Device probes are disabled for documentation fixtures')):
        controller = ModelExecutionDialogController(session, project, run_id=run.id)
        try:
            dialog = controller.dialog
            dialog.resize(640, 550)
            dialog.show()
            controller._name.deselect()
            dialog.clearFocus()
            settle()
            assert dialog.windowTitle() == 'Run Embedding Model'
            assert controller._input_combos['image'].currentData() == media.id
            assert controller._device_combo.currentData() == 'auto'
            assert controller._batch_mode.currentData() == 'auto'
            assert controller._thumbnails.isVisible() and controller._thumbnails.isChecked()
            assert controller._run.isEnabled() and not controller._error.isVisible()
            assert controller._cuda_setup.process is None
            assert controller._name.fontMetrics().horizontalAdvance(run.label) + 10 < controller._name.contentsRect().width()
            tree = controller._parameters
            assert set(controller._parameter_widgets) == {'resize', 'interpolation', 'crop_position', 'short_edge'}
            for parameter in model.preprocess_parameters:
                assert controller._parameter_readers[('preprocess', parameter.id)]() == parameter.default
                editor = controller._parameter_widgets[parameter.id]
                rect = QtCore.QRect(editor.mapTo(tree.viewport(), QtCore.QPoint()), editor.size())
                assert editor.isVisible() and editor.isEnabled() and tree.viewport().rect().contains(rect), parameter.id
            targets = ['combo_input_image', 'edit_output_name', 'tree_parameters', 'button_run',
                       'panel_execution_device', 'combo_batch_mode', 'check_create_thumbnails']
            # The dynamically created device selector has no object name in the app.
            device = controller._device_combo
            targets = {name: None for name in targets}
            targets['execution_device'] = QtCore.QRect(device.mapTo(dialog, QtCore.QPoint()), device.size())
            save(dialog, 'model-execution', targets, [
                'src/EmbeddingsArea/ui/model_execution_dialog.ui',
                'src/EmbeddingsArea/controllers/model_execution_dialog_controller.py',
                'src/EmbeddingsArea/controllers/cuda_setup_controller.py',
                'src/EmbeddingsArea/domain.py', 'src/EmbeddingsArea/preparation_contract.py',
                'src/EmbeddingsArea/runtime/adapters/onnx.py',
                'src/EmbeddingsArea/runtime/preparers.py',
                'src/shared/qt/parameter_layout.py', 'src/shared/qt/item_views.py',
                'src/shared/qt/widgets.py', 'src/shared/naming.py',
            ],
                'Actual model execution controller with the pinned ResNet50 Image Light model specification, '
                '5,400 MET Example images as fresh unlinked inputs and an in-memory draft. Preparation defaults, Auto device, '
                'Auto batch performance and default preview checkbox retained. No model package installed, '
                'no media read, no project created and no embedding run submitted.',
                {'requested_size': [640, 550],
                 'reason': 'Size the real dialog parent to keep the output name and all four preparation rows visible; no child geometry or labels changed.',
                 'model_specification': fixture['provenance'],
                 'fixture_file': 'scripts/fixtures/run-image-model.json',
                 'fixture_sha256': hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
                 'all_parameter_editors_visible': True, 'preparation_defaults_checked': True,
                 'run_enabled': True, 'preview_checked': True,
                 'device_probe_suppressed': True})
        finally:
            controller.dispose()
            controller.dialog.close()
