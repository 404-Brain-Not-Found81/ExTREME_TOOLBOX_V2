import struct
import sys
from PySide6.QtCore import Qt, QSignalBlocker, QProcess
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,QListWidgetItem,QSlider,QSplitter,QWidget,QScrollArea
from app.ui.widgets.metal_button import MetalButton
from .crop_canvas import CropCanvas
from app.config import ROOT


class CropDialog(QDialog):
    def __init__(self,page,paths):
        super().__init__(page); self.setObjectName('settingsDialog'); self.setWindowTitle('ZUSCHNEIDEN')
        area = page.screen().availableGeometry(); self.resize(min(1100,area.width()),min(760,area.height()))
        self.paths = paths; self.draft = {p:page.cards[p].crop for p in paths}; self.original = self.draft.copy()
        self.current = None; self.loading = False; self.changes = {}
        self.requested = self.running_row = None; self.generation = 0; self.running_generation = -1; self.closing = False
        self.preview_process = QProcess(self); self.preview_process.setWorkingDirectory(str(ROOT))
        self.preview_process.setProgram(sys.executable)
        self.preview_process.finished.connect(self.preview_finished); self.preview_process.errorOccurred.connect(self.preview_error)
        self.preview_process.started.connect(self.preview_started)
        root = QVBoxLayout(self); self.split = QSplitter(); root.addWidget(self.split,1)
        self.list = QListWidget(); self.list.setMinimumWidth(120); self.split.addWidget(self.list)
        for p in paths:
            item = QListWidgetItem(page.cards[p].name.text()); item.setToolTip(str(p)); self.list.addItem(item)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumSize(0,0)
        panel = QWidget(); layout = QVBoxLayout(panel); scroll.setWidget(panel); self.split.addWidget(scroll); self.split.setStretchFactor(1,1)
        note = QLabel('Rahmen ziehen oder an den acht Griffen ändern. Rechts ziehen oder BILD VERSCHIEBEN aktivieren, um das Foto im Rahmen zu positionieren.'); note.setWordWrap(True); layout.addWidget(note)
        self.canvas = CropCanvas(); layout.addWidget(self.canvas,1)
        self.width_slider = self.add_slider(layout,'Breite'); self.height_slider = self.add_slider(layout,'Höhe')
        self.dimensions = QLabel(); layout.addWidget(self.dimensions)
        row = QHBoxLayout(); self.pan = MetalButton('BILD VERSCHIEBEN','move'); self.pan.setCheckable(True); self.pan.setProperty('choice',True); self.pan.setMinimumHeight(44); self.pan.setMinimumWidth(0); self.pan.toggled.connect(self.set_pan); row.addWidget(self.pan)
        self.reset = MetalButton('RAHMEN ZURÜCKSETZEN','restore'); self.reset.clicked.connect(self.reset_frame); self.reset.setProperty('imageAction',True); self.reset.setMinimumHeight(44); self.reset.setMinimumWidth(0); row.addWidget(self.reset); layout.addLayout(row)
        self.save_button = MetalButton('SPEICHERN','save'); self.save_button.clicked.connect(self.save); root.addWidget(self.save_button)
        cancel = MetalButton('ABBRECHEN','close'); cancel.clicked.connect(self.reject); root.addWidget(cancel)
        self.canvas.changed.connect(self.sync); self.list.currentRowChanged.connect(self.load_image)
        self.width_slider.valueChanged.connect(self.resize_frame); self.height_slider.valueChanged.connect(self.resize_frame)
        self.list.setCurrentRow(0)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'split'):
            direction = Qt.Orientation.Horizontal if self.width() >= 700 else Qt.Orientation.Vertical
            if self.split.orientation() != direction: self.split.setOrientation(direction)

    @staticmethod
    def add_slider(layout,text):
        row = QHBoxLayout(); row.addWidget(QLabel(text)); slider = QSlider(Qt.Orientation.Horizontal); slider.setRange(1,1); row.addWidget(slider,1); layout.addLayout(row); return slider

    def set_pan(self, checked): self.canvas.pan_mode = checked

    def load_image(self,row):
        if not 0 <= row < len(self.paths): return
        self.requested = row; self.generation += 1; self.current = None; self.loading = True
        self.canvas.clear(); self.enable_editor(False); self.dimensions.setText('Vorschau wird geladen …')
        if self.preview_process.state() != QProcess.ProcessState.NotRunning:
            self.preview_process.kill()
        else: self.start_preview()

    def enable_editor(self, enabled):
        for control in (self.canvas,self.width_slider,self.height_slider,self.reset,self.pan):
            control.setEnabled(enabled)

    def start_preview(self):
        if self.closing or self.requested is None: return
        self.running_row = self.requested; self.running_generation = self.generation
        self.preview_process.setArguments(['-s','-B','-m','app.tools.images.crop_preview_entry',str(self.paths[self.running_row])])
        self.preview_process.start()

    def preview_started(self):
        if self.closing or self.running_generation != self.generation: self.preview_process.kill()

    def preview_error(self,error):
        if error == QProcess.ProcessError.FailedToStart and not self.closing:
            if self.running_generation != self.generation: self.start_preview()
            else: self.loading = False; self.dimensions.setText(self.preview_process.errorString())

    def preview_finished(self,code,status):
        data = bytes(self.preview_process.readAllStandardOutput()); error = bytes(self.preview_process.readAllStandardError())
        if self.closing: return
        if self.running_generation != self.generation:
            self.start_preview(); return
        try:
            if code or status != QProcess.ExitStatus.NormalExit or len(data)<9:
                raise ValueError(error.decode('utf-8',errors='replace') or 'Vorschau konnte nicht geladen werden.')
            path = self.paths[self.running_row]; size = struct.unpack('>II',data[:8])
            self.width_slider.setRange(1,size[0]); self.height_slider.setRange(1,size[1]); self.current = path
            self.canvas.set_image(size,data[8:],self.draft[path]); self.enable_editor(True)
        except Exception as exc:
            self.current = None; self.canvas.clear(); self.enable_editor(False); self.dimensions.setText(str(exc))
        finally: self.loading = False

    def done(self,result):
        self.closing = True
        if self.preview_process.state() != QProcess.ProcessState.NotRunning:
            self.preview_process.kill(); self.preview_process.waitForFinished(-1)
        super().done(result)

    def sync(self,box):
        if self.current is None: return
        l,t,r,b = box; width,height = r-l,b-t
        with QSignalBlocker(self.width_slider), QSignalBlocker(self.height_slider):
            self.width_slider.setValue(width); self.height_slider.setValue(height)
        self.dimensions.setText(f'{width} × {height} px · X: {l} · Y: {t}')
        self.draft[self.current] = None if box == (0,0,*self.canvas.size_px) else box

    def resize_frame(self,*_):
        if not self.loading and self.current is not None: self.canvas.set_dimensions(self.width_slider.value(),self.height_slider.value())

    def reset_frame(self):
        if self.current is not None: self.canvas.set_dimensions(*self.canvas.size_px)

    def save(self):
        self.changes = {path:box for path,box in self.draft.items() if box != self.original[path]}; self.accept()
