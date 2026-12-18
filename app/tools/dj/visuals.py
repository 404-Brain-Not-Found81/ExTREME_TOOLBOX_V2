"""Resolution-independent metallic DJ platter and actual-audio timeline."""
import math
from .transition_curves import gains
from PySide6.QtCore import Qt, QPointF, QRectF, QLineF
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient, QRadialGradient, QBrush, QPolygonF
from PySide6.QtWidgets import QWidget, QSizePolicy


def seconds_text(seconds):
    whole = max(0, int(seconds))
    minutes, sec = divmod(whole, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours}:{minutes:02d}:{sec:02d}' if hours else f'{minutes:02d}:{sec:02d}'


def tick_interval(duration, width):
    raw = max(1., duration / max(1, width // 78))
    scale = 10 ** math.floor(math.log10(raw))
    return next(scale*m for m in (1, 2, 5, 10) if scale*m >= raw)


class Platter(QWidget):
    def __init__(self, label, parent=None):
        super().__init__(parent)
        self.label = label; self.angle = 0.; self.playing = False; self.loaded = False
        self.setMinimumSize(125, 145)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width()/2, self.height()/2)
        size = min(self.width()-12, self.height()-12) / 2
        p.scale(size/100, size/100)
        # Machined outer ring with individual strobe marks.
        metal = QLinearGradient(-90,-100,95,100)
        for x,c in [(0,'#1c1919'),(.18,'#8e8585'),(.36,'#333030'),(.5,'#b3a5a5'),(.68,'#242020'),(1,'#615050')]: metal.setColorAt(x,QColor(c))
        p.setPen(QPen(QColor('#b36b6b'),1)); p.setBrush(QBrush(metal)); p.drawEllipse(QRectF(-99,-99,198,198))
        p.setPen(QPen(QColor('#d28a8a' if self.playing else '#564747'),1.8))
        for i in range(60):
            a = math.radians(i*6)
            p.drawLine(QPointF(91*math.cos(a),91*math.sin(a)),QPointF(96*math.cos(a),96*math.sin(a)))
        p.rotate(self.angle)
        vinyl = QRadialGradient(-12,-19,115)
        vinyl.setColorAt(0,QColor('#454040')); vinyl.setColorAt(.55,QColor('#111010')); vinyl.setColorAt(1,QColor('#292121'))
        p.setBrush(QBrush(vinyl)); p.setPen(QPen(QColor('#0a0808'),2)); p.drawEllipse(QRectF(-88,-88,176,176))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for r in range(37,87,4):
            p.setPen(QPen(QColor('#332b2b' if r%8 else '#514343'),.7)); p.drawEllipse(QRectF(-r,-r,r*2,r*2))
        p.setPen(QPen(QColor('#afa1a1'),2)); p.drawArc(QRectF(-75,-75,150,150),36*16,50*16)
        p.setPen(QPen(QColor('#e84848' if self.playing else '#824040'),3)); p.drawArc(QRectF(-80,-80,160,160),195*16,36*16)
        label = QRadialGradient(-7,-9,45); label.setColorAt(0,QColor('#b33b3b')); label.setColorAt(1,QColor('#2A0101'))
        p.setBrush(QBrush(label)); p.setPen(QPen(QColor('#b56a6a'),1.2)); p.drawEllipse(QRectF(-34,-34,68,68))
        p.setPen(QColor('#f0d7d7')); font=p.font(); font.setPixelSize(14); font.setBold(True); p.setFont(font)
        p.drawText(QRectF(-30,-25,60,21),Qt.AlignmentFlag.AlignCenter,self.label)
        p.setBrush(QColor('#c2b9b9')); p.setPen(QPen(QColor('#332727'),1)); p.drawEllipse(QRectF(-4,-4,8,8))
        p.end()


class WaveLine(QWidget):
    def __init__(self, name, model, parent=None):
        super().__init__(parent)
        self.name = name; self.model = model; self.position = 0.; self.duration = 0.
        self.transition = None
        self.setMinimumHeight(115)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        w,h = self.width(),self.height()
        bg = QLinearGradient(0,0,0,h); bg.setColorAt(0,QColor('#241a1a')); bg.setColorAt(1,QColor('#0b0808'))
        p.fillRect(self.rect(),QBrush(bg)); p.setPen(QColor('#694040')); p.drawRect(0,0,w-1,h-1)
        x0=12; x1=max(x0+1,w-12); top=30; bottom=max(top+1,h-24); mid=(top+bottom)/2; height=(bottom-top)/2
        duration = self.duration or self.model.duration
        p.setPen(QColor('#f1dddd'))
        time_label=f'{seconds_text(self.position)} / {seconds_text(duration)}'
        time_width=p.fontMetrics().horizontalAdvance(time_label)+8
        title_width=max(1,w-20-time_width)
        p.drawText(QRectF(10,4,title_width,22),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,p.fontMetrics().elidedText(self.name,Qt.TextElideMode.ElideRight,title_width))
        p.drawText(QRectF(max(10,w-10-time_width),4,time_width,22),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,time_label)
        p.setPen(QColor('#684040')); p.drawLine(QLineF(x0,mid,x1,mid))
        if duration > 0:
            span=x1-x0; step=tick_interval(duration,span); t=0.
            while t<=duration:
                x=x0+span*t/duration
                p.setPen(QColor('#352525')); p.drawLine(QLineF(x,top,x,bottom))
                p.setPen(QColor('#b7a3a3'))
                p.drawText(QRectF(max(x0,min(x-25,x1-50)),bottom+2,50,20),Qt.AlignmentFlag.AlignCenter,seconds_text(t))
                t+=step
            overlay = self.transition
            if overlay:
                begin, end, mode, role, active = overlay
                begin=max(0.,min(duration,begin)); end=max(begin,min(duration,end))
                left=x0+span*begin/duration; right=x0+span*end/duration
                color=QColor('#f6b55e' if role==0 else '#62dbc7')
                tint=QColor(color); tint.setAlpha(63 if active else 32)
                p.fillRect(QRectF(left,top,max(1.,right-left),bottom-top),tint)
                p.setPen(QPen(color,1,Qt.PenStyle.SolidLine if active else Qt.PenStyle.DashLine))
                p.drawLine(QLineF(left,top,left,bottom)); p.drawLine(QLineF(right,top,right,bottom))
            env=self.model.envelope
            if env is not None:
                # Display bins are placed by decoded sample time, never stretched to loaded percentage.
                lines=[]; pixel=-1; low=high=0.; draw_x=0.
                for i,(lo,hi) in enumerate(env.bins):
                    if i*env.step >= duration: break
                    t=min((i+.5)*env.step, duration)
                    x=x0+span*t/duration; col=int(x)
                    if col!=pixel:
                        if pixel>=0: lines.append(QLineF(draw_x,mid-high*height,draw_x,mid-low*height))
                        pixel=col; low=lo; high=hi; draw_x=x
                    else: low=min(low,lo); high=max(high,hi)
                if pixel>=0: lines.append(QLineF(draw_x,mid-high*height,draw_x,mid-low*height))
                if lines:
                    p.setPen(QPen(QColor('#de5353'),1)); p.drawLines(lines)
            if overlay:
                # The exact same gain curve drives the mix and the visible envelope.
                points=QPolygonF([QPointF(left+(right-left)*i/32, bottom-(bottom-top)*gains(mode,i/32)[role]) for i in range(33)])
                p.setPen(QPen(color,2,Qt.PenStyle.SolidLine if active else Qt.PenStyle.DashLine))
                p.drawPolyline(points)
            x=x0+span*min(1.,max(0.,self.position/duration))
            p.setPen(QPen(QColor('#fff2e4'),2)); p.drawLine(QLineF(x,top-3,x,bottom+1))
        else:
            p.setPen(QColor('#8e7777')); p.drawText(QRectF(x0,top,x1-x0,bottom-top),Qt.AlignmentFlag.AlignCenter,'Keine Datei geladen')
        p.end()
