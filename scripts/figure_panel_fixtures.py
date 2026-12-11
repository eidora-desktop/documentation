"""Figures and timeline orientation using the real renderer and isolated inputs."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from dataclasses import replace
from copy import deepcopy
import csv

ROOT=Path(__file__).resolve().parents[1]


def capture_figures(view,scratch,settle,save):
    from PySide6 import QtCore,QtGui,QtWidgets
    from shared.qt.ui_loader import load_ui
    from shared.qt.widgets import add_widget_to_container
    from shared.qt.thumbnail import square_thumbnail
    from FiguresArea.controllers.plot_tab_controller import PlotTabController
    from FiguresArea.controllers.figure_settings_panel_controller import FigureSettingsPanelController
    from FiguresArea.controllers.snapshot_sources_panel_controller import SnapshotSourcesPanelController
    from FiguresArea.controllers.snapshot_animation_tab_controller import AnimationTabController
    from FiguresArea.domain import PlotCell,SnapshotAnimationFrame
    from DiscoveryArea.presets_repository import PresetEntry
    from FiguresArea.renderer import FigureMatplotlibRenderer
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from FiguresArea.domain import FigureComposition,FigurePlotSettings

    records=list(csv.DictReader((ROOT/'assets/examples/discovery-example.csv').open()))
    coords=[(float(r['x']),float(r['y'])) for r in records]
    ids=[int(r['item_id']) for r in records]; rows={i:r for i,r in zip(ids,records)}
    mapping={'Painting':'#318678','Color print':'#c9693a','Drawing / watercolor':'#657cc4'}
    appearance={'point':{'size':3,'opacity':1},'point_colors':{'appearance_mode':'mapped','mode':'categorical','column':'medium','mapping':mapping},'border':{'width':0}}
    state={'appearance':appearance,'background':'#ffffff','snapshot_base':{'name':'All Items','created_at':'2026-01-15T10:00:00','state':{'appearance':appearance}},
           'camera':{'x_min':-1.05,'x_max':1.05,'y_min':-1,'y_max':1},'map_reference_bounds':[-1.05,1.05,-1,1]}
    paths=[Path('/example/projects/MET_Example/snapshots')/(label+'.json') for label in ('All Items','Painting','Color print')]
    def prepared(path):
        chosen=deepcopy(state)
        chosen['snapshot_base']['name']=path.stem
        if path.stem!='All Items':
            chosen['filters']={'enabled':True,'rules':[{'column':'medium','value':path.stem,'kind':'selection','operator':'is','active':True}],'filtered_opacity':.12}
        return PlotCell(0,0,str(path),path.stem,list(coords),list(ids),deepcopy(rows),chosen)
    # Render source thumbnails from exactly the data supplied to each plot. These
    # are renderer results, not drawn substitutes for the application's plots.
    thumbnails={}
    for path in paths:
        comp=FigureComposition(FigurePlotSettings(width_mm=60,height_mm=45,export_dpi=144),{(0,0):prepared(path)})
        rendered=FigureMatplotlibRenderer().build(comp)
        agg=FigureCanvasAgg(rendered.figure);agg.draw()
        w,h=agg.get_width_height();img=QtGui.QImage(bytes(agg.buffer_rgba()),w,h,w*4,QtGui.QImage.Format.Format_RGBA8888).copy()
        thumbnails[str(path)]=QtGui.QPixmap.fromImage(img)
        rendered.figure.clear()
    host=load_ui('FiguresArea','ui/figures_area.ui')
    tabs=host.findChild(QtWidgets.QTabWidget,'tabs_figures')
    animation=AnimationTabController(project_root=None) if view=='animation-timeline' else None
    plot=animation.plot_controller if animation else PlotTabController(project_root=None)
    # Replace only the repository-facing loading calls. Rendering, controls,
    # layout, frame selection and styling remain the application implementation.
    plot._snapshot_service.needs_background=lambda _:False
    plot._snapshot_service.prepare=lambda path,**_:prepared(path)
    snapshots=SnapshotSourcesPanelController();settings=FigureSettingsPanelController()
    add_widget_to_container(host.findChild(QtWidgets.QWidget,'panel_snapshots_host'),snapshots.widget)
    add_widget_to_container(host.findChild(QtWidgets.QWidget,'panel_figure_settings_host'),settings.widget)
    index=tabs.insertTab(0,animation.widget if animation else plot.widget,'MET sequence' if animation else 'MET overview')
    tabs.setCurrentIndex(index)
    settings.set_active_plot_tab(animation if animation else plot)
    host.resize(1240,680)
    host.findChild(QtWidgets.QSplitter,'splitter_figures_canvas').setSizes([790,440])
    host.findChild(QtWidgets.QSplitter,'splitter_figures_sidebar').setSizes([206,464])
    entries=[PresetEntry(path.stem,path,1768471200) for path in paths]
    with patch.object(snapshots,'_snapshot_pixmap',side_effect=lambda p,edge:square_thumbnail(thumbnails[str(p)],edge)):
        snapshots.set_snapshot_entries([entries[0], entries[2]])
    host.show()
    try:
        assert plot._render_snapshot(paths[0],announce=False)
        settle(lambda:not plot._preview_pending and settings._measurement_future is None,timeout=30)
        if view == 'comparison-layout':
            from entry_fixtures import rect
            columns = settings._figure_setting_widgets['columns']
            columns.setValue(2)
            settle(lambda: settings._measurement_future is None, timeout=30)
            apply = settings.widget.findChild(QtWidgets.QPushButton,'button_apply_figure_settings')
            assert apply.isEnabled() and columns.value() == 2
            return save(settings.widget, view,
                        {'columns':rect(settings.widget,columns), 'button_figure_page':None,
                         'button_apply_figure_settings':None},
                        ['src/FiguresArea/ui/figures_area.ui','src/FiguresArea/ui/plot_settings_panel.ui',
                         'src/FiguresArea/controllers/plot_tab_controller.py',
                         'src/FiguresArea/controllers/figure_settings_panel_controller.py',
                         'src/FiguresArea/renderer.py','src/FiguresArea/domain.py'],
                        'All Items loaded, with two columns selected before applying the new layout.',
                        {'requested_host_size':[1240,680], 'reason':'Layout panel in the real Figures sidebar, with the same splitter positions as the overview.'})
        if animation:
            animation._thumbnail_size.setValue(88)
            for i,path in enumerate(paths):
                thumbnails[str(path)].save(str(animation._rendered_thumbnail_path(str(i))))
                animation._append_frame(SnapshotAnimationFrame(str(i),path.stem,str(path)))
            animation._show_snapshot_timeline_state()
            animation._list.setCurrentRow(0)
            animation._speed.setValue(600)
            animation._update_control_states()
            settle(lambda:not plot._preview_pending,timeout=30)
            assert all(not animation._list.item(i).icon().isNull() for i in range(3))
            # Focus on the real animation surface; surrounding Figure Settings
            # are already shown in figures-overview.
            widget=animation.widget.findChild(QtWidgets.QWidget,'panel_animation_sequence')
            targets=['list_animation_sequence','spin_speed_ms','combo_repeat_style']
        else:
            plot._set_add_controls_visible(True)
            plot._show_preset_controls_for_cell((0,0));settle()
            widget=host
            targets=['panel_snapshots_host','button_plot_settings_0_0','panel_plot_presets','panel_figure_settings_host']
        save(widget,view,targets,
             ['src/FiguresArea/ui/'+p+'.ui' for p in ('figures_area','snapshot_sources_panel','plot_settings_panel','plot_base_layout','plot_preset_panel','animation_panel')] +
             ['src/FiguresArea/controllers/'+p+'.py' for p in ('plot_tab_controller','snapshot_sources_panel_controller','figure_settings_panel_controller','snapshot_animation_tab_controller','figure_preview_adapter')] +
             ['src/FiguresArea/renderer.py','src/FiguresArea/snapshot_service.py','src/FiguresArea/domain.py'],
             '5,400 MET Items at the prepared t-SNE coordinates rendered by the actual Figures renderer. Virtual snapshot inputs and in-memory prepared PlotCells. '+('Three timeline frames, first selected, 600 ms interval; no playback export.' if animation else 'One figure plot with its real Presets controls open; no project or figure saved.'),
             {'requested_host_size':[1240,680],'reason':'Actual Figures parent, 206/464 sidebar split to show both saved entries, and real figure renderer. Plot content and thumbnails use the same MET inputs; no fabricated graph or UI.'})
    finally:
        settings.shutdown();snapshots.shutdown()
        if animation:animation.shutdown()
        else:plot.shutdown()
        host.close()
