from PySide6.QtCore import Qt, QRectF, QSize, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QColor, QPainter, QLinearGradient, QFont, QPen, QFontMetrics
from PySide6.QtWidgets import QPushButton
from .icons import draw_icon
from .tool_badge import badge_rect, paint_tool_badge


class MetalButton(QPushButton):
    def __init__(self, label, icon, *, compact=False, lines=None, parent=None):
        super().__init__(label, parent)
        self.icon_name = icon
        self.compact = compact
        self.lines = lines
        self.level = 0.0
        self.tool_badge = ""
        self.badge_phase = 0.0
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setMinimumHeight(36)
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(145)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self._set_level)
        self.pressed.connect(lambda: self._animate(0.35))
        self.released.connect(lambda: self._animate(1.0 if self.underMouse() else 0.0))

    def set_tool_badge(self, text):
        self.tool_badge = text
        self.setAccessibleName(f'{self.text()} – {text}' if text else self.text())
        self.update()

    def set_badge_phase(self, phase):
        if self.tool_badge:
            self.badge_phase = phase
            self.update(badge_rect(self.width()))

    def _set_level(self, value):
        self.level = float(value)
        self.update()

    def _animate(self, target):
        self.animation.stop()
        self.animation.setStartValue(self.level)
        self.animation.setEndValue(target)
        self.animation.start()

    def enterEvent(self, event):
        if self.isEnabled(): self._animate(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate(0.0)
        super().leaveEvent(event)

    def minimumSizeHint(self):
        if self.property('choice') or self.property('imageAction'):
            return QSize(self.minimumWidth(), self.minimumHeight())
        return super().minimumSizeHint()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(.5,.5,-.5,-.5)
        enabled = self.isEnabled()
        v = self.level if enabled else 0
        grad = QLinearGradient(0,0,0,self.height())
        if enabled:
            grad.setColorAt(0, QColor(53+int(30*v), 46, 46))
            grad.setColorAt(.46, QColor(29+int(30*v), 20, 20))
            grad.setColorAt(.49, QColor(12, 9, 9))
            grad.setColorAt(1, QColor(42+int(40*v), 1, 1))
            choice = bool(self.property('choice'))
            if choice and self.isChecked():
                grad.setColorAt(0, QColor('#813030')); grad.setColorAt(1, QColor('#530707'))
            if self.property('metalAccent') == '#871700':
                grad.setColorAt(0, QColor('#b94b32' if self.isChecked() else '#a63b24'))
                grad.setColorAt(.46, QColor('#871700'))
                grad.setColorAt(.49, QColor('#481006' if not self.isChecked() else '#651306'))
                grad.setColorAt(1, QColor('#871700').lighter(100+int(35*v)))
            if self.isDown(): grad.setColorAt(.49, QColor('#530707'))
            border = QColor(110+int(120*v), 55+int(15*v), 55+int(15*v))
            if choice and self.isChecked(): border = QColor('#ef6666')
            fg = '#f1eded'
        else:
            grad.setColorAt(0,QColor('#303030')); grad.setColorAt(1,QColor('#121212'))
            border = QColor('#454545'); fg = '#8d8d8d'
        p.fillRect(rect, grad)
        p.setPen(QPen(border,1)); p.drawRect(rect)
        if self.hasFocus() and enabled:
            p.setPen(QPen(QColor('#eeeeee'),1,Qt.PenStyle.DotLine)); p.drawRect(rect.adjusted(3,3,-3,-3))
        if self.property('textOnly'):
            font = QFont(self.font()); font.setBold(True)
            p.setFont(font); p.setPen(QColor(fg))
            p.drawText(rect.adjusted(2,2,-2,-2), Qt.AlignmentFlag.AlignCenter, self.text())
        elif self.property('shortChoice'):
            # Small percentage choices use their own centered, single-line geometry.
            draw_icon(p,self.icon_name,QRectF(6,(self.height()-16)/2,16,16),fg)
            font=QFont(self.font()); metrics=QFontMetrics(font)
            available=max(1,self.width()-44)
            p.setFont(font); p.setPen(QColor(fg))
            p.drawText(QRectF(24,0,available,self.height()),Qt.AlignmentFlag.AlignCenter,metrics.elidedText(self.text(),Qt.TextElideMode.ElideRight,available))
            draw_icon(p,'check' if self.isChecked() else 'uncheck_all',QRectF(self.width()-18,(self.height()-12)/2,12,12),fg)
        elif self.property('responsiveAction') and self.width() < QFontMetrics(self.font()).horizontalAdvance(self.text())+48:
            draw_icon(p,self.icon_name,QRectF((self.width()-18)/2,7,18,18),fg)
            p.setPen(QColor(fg)); p.setFont(self.font())
            flags = Qt.AlignmentFlag.AlignCenter.value | Qt.TextFlag.TextWrapAnywhere.value
            p.drawText(QRectF(4,28,max(1,self.width()-8),self.height()-32),flags,self.text())
        elif self.compact:
            if self.lines:
                # Tool buttons have a reserved badge band and a large, readable icon/label.
                draw_icon(p,self.icon_name,QRectF((self.width()-48)/2,36,48,48),fg)
                font=QFont(self.font()); font.setPixelSize(13); font.setBold(True)
                while font.pixelSize()>8 and max(QFontMetrics(font).horizontalAdvance(line) for line in self.lines.splitlines())>self.width()-12:
                    font.setPixelSize(font.pixelSize()-1)
                p.setFont(font); p.setPen(QColor(fg))
                p.drawText(QRectF(6,88,self.width()-12,self.height()-94), Qt.AlignmentFlag.AlignCenter, self.lines)
                if self.tool_badge:
                    paint_tool_badge(p, badge_rect(self.width()), self.tool_badge, self.badge_phase)
            else:
                size = max(1,min(28 if self.property('largeIcon') else 18,self.width()-8,self.height()-8))
                draw_icon(p,self.icon_name,QRectF((self.width()-size)/2,(self.height()-size)/2,size,size),fg)
        else:
            draw_icon(p,self.icon_name,QRectF(10,(self.height()-18)/2,18,18),fg)
            p.setPen(QColor(fg)); p.setFont(self.font())
            text_rect = QRectF(36,0,max(1,self.width()-(68 if self.isCheckable() else 44)),self.height())
            if self.property('choice') or self.property('imageAction'):
                flags = Qt.AlignmentFlag.AlignVCenter.value | Qt.AlignmentFlag.AlignLeft.value | Qt.TextFlag.TextWordWrap.value
                p.drawText(text_rect, flags, self.text())
            else:
                p.drawText(text_rect,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,self.text())
            if self.isCheckable():
                draw_icon(p,("check" if self.isChecked() else "uncheck_all") if self.property('choice') else ("collapse" if self.isChecked() else "expand"),QRectF(self.width()-27,(self.height()-16)/2,16,16),fg)
        p.end()
