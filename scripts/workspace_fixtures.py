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
            SimpleNamespace(id='example-vectors',label='Botanical vectors'),
            SimpleNamespace(item_count=96,dimensions=64,artifact_path=None))
        controller.target.setValue(16)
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
                'Example 96×64 float32 vector set; PCA configured for 16 dimensions. No calculation submitted.',
                {'requested_size':[600,466],'reason':'Show both Basic and Advanced rows, output name and vector-size estimate without clipping.'})
        finally: controller.shutdown()
        return

    from MetadataArea.controllers.metadata_groups_export_dialog_controller import MetadataGroupsExportDialogController
    from MetadataArea.domain import MetadataGroupSet, MetadataGroupSetMode, MetadataGroup, MetadataGroupSetView, MetadataGroupExportPreview, MetadataGroupExportLayout
    groups = (MetadataGroup('leaf','example','Leaf studies',3), MetadataGroup('flower','example','Flower studies',2))
    members = {'BOT-001':['leaf'],'BOT-002':['leaf'],'BOT-003':['leaf','flower'],'BOT-004':['flower']}
    labels = {g.group_id:g.name for g in groups}
    class ExampleGroups:
        def list_export_group_sections(self, _):
            return {'Manual Groups':[MetadataGroupSetView(MetadataGroupSet('example','Botanical overview',MetadataGroupSetMode.OVERLAPPING),groups,4,False)]}
        def list_metadata_columns(self):
            return [SimpleNamespace(name='catalogue_number',label='Catalogue number')]
        def preview_export(self, request, **_):
            if request.layout != MetadataGroupExportLayout.GROUP_LISTS:
                raise RuntimeError('This fixture intentionally captures list memberships only')
            rows=tuple((key,[labels[g] for g in values if g in request.group_ids]) for key,values in members.items())
            return MetadataGroupExportPreview(True,(),2,5,4,1,4,('Catalogue number','Botanical overview'),rows=rows)
        def export_groups(self, *_): raise RuntimeError('Documentation fixture must not export data')
    controller=MetadataGroupsExportDialogController(None,ExampleGroups())
    failures=[]
    def capture():
        dialog=controller._dialog
        try:
            controller._identifier.setCurrentIndex(1)
            dialog.findChild(QtWidgets.QTreeWidget,'tree_export_manual').expandAll()
            dialog.resize(800,720)
            settle()
            if controller._preview_model.rowCount()!=4: raise RuntimeError('Expected every example row in the preview')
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
                 ['src/MetadataArea/ui/metadata_groups_export_dialog.ui','src/MetadataArea/controllers/metadata_groups_export_dialog_controller.py','src/MetadataArea/controllers/metadata_groups_export_selection_panel_controller.py','src/shared/qt/table_preview.py'],
                 'Two overlapping Manual groups, four example Items, five memberships. Lists preserve BOT-003 in both groups. Read-only preview; nothing exported.',
                 {'requested_size':[800,720],'reason':'Respect the real minimum width and expand both example groups, layout help and all four output rows.'})
        except Exception as exc: failures.append(exc)
        finally: dialog.reject()
    QtCore.QTimer.singleShot(0,capture)
    controller.exec()
    if failures: raise failures[0]
