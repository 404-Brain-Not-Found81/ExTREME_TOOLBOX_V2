from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QPixmap
from PySide6.QtWidgets import QWidget
from .edit import validate_crop
from .crop_geometry import move_box, resize_box, drag_edges


class CropCanvas(QWidget):
    changed = Signal(object)

    def __init__(self):
        super().__init__(); self.setMinimumSize(180,160)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.pixmap = QPixmap(); self.size_px = (1,1); self.box = (0,0,1,1)
        self.offset = QPointF(); self.drag = None; self.pan_mode = False

    def set_image(self, size, data, box):
        pix = QPixmap()
        if not pix.loadFromData(data, 'PNG'): raise ValueError('Vorschau konnte nicht geladen werden.')
        self.pixmap = pix; self.size_px = size
        self.box = validate_crop(box, size) or (0,0,*size); self.offset = QPointF(); self.drag = None
        self.changed.emit(self.box); self.update()

    def clear(self):
        self.pixmap = QPixmap(); self.drag = None; self.update()

    def transform(self):
        w,h = self.size_px
        scale = min(max(1,self.width()-24)/w,max(1,self.height()-24)/h)
        return scale, QPointF((self.width()-w*scale)/2,(self.height()-h*scale)/2)+self.offset

    def frame(self):
        scale,origin = self.transform(); l,t,r,b = self.box
        return QRectF(origin.x()+l*scale,origin.y()+t*scale,(r-l)*scale,(b-t)*scale)

    def set_dimensions(self, width, height):
        if self.pixmap.isNull(): return
        self.offset = QPointF()
        self.box = resize_box(self.box,width,height,self.size_px)
        self.changed.emit(self.box); self.update()

    def resizeEvent(self, event):
        self.offset = QPointF(); self.drag = None; super().resizeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.fillRect(self.rect(),QColor('#110909'))
        if self.pixmap.isNull():
            p.setPen(QColor('#e5e0e0')); p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,'Kein Bild'); p.end(); return
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        scale,origin = self.transform(); w,h = self.size_px
        image = QRectF(origin.x(),origin.y(),w*scale,h*scale)
        p.drawPixmap(image,self.pixmap,QRectF(self.pixmap.rect()))
        f = self.frame(); shade = QColor(0,0,0,155)
        for area in (QRectF(image.left(),image.top(),image.width(),max(0,f.top()-image.top())),
                     QRectF(image.left(),f.bottom(),image.width(),max(0,image.bottom()-f.bottom())),
                     QRectF(image.left(),f.top(),max(0,f.left()-image.left()),f.height()),
                     QRectF(f.right(),f.top(),max(0,image.right()-f.right()),f.height())):
            p.fillRect(area,shade)
        p.setPen(QPen(QColor('#ff7777'),2)); p.drawRect(f)
        for x,y in self.handles(f).values():
            p.fillRect(QRectF(x-4,y-4,8,8),QColor('#fff2f2'))
        p.end()

    @staticmethod
    def handles(f):
        l,r,t,b = f.left(),f.right(),f.top(),f.bottom(); x,y = f.center().x(),f.center().y()
        return {'lt':(l,t),'t':(x,t),'rt':(r,t),'l':(l,y),'r':(r,y),'lb':(l,b),'b':(x,b),'rb':(r,b)}

    def mousePressEvent(self, event):
        if self.pixmap.isNull() or event.button() not in (Qt.MouseButton.LeftButton,Qt.MouseButton.RightButton): return
        point = event.position(); f = self.frame(); mode = None
        if event.button() == Qt.MouseButton.RightButton or self.pan_mode:
            mode = 'pan'
        else:
            matches = [(abs(point.x()-x)+abs(point.y()-y), key) for key,(x,y) in self.handles(f).items() if abs(point.x()-x)<=9 and abs(point.y()-y)<=9]
            if matches: mode = min(matches)[1]
            elif f.contains(point): mode = 'move'
        if mode:
            self.drag = (mode,point,self.box,QPointF(self.offset),self.transform()[0]); event.accept()

    def mouseMoveEvent(self,event):
        if self.drag is None: return
        mode,point,box,offset,scale = self.drag
        delta = event.position()-point; dx,dy = round(delta.x()/scale),round(delta.y()/scale)
        if mode == 'pan':
            self.box = move_box(box,-dx,-dy,self.size_px)
            self.offset = offset + QPointF((box[0]-self.box[0])*scale,(box[1]-self.box[1])*scale)
        elif mode == 'move': self.box = move_box(box,dx,dy,self.size_px)
        else: self.box = drag_edges(box,mode,dx,dy,self.size_px)
        self.changed.emit(self.box); self.update(); event.accept()

    def mouseReleaseEvent(self,event):
        self.drag = None; super().mouseReleaseEvent(event)
