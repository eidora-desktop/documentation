"""Read-only New Projection dialog using the real parameter and assessment logic."""
from types import SimpleNamespace
from unittest.mock import patch


def capture_projection(settle, save, theme):
    from PySide6 import QtCore, QtWidgets
    from DiscoveryArea.controllers.discovery_panel_controller import DiscoveryPanelController
    from DiscoveryArea.domain import ProjectionInputInfo
    from DiscoveryArea.method_catalog import DiscoveryMethodCatalog

    # Plain selection metadata replaces database/vector access. The assessment
    # itself is real; fix available memory without inspecting the user's machine.
    count, dimensions = 2400, 768
    vector_bytes = count * dimensions * 4
    inputs = ProjectionInputInfo(count, count, dimensions, vector_bytes, vector_bytes * 2)
    project = SimpleNamespace(name='Botanical collection')

    def inspect_selection(selected_project, source, filter_key):
        if selected_project is not project or source != 'run:example-botanical' or filter_key:
            raise RuntimeError('Unexpected projection fixture selection')
        return inputs

    def deny_submit(*_):
        raise RuntimeError('Documentation fixture must not submit a projection')

    with patch('DiscoveryArea.method_catalog.get_env', return_value=''), \
         patch('DiscoveryArea.controllers.projection_assessment_controller.inspect_projection_selection',
               side_effect=inspect_selection), \
         patch('DiscoveryArea.projection_assessment.available_memory_bytes', return_value=8_000_000_000):
        catalog = DiscoveryMethodCatalog()
        methods = catalog.list_methods()
        controller = DiscoveryPanelController()
        controller.set_project(project)
        controller.set_discovery_methods(methods)
        controller.set_discovery_sources_provider(lambda: [('Botanical vectors', 'run:example-botanical')])
        controller.set_filter_presets_provider(lambda: [])
        controller.set_create_discovery_callback(deny_submit)
        try:
            controller._open_new_discovery_stub()
            dialog = controller._dialog
            method = dialog.findChild(QtWidgets.QComboBox, 'combo_discovery_method')
            method.setCurrentIndex(method.findData('umap'))
            name = dialog.findChild(QtWidgets.QLineEdit, 'edit_run_name')
            name.setText('Botanical map')
            tree = dialog.findChild(QtWidgets.QTreeWidget, 'tree_parameters')
            for i in range(tree.topLevelItemCount()):
                group = tree.topLevelItem(i)
                group.setExpanded(group.text(0) != 'Advanced')
            dialog.resize(640, 560)
            dialog.show()
            name.deselect()
            dialog.clearFocus()
            title = dialog.findChild(QtWidgets.QLabel, 'label_assessment_title')
            run = dialog.findChild(QtWidgets.QPushButton, 'button_run')
            settle(lambda: title.text() == 'Ready' and run.isEnabled())
            theme.apply_to(dialog)
            dialog.layout().activate()
            settle()
            values = catalog.normalize_parameters('umap', controller._projection_parameter_values(tree))
            if values != catalog.default_parameters('umap'):
                raise RuntimeError('Expected unchanged UMAP defaults')
            selection = dialog.findChild(QtWidgets.QComboBox, 'combo_filter_preset')
            if selection.currentData() or selection.currentText() != 'None':
                raise RuntimeError('Expected no input filter')
            if dialog.findChild(QtWidgets.QLabel, 'label_assessment_memory').text() != '~31 MB':
                raise RuntimeError('Unexpected deterministic memory estimate')
            if dialog.findChild(QtWidgets.QLabel, 'label_assessment_budget').text() != '6.4 GB':
                raise RuntimeError('Unexpected deterministic memory budget')
            if not dialog.findChild(QtWidgets.QTextBrowser, 'edit_assessment_details').toPlainText() == '':
                raise RuntimeError('Expected a readiness check without warnings')
            # Inspect the rows and text that readers must be able to see.
            for i in range(tree.topLevelItemCount()):
                group = tree.topLevelItem(i)
                shown = [group] + ([group.child(j) for j in range(group.childCount())] if group.isExpanded() else [])
                for row in shown:
                    if not tree.viewport().rect().contains(tree.visualItemRect(row)):
                        raise RuntimeError('A visible parameter row is clipped')
            for control in (method, selection, dialog.findChild(QtWidgets.QComboBox, 'combo_embeddings_source')):
                option = QtWidgets.QStyleOptionComboBox()
                control.initStyleOption(option)
                rect = control.style().subControlRect(QtWidgets.QStyle.ComplexControl.CC_ComboBox,
                    option, QtWidgets.QStyle.SubControl.SC_ComboBoxEditField, control)
                if control.fontMetrics().horizontalAdvance(control.currentText()) > rect.width():
                    raise RuntimeError('A selected input label is clipped')

            target_names = ['combo_embeddings_source', 'combo_filter_preset', 'combo_discovery_method',
                            'edit_run_name', 'tree_parameters', 'panel_projection_assessment',
                            'label_assessment_title', 'label_assessment_memory', 'label_assessment_budget',
                            'button_refresh_assessment', 'button_run']
            rectangles = {}
            for target in target_names:
                widget = dialog.findChild(QtWidgets.QWidget, target)
                rectangles[target] = QtCore.QRect(widget.mapTo(dialog, QtCore.QPoint()), widget.size())
            targets = dict.fromkeys(target_names)
            targets['projection_inputs'] = rectangles['combo_embeddings_source'].united(rectangles['combo_filter_preset'])
            save(dialog, 'new-projection', targets,
                 ['src/DiscoveryArea/ui/new_projection_dialog.ui', 'src/DiscoveryArea/ui/projections_panel.ui',
                  'src/DiscoveryArea/controllers/discovery_panel_controller.py',
                  'src/DiscoveryArea/controllers/projection_assessment_controller.py',
                  'src/DiscoveryArea/controllers/projection_parameter_editor.py',
                  'src/DiscoveryArea/projection_assessment.py', 'src/DiscoveryArea/domain.py',
                  'src/DiscoveryArea/method_catalog.py', 'src/DiscoveryArea/discovery_methods/base.py',
                  'src/DiscoveryArea/discovery_methods/methods/umap/parameters.py',
                  'src/shared/qt/parameter_layout.py', 'src/shared/qt/widgets.py',
                  'src/shared/icons/material/refresh.svg'] +
                 [f'src/DiscoveryArea/discovery_methods/methods/{m.method_id}/config.yaml' for m in methods],
                 'Example selection metadata for 2,400 Items with 768-dimensional float32 vectors; '
                 'UMAP 0.6 defaults, Filter None, Botanical map. Real assessment reports Ready, '
                 '~31 MB estimated memory and a 6.4 GB budget from fixed 8 GB available memory. '
                 'No vectors loaded, project read or calculation submitted.',
                 {'requested_dialog': [640, 560], 'advanced_expanded': False,
                  'source_count': count, 'selected_count': count, 'dimensions': dimensions,
                  'available_memory_bytes': 8_000_000_000,
                  'defaults_checked': True, 'ready_and_create_enabled_checked': True,
                  'visible_parameter_rows_checked': True, 'selected_labels_unclipped_checked': True,
                  'reason': 'Real parent layout at a readable dialog width; Basic settings visible and Advanced collapsed through its real tree control. No child size overrides.'})
        finally:
            controller.shutdown()
            controller.widget.close()
