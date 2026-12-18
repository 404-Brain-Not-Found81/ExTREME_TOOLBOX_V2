"""Native metallic MP3 editor using the LETZ FETZ sample-based engine."""
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtCore import Qt, QThread, Signal, QStandardPaths, QUrl, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QPixmap, QDesktopServices
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFrame, QFileDialog, QDoubleSpinBox, QProgressBar, QSlider, QScrollArea
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from app.tools.web.widgets import NativePage, label, status_label, bar, error
from app.tools.mp4.page import CONVERTER_STYLE, action, band
from app.tools.mp4.engine import executables, fallback_cover
from . import engine
from .media import ProcessScope

class Tools:
    def __init__(self): self.paths=dict(zip(('ffmpeg','ffprobe'),executables()))
    def exe(self,name): return self.paths[name]

class Job(QThread):
    result=Signal(object); failed=Signal(str); progress=Signal(int)
    def __init__(self,parent,func): super().__init__(parent); self.func=func; self.scope=ProcessScope()
    def run(self):
        try:
            with self.scope:
                result=self.func(self.progress.emit); self.scope.check(); self.result.emit(result)
        except Exception as exc: self.failed.emit(str(exc))

class Wave(QWidget):
    changed=Signal(str,int)
    def __init__(self):
        super().__init__(); self.setMinimumHeight(190); self.info=None; self.a=self.b=self.cursor=0; self.drag=None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    def paintEvent(self,event):
        p=QPainter(self); w=self.width(); h=self.height(); p.fillRect(self.rect(),QColor('#120c0c'))
        if not self.info:
            p.setPen(QColor('#baaaaa')); p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,'MP3 auswählen – Wellenform erscheint hier'); return
        total=self.info['frames']; x=lambda n:n*w/total
        p.fillRect(int(x(self.a)),0,max(1,int(x(self.b)-x(self.a))),h,QColor('#482020'))
        p.setPen(QPen(QColor('#d89999'),1)); mid=h/2
        for i,(lo,hi) in enumerate(self.info['peaks']):
            at=x(i*self.info['block']); p.drawLine(QPointF(at,mid-hi/32768*mid),QPointF(at,mid-lo/32768*mid))
        for n,color in ((self.a,'#ffb6b6'),(self.b,'#ffb6b6'),(self.cursor,'#ffffff')):
            p.setPen(QPen(QColor(color),2)); p.drawLine(QPointF(x(n),0),QPointF(x(n),h))
    def sample(self,event): return max(0,min(self.info['frames'],round(event.position().x()/max(1,self.width())*self.info['frames'])))
    def mousePressEvent(self,event):
        if not self.info or event.button()!=Qt.MouseButton.LeftButton: return
        n=self.sample(event); tolerance=self.info['frames']*12/max(1,self.width()); candidates=[(abs(n-self.a),'a'),(abs(n-self.b),'b')]; dist,which=min(candidates)
        self.drag=which if dist<=tolerance else 'cursor'; self.changed.emit(self.drag,n)
    def mouseMoveEvent(self,event):
        if self.drag and self.info: self.changed.emit(self.drag,self.sample(event))
    def mouseReleaseEvent(self,event): self.drag=None
    def keyPressEvent(self,event):
        if not self.info: return
        key=event.key(); step=max(1,self.info['rate']//10)
        if key in (Qt.Key.Key_Left,Qt.Key.Key_Right):
            which='a' if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 'b' if event.modifiers() & Qt.KeyboardModifier.ControlModifier else 'cursor'
            self.changed.emit(which,getattr(self,which)+(-step if key==Qt.Key.Key_Left else step))
        else: super().keyPressEvent(event)

class TrimmerPage(NativePage):
    def __init__(self):
        super().__init__(); self.setStyleSheet(CONVERTER_STYLE); self.info=None; self.path=None; self.job=None; self.preview_dir=None; self.play_origin=0; self.mode=None; self.closing=False; self.pending_seek=None
        desktop=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        self.folder=Path(desktop)/'MP3_TRIMMED' if desktop else Path.home()/'Desktop'/'MP3_TRIMMED'
        self.player=QMediaPlayer(self); self.audio=QAudioOutput(self); self.player.setAudioOutput(self.audio); self.player.positionChanged.connect(self.position); self.player.mediaStatusChanged.connect(self.media_status); self.player.errorOccurred.connect(self.play_error)
        root=QVBoxLayout(self); self.heading(root,'MP3_TRIMMER','MP3  |  SAMPLEGENAUER SCHNITT · AUDIOVORSCHAU · ID3','audio')
        scroll=QScrollArea(); scroll.setWidgetResizable(True); root.addWidget(scroll,1); body=QWidget(); scroll.setWidget(body); layout=QVBoxLayout(body)
        band(layout,'01 / QUELLE','MP3 auswählen'); self.select_btn=action('MP3 öffnen','upload',self.select); bar(layout,self.select_btn,action('Zielordner öffnen','folder',self.open_folder))
        row=QHBoxLayout(); self.cover=label(); self.cover.setFixedSize(110,110); row.addWidget(self.cover); self.source=label('Keine MP3 ausgewählt'); row.addWidget(self.source,1); layout.addLayout(row)
        band(layout,'02 / SCHNITTBEREICH','Wellenform und Schnittmarken'); self.wave=Wave(); self.wave.changed.connect(self.mark); layout.addWidget(self.wave)
        self.seek=QSlider(Qt.Orientation.Horizontal); self.seek.valueChanged.connect(lambda n:self.mark('cursor',round(n*self.info['frames']/max(1,self.seek.maximum()))) if self.info else None); layout.addWidget(self.seek)
        times=QHBoxLayout(); self.start=QDoubleSpinBox(); self.end=QDoubleSpinBox()
        for title,field,which in [('START (s)',self.start,'a'),('ENDE (s)',self.end,'b')]:
            field.setDecimals(9); field.setKeyboardTracking(False); field.valueChanged.connect(lambda v,k=which:self.time_mark(k,v)); times.addWidget(label(title)); times.addWidget(field,1)
        layout.addLayout(times); self.detail=label(''); layout.addWidget(self.detail); layout.addWidget(label('Schnittmarken ziehen · Pfeiltasten: Cursor · Umschalt/Pfeil: Start · Strg/Pfeil: Ende'))
        self.play_all=action('Alles abspielen','play',lambda:self.play(False)); self.play_range=action('Bereich abspielen','play',lambda:self.play(True)); self.stop_btn=action('Stopp / Abbrechen','stop',self.cancel); self.reset_btn=action('Zurücksetzen','restore',self.reset); bar(layout,self.play_all,self.play_range,self.stop_btn,self.reset_btn)
        band(layout,'03 / EXPORT','MP3 speichern'); layout.addWidget(label(str(self.folder))); self.export_btn=action('MP3 schneiden & speichern','save',self.export); bar(layout,self.export_btn); self.progress=QProgressBar(); self.progress.setRange(0,100); layout.addWidget(self.progress); self.status=status_label('Bereit'); layout.addWidget(self.status); self.output=label(''); layout.addWidget(self.output); layout.addStretch(); self.refresh()
    def refresh(self):
        idle=self.job is None; ready=idle and self.info is not None and self.mode is None
        self.select_btn.setEnabled(idle and self.mode is None)
        for w in (self.wave,self.seek,self.start,self.end,self.play_all,self.play_range,self.reset_btn): w.setEnabled(ready)
        self.stop_btn.setEnabled(self.mode is not None or not idle)
        self.export_btn.setEnabled(ready and self.wave.b-self.wave.a>=self.info['minimum_frames'])
    def launch(self,func,done):
        self.job=Job(self,func); self.job.result.connect(done); self.job.failed.connect(self.failure); self.job.progress.connect(self.progress.setValue); self.job.finished.connect(self.finished); self.refresh(); self.job.start()
    def finished(self):
        job=self.job; self.job=None
        if job: job.deleteLater()
        self.progress.setRange(0,100); self.refresh()
    def failure(self,msg):
        self.mode=None; self.status.setText(msg); self.clear_preview(); self.refresh()
    def select(self):
        path,_=QFileDialog.getOpenFileName(self,'MP3 öffnen','','MP3 (*.mp3)')
        if not path: return
        self.info=None; self.wave.info=None; self.wave.update(); self.path=Path(path); self.source.setText(self.path.name); self.cover.clear(); self.output.clear(); self.progress.setRange(0,0); self.status.setText('Analysiere Audiosamples …'); self.launch(lambda _:engine.analyze(Tools(),self.path),self.loaded)
    def loaded(self,info):
        self.info=info; self.wave.info=info; self.wave.a=0; self.wave.b=info['frames']; self.wave.cursor=0
        for field in (self.start,self.end): field.blockSignals(True); field.setRange(0,info['duration']); field.setSingleStep(1/info['rate']); field.blockSignals(False)
        self.seek.setRange(0,min(info['frames'],2147483647)); self.source.setText(f"{info['title']}\n{self.path.name}\n{info['rate']} Hz · {info['channels']} Kanal/Kanäle")
        pix=QPixmap(); pix.loadFromData(info['cover'] or fallback_cover()); self.cover.setPixmap(pix.scaled(110,110,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)); self.sync(); self.status.setText('Schnittbereich auswählen.'); self.progress.setRange(0,100); self.progress.setValue(0)
    def time_mark(self,which,value):
        if self.info: self.mark(which,round(value*self.info['rate']))
    def mark(self,which,n):
        if not self.info or self.job or self.mode: return
        if which=='a': self.wave.a=max(0,min(self.wave.b-1,n))
        elif which=='b': self.wave.b=min(self.info['frames'],max(self.wave.a+1,n))
        else: self.wave.cursor=max(0,min(self.info['frames'],n))
        self.sync(); self.refresh()
    def sync(self):
        r=self.info['rate']
        for field,n in ((self.start,self.wave.a),(self.end,self.wave.b),(self.seek,self.wave.cursor)):
            field.blockSignals(True); field.setValue(round(n*self.seek.maximum()/self.info['frames']) if field is self.seek else n/r); field.blockSignals(False)
        self.detail.setText(f'Auswahl: {(self.wave.b-self.wave.a)/r:.3f} s | Position: {self.wave.cursor/r:.3f} s | Gesamt: {self.info["duration"]:.3f} s'); self.wave.update()
    def reset(self): self.wave.a=0; self.wave.b=self.info['frames']; self.wave.cursor=0; self.sync(); self.refresh()
    def play(self,range_only):
        a=self.wave.a if range_only else self.wave.cursor; b=self.wave.b if range_only else self.info['frames']; a=0 if a>=b and not range_only else a
        self.mode='range' if range_only else 'full'; self.play_origin=a
        # Decode an exact preview into a private, temporary WAV; never reuse it.
        if not range_only:
            self.play_origin=0; self.pending_seek=round(a*1000/self.info['rate']); self.player.setSource(QUrl.fromLocalFile(str(self.path))); self.player.play(); self.status.setText('Audiovorschau läuft.'); self.refresh(); return
        self.preview_dir=TemporaryDirectory(prefix='extreme-preview-'); path=Path(self.preview_dir.name)/'preview.wav'; self.status.setText('Audiovorschau wird vorbereitet …'); self.progress.setRange(0,0)
        def prepare(_):
            with path.open('wb') as f: engine.stream_preview(Tools(),self.path,self.info,a,b,lambda _:None,f.write)
            return path
        self.launch(prepare,self.preview_ready)
    def preview_ready(self,path):
        if self.closing: return
        self.player.setSource(QUrl.fromLocalFile(str(path))); self.player.play(); self.status.setText('Audiovorschau läuft.')
    def position(self,ms):
        if self.mode and self.info:
            self.wave.cursor=min(self.info['frames'],self.play_origin+round(ms*self.info['rate']/1000)); self.sync()
    def media_status(self,status):
        if self.pending_seek is not None and status in (QMediaPlayer.MediaStatus.LoadedMedia,QMediaPlayer.MediaStatus.BufferedMedia):
            seek=self.pending_seek; self.pending_seek=None; self.player.setPosition(seek)
        if status==QMediaPlayer.MediaStatus.EndOfMedia and self.mode: self.stop_preview(False)
    def play_error(self,*args):
        if self.mode: self.stop_preview(False); self.status.setText(self.player.errorString())
    def clear_preview(self):
        if self.preview_dir: self.preview_dir.cleanup(); self.preview_dir=None
    def cancel(self):
        if self.job: self.job.scope.cancel(); self.status.setText("Abbruch läuft …")
        else: self.stop_preview()
    def stop_preview(self,reset=True):
        self.mode=None; self.pending_seek=None; self.player.stop(); self.player.setSource(QUrl()); self.clear_preview()
        if reset and self.info: self.wave.cursor=0; self.sync()
        self.status.setText('Stopp'); self.refresh()
    def export(self):
        a,b=self.wave.a,self.wave.b; self.progress.setValue(0); self.status.setText('MP3 wird samplegenau geschnitten …'); self.output.clear()
        self.launch(lambda progress:engine.export(Tools(),self.path,self.info,a,b,fallback_cover(),lambda n:progress(int(n)),self.folder),self.exported)
    def exported(self,path): self.progress.setValue(100); self.status.setText('MP3 erfolgreich gespeichert.'); self.output.setText(str(path))
    def open_folder(self):
        try: self.folder.mkdir(parents=True,exist_ok=True); QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))
        except OSError as exc: error(self,exc)
    def stop_tasks(self):
        self.closing=True
        if self.job: self.job.scope.cancel(); self.job.wait()
        self.stop_preview(False)
