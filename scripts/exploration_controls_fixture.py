"""Capture real filter/slicer controls with isolated, deterministic metadata."""
import csv
from pathlib import Path
from types import SimpleNamespace


def capture_controls(view, settle, save):
    import numpy as np
    from PySide6 import QtCore, QtWidgets
    from shared.qt.ui_loader import load_ui
    from shared.qt.widgets import add_widget_to_container
    from DiscoveryArea.controllers.filters_panel_controller import FiltersPanelController
    from DiscoveryArea.controllers.slicer_panel_controller import SlicerPanelController
    from DiscoveryArea.advanced_query import evaluate_advanced_query

    examples = Path(__file__).resolve().parents[1] / 'assets/examples'
    with (examples / 'linking-metadata.csv').open(encoding='utf-8') as stream:
        records = list(csv.DictReader(stream))
    assert len(records) == 5400
    values = {field: [row[field] for row in records] for field in ('medium', 'year')}
    years = np.asarray(values['year'], dtype=float)

    class ExampleMetadata:
        def columns(self):
            return [SimpleNamespace(name=name, display_name=label, value_type=kind,
                                    selection_section='Metadata')
                    for name, label, kind in [('medium', 'medium', 'text'), ('year', 'year', 'int')]]
        def distinct_values(self, name): return sorted(set(values[name]))
        def canonical_field_payload(self, payload): return payload
        def is_group_field(self, _): return False

    slicer = view == 'slicer-controls'
    controller = SlicerPanelController() if slicer else FiltersPanelController()
    host = load_ui('DiscoveryArea', 'ui/discovery_area.ui')
    container_name = 'panel_slicer_host' if slicer else 'panel_filters_host'
    container = host.findChild(QtWidgets.QWidget, container_name)
    if container is None: raise RuntimeError('Missing actual parent container')
    add_widget_to_container(container, controller.widget)
    # Keep the actual ancestry/layout; collapse unrelated workspace panes.
    for splitter in host.findChildren(QtWidgets.QSplitter):
        for i in range(splitter.count()):
            child = splitter.widget(i)
            if child != container and not child.isAncestorOf(container): child.hide()
    controller.set_metadata_access(ExampleMetadata())
    controller.set_project(SimpleNamespace())
    host.resize(800, 90) if slicer else host.resize(480, 300)
    host.show()
    try:
        if slicer:
            controller._column_combo.setCurrentIndex(controller._column_combo.findData('year'))
            settle(lambda: not controller._values_loading)
            controller._spread_spin.setValue(20)
            controller._step_spin.setValue(10)
            controller._start_spin.setValue(1900)
            settle()
            assert controller.active_selection()['values'] == [str(y) for y in range(1900, 1921)]
            assert ((years >= 1900) & (years <= 1920)).sum() == 265
            assert controller._values_label.text() == '1900 - 1920'
            targets = ['panel_slicer_start', 'panel_slicer_spread', 'panel_slicer_steps']
            dependencies = ['src/DiscoveryArea/ui/slicer_panel.ui', 'src/DiscoveryArea/controllers/slicer_panel_controller.py', 'src/DiscoveryArea/slicing.py']
            state = '5,400 MET_Example Items. Active inclusive range 1900–1920 contains 265 artworks; navigation step 10. Controller active_selection verified. No project opened.'
        elif view == 'filter-simple':
            controller.apply_filter_state_payload({'mode':'simple', 'matching':'all',
                'filtered_opacity':.15, 'rules':[
                    {'kind':'selection', 'column':'medium', 'operator':'is', 'value':'Painting', 'active':True},
                    {'kind':'range', 'column':'year', 'lower':1900, 'upper':1989, 'active':True}]})
            settle(lambda: controller._metadata_options._active is None and len(controller.active_filters()) == 2)
            rows = list(controller._iter_rule_widgets())
            button = rows[0].findChild(QtWidgets.QPushButton, 'button_apply_element')
            button.click()
            assert len(controller.active_filters()) == 1
            button.click()
            assert len(controller.active_filters()) == 2
            from DiscoveryArea.filters import build_mask, FilterMatching
            data = {k:np.array(v) for k,v in values.items()}
            numeric = {'year':years}
            mask = build_mask(controller.active_filters(), data, numeric, np.arange(len(records)), controller.filter_matching())
            assert len(mask) == 5400 and mask.sum() == 101
            assert build_mask(controller.active_filters(), data, numeric, np.arange(len(records)), FilterMatching.ANY).sum() == 3986
            controller.set_filtered_item_counts(int(mask.sum()), len(mask))
            settle()
            def geometry(widget):
                return QtCore.QRect(widget.mapTo(controller.widget, QtCore.QPoint()), widget.size())
            targets = {name:geometry(controller.widget.findChild(QtWidgets.QWidget, name))
                       for name in ['button_add_filter_rule', 'combo_matching']}
            targets['selection_rule'] = geometry(rows[0])
            targets['rule_apply_button'] = geometry(button)
            dependencies = ['src/DiscoveryArea/ui/filters_panel.ui',
                'src/DiscoveryArea/ui/filter_rule_selection.ui', 'src/DiscoveryArea/ui/filter_rule_range.ui',
                'src/DiscoveryArea/controllers/filters_panel_controller.py', 'src/DiscoveryArea/filters.py']
            state = 'Two active Simple rules: medium is Painting and Year 1900–1989 inclusive, match all. 101 of 5,400 MET_Example Items match. Actual rule button paused and reenabled the selection rule; active rule count verified. Excluded opacity 15%. No canvas, project or database used.'
        else:
            expression = '[medium] == "Painting" AND [year] >= 1900'
            controller.apply_filter_state_payload({'mode':'advanced', 'advanced_query':expression,
                                                  'advanced_query_active':False, 'filtered_opacity':.15})
            apply_button = controller._advanced_apply_button
            assert apply_button.isCheckable() and apply_button.text() == 'apply'
            assert not controller._advanced_query_active
            apply_button.click()
            assert controller._advanced_query_active and apply_button.text() == 'pause'
            apply_button.click()
            assert not controller._advanced_query_active
            assert controller._advanced_query_editor.toPlainText() == expression
            apply_button.click()
            assert controller._advanced_query_active and apply_button.text() == 'pause'
            mask = evaluate_advanced_query(expression, {k:np.array(v) for k,v in values.items()},
                                          {'year':years}, len(records))
            assert len(mask) == 5400 and mask.sum() == 101
            for example, expected in [('[medium] IN ("Painting", "Color print")', 4860),
                                      ('[year] IS EMPTY', 0)]:
                result = evaluate_advanced_query(example, {k:np.array(v) for k,v in values.items()},
                                                 {'year':years}, len(records))
                assert result.sum() == expected
            controller.set_filtered_item_counts(int(mask.sum()), len(mask))
            settle(lambda: controller._metadata_options._active is None)
            assert controller._advanced_query_active
            targets = ['combo_query_field', 'edit_advanced_query', 'button_apply_advanced_query', 'spin_filtered_point_opacity_2']
            dependencies = ['src/DiscoveryArea/ui/filters_panel.ui', 'src/DiscoveryArea/controllers/filters_panel_controller.py', 'src/DiscoveryArea/advanced_query.py']
            state = 'Applied query selects paintings dated 1900 or later: 101 of 5,400 MET_Example Items, verified with the actual query evaluator. IN and IS EMPTY guide examples also evaluated. Actual apply/pause button clicked to verify activation, pausing without clearing the expression, and reactivation. Captured active with pause displayed. Excluded opacity 15%. No canvas, project or database used.'
        save(controller.widget, view, targets, dependencies + ['src/DiscoveryArea/ui/discovery_area.ui', 'src/DiscoveryArea/controllers/metadata_options.py'],
             state, {'requested_host_size':[host.width(),host.height()], 'reason':'Actual Discovery parent and panel layouts, unrelated splitter panes hidden; focused controls only, no relayout.'})
    finally:
        controller.shutdown()
        host.close()
