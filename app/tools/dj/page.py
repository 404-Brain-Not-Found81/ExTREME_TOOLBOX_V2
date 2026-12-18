"""Responsive two-deck workspace, independently detachable video and playlist."""
from PySide6.QtCore import Qt, QTimer, QEvent
from PySide6.QtWidgets import (QWidget, QMainWindow, QLabel, QVBoxLayout,
                               QBoxLayout, QScrollArea, QFrame, QHBoxLayout)
from app.ui.buttons.dj.float_playlist import create_button
from app.ui.buttons.dj import playlist_save, playlist_load
from app.ui.buttons.dj.float_video import create_button as create_video_float
from app.ui.buttons.dj.video_fullscreen import create_button as create_video_fullscreen
from .floating_dock import FloatingDock
from .video_dock import VideoDock
from .dock_layout import DockLayout
from .deck import Deck
from .visuals import WaveLine
from .video_panel import VideoPanel
from .video_selection import VideoSelection
from .music_visual import MusicVisual
from .title_info import badge_frame
from .transition_engine import TransitionEngine
from .transition_panel import TransitionPanel
from .transition_curves import MODES
from .playlist_controller import PlaylistController
from .playlist_panel import PlaylistPanel


class DJPage(QWidget):
    def __init__(self):
        super().__init__()
        self.closed = False; self.dirty = set()
        outer = QVBoxLayout(self); outer.setContentsMargins(10,10,10,10); outer.setSpacing(7)
        heading = QLabel('ExTREME_DJ'); heading.setStyleSheet('font-size: 18px; font-weight: bold; color: #ffe4e4;')
        outer.addWidget(heading)
        self.workspace = QMainWindow(self); self.workspace.setWindowFlags(Qt.WindowType.Widget)
        # No tabbed dock groups: the two panels must always occupy distinct slots.
        self.workspace.setDockOptions(QMainWindow.DockOption.AnimatedDocks)
        self.workspace.setDockNestingEnabled(False); outer.addWidget(self.workspace, 1)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.workspace.setCentralWidget(self.scroll)
        body = QWidget(); self.scroll.setWidget(body)
        layout = QVBoxLayout(body); layout.setContentsMargins(0,0,4,0); layout.setSpacing(8)
        self.deck_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight); self.deck_layout.setSpacing(8)
        layout.addLayout(self.deck_layout, 3)
        self.video_selection = VideoSelection()
        self.video_screen = VideoPanel()
        self.video_enabled = True
        self.title_mode = "timed"
        self.music_visual = MusicVisual(lambda: self.video_screen.handle(VideoPanel.MUSIC_SURFACE), self)
        self.music_visual.changed.connect(self._sync_video)
        self.decks = [Deck(name, lambda i=i: self.video_screen.handle(i))
                      for i, name in enumerate(('A', 'B'))]
        self.engine = TransitionEngine(self.decks)
        self.transition = TransitionPanel()
        self.deck_layout.addWidget(self.decks[0], 3)
        self.deck_layout.addWidget(self.transition, 2)
        self.deck_layout.addWidget(self.decks[1], 3)
        self.transition.mode_changed.connect(self._mode)
        self.transition.seconds_changed.connect(self._seconds)
        self.transition.enabled_changed.connect(self._enabled)
        self.transition.now_requested.connect(self._now)
        self.transition.video_changed.connect(self._video_enabled)
        self.transition.title_changed.connect(self._title_mode)
        self.waves = []
        for i, deck in enumerate(self.decks):
            wave = WaveLine('DECK ' + deck.name + ' · WAVEFORM', deck.wave)
            self.waves.append(wave); layout.addWidget(wave, 1)
            deck.wave.changed.connect(lambda i=i: self._mark_dirty(i))
            deck.position_changed.connect(lambda pos,dur,i=i: self._position(i,pos,dur))
            deck.user_action.connect(lambda action,i=i: self._user_action(i,action))
            deck.title_changed.connect(self._sync_video)
        self.video_dock = VideoDock(self.workspace)
        self.video_dock.setWidget(self.video_screen)
        self.workspace.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.video_dock)
        self.playlist = FloatingDock('PLAYLIST', self.workspace)
        self.playlist.setStyleSheet('QDockWidget { color: #f1dddd; font-weight: bold; border: 1px solid #744444; } QDockWidget::title { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #443333,stop:.49 #211515,stop:1 #2A0101); padding: 8px; }')
        self.video_dock.setStyleSheet(self.playlist.styleSheet())
        video_title = QWidget(); video_title.setStyleSheet('background: #2A0101;')
        video_title_layout = QHBoxLayout(video_title); video_title_layout.setContentsMargins(8,2,2,2)
        video_title_label = QLabel('VIDEO'); video_title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        video_title_layout.addWidget(video_title_label, 1)
        video_title_layout.addWidget(create_video_float(self.video_dock))
        video_title_layout.addWidget(create_video_fullscreen(self.video_dock))
        self.video_dock.setTitleBarWidget(video_title)
        title = QWidget(); title.setStyleSheet('background: #2A0101;')
        title_layout = QHBoxLayout(title); title_layout.setContentsMargins(8,2,2,2)
        title_label = QLabel('PLAYLIST'); title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        title_layout.addWidget(title_label, 1)
        self.playlist_timer = QTimer(self); self.playlist_timer.setSingleShot(True)
        self.queue = PlaylistController(self.decks, self.engine, self._schedule_playlist,
                                        lambda *tracks: self.playlist_panel.refresh_tracks(*tracks),
                                        lambda text: self.playlist_panel.message(text),
                                        Deck.missing_components)
        self.playlist_panel = PlaylistPanel(self.queue)
        title_layout.addWidget(playlist_save.create_button(self.playlist_panel.save_file))
        title_layout.addWidget(playlist_load.create_button(self.playlist_panel.load_file))
        title_layout.addWidget(create_button(self.playlist))
        self.playlist.setTitleBarWidget(title)
        self.playlist_timer.timeout.connect(self.queue.reconcile)
        self.engine.on_completed = self.queue.completed
        self.engine.allow_fallback = lambda source: not self.queue.owns(source)
        self.playlist.setWidget(self.playlist_panel)
        self.workspace.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.playlist)
        self.dock_layout = DockLayout(self.workspace, self.video_dock, self.playlist)
        for dock in (self.video_dock, self.playlist):
            dock.topLevelChanged.connect(self._dock_changed)
            dock.dockLocationChanged.connect(self._dock_changed)
        self.scroll.viewport().installEventFilter(self)
        # Only dirty waveform regions are updated; decoded samples are never re-read for animation.
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(40); self.timer.timeout.connect(self._refresh)
        self.reflow_timer = QTimer(self); self.reflow_timer.setSingleShot(True); self.reflow_timer.timeout.connect(self._reflow)
        self.reflow_timer.start(0)
        self.fade_timer = QTimer(self); self.fade_timer.setInterval(100)
        self.fade_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.fade_timer.timeout.connect(self._fade_tick)
        self._sync_transition()

    def _schedule_playlist(self):
        if not self.closed and not self.playlist_timer.isActive(): self.playlist_timer.start(0)

    def _mode(self, mode):
        self.engine.configure(mode=mode); self._sync_transition()

    def _seconds(self, seconds):
        self.engine.configure(seconds=seconds); self._sync_transition()

    def _enabled(self, enabled):
        self.engine.set_enabled(enabled); self._sync_transition(); self._schedule_playlist()

    def _now(self):
        self.engine.begin(manual=True); self._sync_transition()

    def _user_action(self, index, action):
        self.engine.user_action(index, action); self.queue.user_action(index, action); self._sync_transition()

    def _fade_tick(self):
        if self.closed: return
        was_active = self.engine.active is not None
        self.engine.tick(); self._sync_transition()
        if was_active and self.engine.active is None: self._schedule_playlist()

    def _sync_transition(self):
        if self.closed: return
        self.transition.sync(self.engine)
        self._sync_video()
        for i, overlay in enumerate(self.engine.overlays()):
            if self.waves[i].transition != overlay:
                self.waves[i].transition = overlay
                if overlay:
                    start,end,mode,role,active = overlay
                    name = dict(MODES)[mode].split(' – ',1)[0]
                    self.waves[i].setToolTip(f'{"Aktiv" if active else "Geplant"} · {name} · {"Ausblenden" if role==0 else "Einblenden"}\n{start:.2f}–{end:.2f} s · {end-start:.2f} s')
                else: self.waves[i].setToolTip('')
                self._mark_dirty(i)
        if self.engine.active and not self.engine.active.started:
            if not self.fade_timer.isActive(): self.fade_timer.start()
        else: self.fade_timer.stop()

    def _video_enabled(self, enabled):
        self.video_enabled = enabled
        for deck in self.decks:
            deck.set_video_enabled(enabled)
        self._sync_video()

    def _title_mode(self, mode):
        self.title_mode = mode
        self._sync_video()

    def _sync_video(self):
        if self.closed: return
        active = self.video_selection.select([d.state for d in self.decks], self.engine.active,
                                             [d.position for d in self.decks])
        deck = self.decks[active] if active is not None else None
        music = deck is not None and deck.has_music
        preload = any(d.has_music and d.state not in ('empty', 'error', 'ended') for d in self.decks)
        self.music_visual.sync(self.video_enabled, deck.state if music else None, preload=preload)
        if deck is not None and deck.has_video:
            self.video_screen.show_deck(active if self.video_enabled else None, 'black')
        elif music and self.video_enabled and self.music_visual.ready:
            self.video_screen.show_deck(VideoPanel.MUSIC_SURFACE)
        elif music or (deck is None and any(d.has_music for d in self.decks)):
            self.video_screen.show_deck(None, 'music')
        elif not self.video_enabled:
            self.video_screen.show_deck(None, 'black')
        else:
            self.video_screen.show_deck(None)
        frame = badge_frame(self.title_mode, deck.state, deck.position) if deck is not None else None
        self.video_screen.show_title(deck.title_info if deck is not None else '', frame)
        tip = self.music_visual.message if music else ''
        if self.video_screen.toolTip() != tip:
            self.video_screen.setToolTip(tip)

    def _position(self, index, position, duration):
        wave = self.waves[index]
        if (wave.position, wave.duration) != (position, duration):
            wave.position = position; wave.duration = duration
            self._mark_dirty(index)
        if hasattr(self, 'queue'): self.queue.observe(index)
        self._fade_tick()

    def _mark_dirty(self, index):
        if self.closed: return
        self.dirty.add(index)
        if not self.timer.isActive(): self.timer.start()

    def _refresh(self):
        if self.closed: return
        if self.isVisible() and not self.window().isMinimized():
            for i in self.dirty: self.waves[i].update()
        self.dirty.clear()

    def _dock_changed(self, *_):
        if self.closed or self.dock_layout.arranging: return
        self.dock_layout.invalidate()
        if hasattr(self, 'reflow_timer'): self.reflow_timer.start(0)

    def _reflow(self):
        if self.closed: return
        self.dock_layout.reflow()
        direction = QBoxLayout.Direction.LeftToRight if self.scroll.viewport().width() >= sum(widget.minimumWidth() for widget in (*self.decks, self.transition)) + 2*self.deck_layout.spacing() + 4 else QBoxLayout.Direction.TopToBottom
        if self.deck_layout.direction() != direction: self.deck_layout.setDirection(direction)

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            if hasattr(self, 'reflow_timer'): self.reflow_timer.start(0)
        return super().eventFilter(watched,event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self,'reflow_timer'): self.reflow_timer.start(0)

    def stop_tasks(self):
        if self.closed: return
        self.closed = True; self.timer.stop(); self.reflow_timer.stop(); self.fade_timer.stop()
        self.playlist_timer.stop(); self.queue.shutdown()
        self.engine.cancel()
        for deck in self.decks: deck.stop_tasks()
        self.music_visual.stop()
        self.video_screen.show_title('', None)
        self.video_screen.show_deck(None)
        self.video_dock.shutdown()
        self.playlist.shutdown()
