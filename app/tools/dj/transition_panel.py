"""Metallic transition controls: square icon-only buttons and an explicit time slider."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QSlider, QButtonGroup, QSizePolicy
from app.ui.buttons.dj import transition_mode, transition_toggle, transition_now, video_toggle, title_toggle
from .transition_curves import MODES


class TransitionPanel(QFrame):
    mode_changed = Signal(str)
    seconds_changed = Signal(int)
    enabled_changed = Signal(bool)
    now_requested = Signal()
    video_changed = Signal(bool)
    title_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName('djTransition')
        self.setStyleSheet('QFrame#djTransition { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #393030,stop:.36 #1b1515,stop:1 #2A0101); border: 1px solid #865050; }')
        self.setMinimumWidth(166)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self); layout.setContentsMargins(8,8,8,8); layout.setSpacing(6)
        title = QLabel('ÜBERGANG'); title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet('font-size: 15px; font-weight: bold; color: #ffe2e2;'); layout.addWidget(title)
        actions = QHBoxLayout(); actions.setSpacing(5)
        self.toggle = transition_toggle.create_button(); self.now = transition_now.create_button()
        actions.addWidget(self.toggle,1); actions.addWidget(self.now,1); layout.addLayout(actions)
        self.toggle.toggled.connect(self.enabled_changed.emit)
        self.now.clicked.connect(lambda checked=False: self.now_requested.emit())
        grid = QGridLayout(); grid.setSpacing(4); layout.addLayout(grid)
        self.mode_group = QButtonGroup(self); self.mode_group.setExclusive(True)
        self.modes = {}
        for i, (mode, description) in enumerate(MODES):
            button = transition_mode.create_button(mode, description)
            self.modes[mode] = button; self.mode_group.addButton(button)
            grid.addWidget(button, i//3, i%3)
            button.clicked.connect(lambda checked=False, mode=mode: self.mode_changed.emit(mode))
        self.modes['linear'].setChecked(True)
        self.mode_label = QLabel(''); self.mode_label.setWordWrap(True); self.mode_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mode_label.setStyleSheet('color: #f0c4c4; font-weight: bold;'); layout.addWidget(self.mode_label)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(1,20); self.slider.setValue(5); self.slider.setSingleStep(1); self.slider.setPageStep(1)
        self.slider.setAccessibleName('Übergangszeit in Sekunden'); self.slider.setToolTip('Übergangszeit: 1–20 Sekunden')
        self.slider.setStyleSheet('QSlider::groove:horizontal { background: #100909; border: 1px solid #744444; height: 7px; } QSlider::sub-page:horizontal { background: #a63c3c; } QSlider::handle:horizontal { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #c19696,stop:.5 #5d3030,stop:1 #2A0101); border: 1px solid #bd7777; width: 15px; margin: -5px 0; } QSlider::handle:horizontal:disabled { background: #454545; border-color: #555555; } QSlider::sub-page:horizontal:disabled { background: #454545; }')
        self.slider.valueChanged.connect(self.seconds_changed.emit)
        self.time_label = QLabel('5 s'); self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setStyleSheet('color: #fff0e8; font-weight: bold;'); layout.addWidget(self.time_label); layout.addWidget(self.slider)
        limits = QHBoxLayout(); limits.addWidget(QLabel('1 s')); limits.addStretch(); limits.addWidget(QLabel('20 s')); layout.addLayout(limits)
        self.status = QLabel(''); self.status.setWordWrap(True); self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet('color: #d7b6b6;'); layout.addWidget(self.status)
        legend = QLabel('Ausblenden / Einblenden'); legend.setAlignment(Qt.AlignmentFlag.AlignCenter)
        legend.setWordWrap(True); legend.setStyleSheet('font-size: 11px; color: #d7b6b6;')
        legend.setText('<span style="color:#f6b55e">Ausblenden</span> / <span style="color:#62dbc7">Einblenden</span>')
        layout.addWidget(legend); layout.addStretch(1)
        self.video_toggle = video_toggle.create_button()
        self.video_toggle.toggled.connect(self.video_changed.emit)
        layout.addWidget(self.video_toggle)
        self.title_toggle = title_toggle.create_button()
        self.title_all = title_toggle.create_button(persistent=True)
        layout.addWidget(self.title_toggle)
        layout.addWidget(self.title_all)
        self.title_toggle.toggled.connect(self._title_toggled)
        self.title_all.toggled.connect(self._title_all_toggled)
        self.now.setEnabled(False)

    def _title_toggled(self, checked):
        if checked:
            # Clear ALL atomically before emitting the new mode.
            previous = self.title_all.blockSignals(True)
            self.title_all.setChecked(False)
            self.title_all.blockSignals(previous)
        self.title_all.setEnabled(not checked)
        self.title_changed.emit('timed' if checked else 'off')

    def _title_all_toggled(self, checked):
        if not self.title_toggle.isChecked():
            self.title_changed.emit('all' if checked else 'off')

    def sync(self, engine):
        available = engine.enabled and engine.active is None
        self.toggle.setEnabled(True)
        for button in self.modes.values(): button.setEnabled(available)
        self.slider.setEnabled(available)
        self.now.setEnabled(available and engine.pair(manual=True) is not None)
        label = dict(MODES)[engine.mode].split(' – ', 1)[0]
        if self.mode_label.text() != label: self.mode_label.setText(label)
        text = f'{engine.seconds} s'
        if self.time_label.text() != text: self.time_label.setText(text)
        if not engine.enabled: status = 'DEAKTIVIERT'
        elif engine.active: status = engine.message
        elif engine.message: status = engine.message
        elif engine.pair(): status = 'BEREIT · AUTO / NOW'
        elif engine.pair(manual=True): status = 'BEREIT · NOW'
        else: status = 'Zwei Medien laden · ein Deck starten'
        if self.status.text() != status: self.status.setText(status)
