"""Focused read-only fixtures for reduction and group export documentation."""
from types import SimpleNamespace


def capture_workspace(view, settle, save):
    from PySide6 import QtCore, QtWidgets
    if view == 'vector-reduction':
        from EmbeddingsArea.controllers.reduction_dialog_controller import ReductionDialogController
        class Coordinator(QtCore.QObject):
            changed = QtCore.Signal()
            def reduction_source_busy(self, _): return False
        coordinator = Coordinator()
        controller = ReductionDialogController(coordinator,
            SimpleNamespace(id='example-vectors',label='DINO_ViTS16_IN1k Embeddings'),
            SimpleNamespace(item_count=5400,dimensions=384,artifact_path=None))
        controller.target.setValue(16)
        controller.name.setText('MET | PCA 16')
        controller.name.textEdited.emit(controller.name.text())
        controller.widget.resize(600,466)
        controller.widget.show()
        settle()
        try:
            if not controller.start.isEnabled(): raise RuntimeError('Reduction configuration is invalid')
            last_row = controller.parameters.topLevelItem(1).child(0)
            if not controller.parameters.viewport().rect().contains(controller.parameters.visualItemRect(last_row)):
                raise RuntimeError('Reduction parameter row is clipped')
            save(controller.widget,view,['combo_reduction_method','spin_reduction_dimensions','label_reduction_storage'],
                ['src/EmbeddingsArea/ui/reduction_dialog.ui','src/EmbeddingsArea/controllers/reduction_dialog_controller.py','src/EmbeddingsArea/reduction/parameters.py'],
                'MET Example 5,400×384 float32 vector set; PCA configured for 16 dimensions with the output name MET | PCA 16. No calculation submitted.',
                {'requested_size':[600,466],'reason':'Show both Basic and Advanced rows, output name and vector-size estimate without clipping.'})
        finally: controller.shutdown()
        return

    from MetadataArea.controllers.metadata_groups_export_dialog_controller import MetadataGroupsExportDialogController
    import csv
    from pathlib import Path
    from MetadataArea.domain import MetadataColumn, MetadataGroupSet, MetadataGroupSetMode, MetadataGroup, MetadataGroupSetView, MetadataRow
    from MetadataArea.group_service import MetadataGroupService

    groups = (MetadataGroup('shortlist','example','Shortlist',3), MetadataGroup('figure','example','Figure 1',2))
    pairs = [(1,'shortlist'), (2,'figure'), (4,'shortlist'), (4,'figure'), (6,'shortlist')]
    with (Path(__file__).resolve().parents[1]/'assets/examples/discovery-example.csv').open() as stream:
        items = sorted(csv.DictReader(stream), key=lambda r:int(r['item_id']))
    assert len(items) == 5400 and items[3]['object_id'] == '10062'
    rows = [MetadataRow(int(r['item_id']), {}) for r in items]
    repository = SimpleNamespace(membership_rows_for_groups=lambda keys:[p for p in pairs if p[1] in keys])
    metadata = SimpleNamespace(fetch_rows=lambda **_:rows, list_columns=lambda:[MetadataColumn('id','int')])

    class ExampleGroups(MetadataGroupService):
        def list_export_group_sections(self, project=None):
            group_set = MetadataGroupSet('example', 'DINO_ViTS16_IN1k t-SNE', MetadataGroupSetMode.OVERLAPPING)
            return {'Manual Groups':[MetadataGroupSetView(group_set, groups, 4, False)]}
        def export_groups(self, *_): raise RuntimeError('Documentation fixture must not export data')
    controller=MetadataGroupsExportDialogController(None,ExampleGroups(repository, metadata))
    failures=[]
    def capture():
        dialog=controller._dialog
        try:
            box = controller._identifier
            initial_width = box.width()
            box.setMinimumWidth(box.fontMetrics().horizontalAdvance(box.currentText()) + 42)
            dialog.findChild(QtWidgets.QTreeWidget,'tree_export_manual').expandAll()
            dialog.resize(800,720)
            settle()
            model = controller._preview_model
            assert model.rowCount() == 26 and model.item(3,0).text() == '4'
            assert 'Shortlist' in model.item(3,1).text() and 'Figure 1' in model.item(3,1).text()
            assert '25/5,400' in controller._status.text()
            tree = dialog.findChild(QtWidgets.QTreeWidget,'tree_export_manual')
            last_group = tree.topLevelItem(tree.topLevelItemCount()-1).child(1)
            if last_group is None or not tree.viewport().rect().contains(tree.visualItemRect(last_group)):
                raise RuntimeError('Example group is clipped')
            if not controller._table.viewport().rect().contains(controller._table.visualRect(controller._preview_model.index(3,1))):
                raise RuntimeError('Example preview row is clipped')
            help_label = dialog.findChild(QtWidgets.QLabel,'label_export_layout_help')
            if help_label.heightForWidth(help_label.width()) > help_label.height():
                raise RuntimeError('Export layout explanation is clipped')
            save(dialog,view,['tabs_export_groups','combo_export_memberships','table_export_group_preview'],
                 ['src/MetadataArea/ui/metadata_groups_export_dialog.ui','src/MetadataArea/group_service.py','src/MetadataArea/controllers/metadata_groups_export_dialog_controller.py','src/MetadataArea/controllers/metadata_groups_export_selection_panel_controller.py','src/shared/qt/table_preview.py'],
                 'Release export planner over 5,400 MET_Example Item IDs. Two illustrative Manual groups with four members and five memberships. Item 4 belongs to both. Preview only.',
                 {'requested_size':[800,720],'identifier_width_before':initial_width,'identifier_width_after':box.width(),'reason':'Allow the full Internal metadata ID label and both selected groups to fit. Leave preview rows scrollable.'})
        except Exception as exc: failures.append(exc)
        finally: dialog.reject()
    QtCore.QTimer.singleShot(0,capture)
    controller.exec()
    if failures: raise failures[0]
