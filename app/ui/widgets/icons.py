from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QPolygonF


def draw_icon(p, name, rect, color):
    """Vector strokes are drawn directly, without opaque image assets."""
    p.save()
    p.translate(rect.x(), rect.y())
    p.scale(rect.width()/24, rect.height()/24)
    p.setPen(QPen(QColor(color), 1.65, Qt.PenStyle.SolidLine,
                 Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    def line(*points):
        p.drawPolyline(QPolygonF([QPointF(*pt) for pt in points]))
    def box(x,y,w,h):
        p.drawRect(QRectF(x,y,w,h))
    def circle(x,y,w,h):
        p.drawEllipse(QRectF(x,y,w,h))
    if name == "minimize": line((4,16),(20,16))
    elif name == "fullscreen":
        for a,b,c in [((3,9),(3,3),(9,3)),((15,3),(21,3),(21,9)),((21,15),(21,21),(15,21)),((9,21),(3,21),(3,15))]: line(a,b,c)
    elif name == "restore": box(7,3,14,14); box(3,7,14,14)
    elif name == "dock_out":
        line((13,4),(4,4),(4,20),(20,20),(20,11)); line((12,12),(21,3),(15,3)); line((21,3),(21,9))
    elif name == "dock_in":
        box(3,3,18,18); line((21,3),(11,13),(11,7)); line((11,13),(17,13))
    elif name == "close": line((5,5),(19,19)); line((19,5),(5,19))
    elif name == "power":
        p.drawArc(QRectF(4,4,16,16), 45*16, 270*16); line((12,2),(12,11))
    elif name == "settings":
        circle(7,7,10,10); circle(10,10,4,4)
        for a,b in [((12,2),(12,7)),((12,17),(12,22)),((2,12),(7,12)),((17,12),(22,12)),((5,5),(8,8)),((16,16),(19,19)),((5,19),(8,16)),((16,8),(19,5))]: line(a,b)
    elif name in ("image",): box(3,4,18,16); circle(6,7,4,4); line((3,18),(10,12),(14,16),(18,10),(21,14))
    elif name == "writer_bold":
        line((6,3),(6,21),(14,21),(18,19),(18,15),(15,12),(6,12),(14,12),(17,10),(17,6),(14,3),(6,3))
    elif name == "writer_italic":
        line((9,3),(19,3)); line((14,3),(10,21)); line((5,21),(15,21))
    elif name == "writer_underline":
        line((6,3),(6,12),(7,15),(10,17),(14,17),(17,15),(18,12),(18,3)); line((5,21),(19,21))
    elif name == "writer_strike":
        line((18,5),(15,3),(9,3),(6,5),(6,9),(9,11),(15,13),(18,15),(18,19),(15,21),(9,21),(6,19)); line((3,12),(21,12))
    elif name.startswith('writer_align_'):
        mode = name.removeprefix('writer_align_')
        for i, y in enumerate((5, 10, 15, 20)):
            width = 18 if mode == 'justify' or i % 2 == 0 else 11
            x = 3 if mode in ('left', 'justify') else (21 - width if mode == 'right' else (24 - width) / 2)
            line((x, y), (x + width, y))
    elif name.startswith('writer_list_'):
        mode = name.removeprefix('writer_list_')
        markers = {'decimal': ('1', '2', '3'), 'dash': ('-',) * 3, 'plus': ('+',) * 3,
                   'circle': ('o',) * 3, 'roman': ('I', 'II', 'III'),
                   'upper': ('A', 'B', 'C'), 'lower': ('a', 'b', 'c')}[mode]
        font = p.font(); font.setPixelSize(8); font.setBold(True); p.setFont(font)
        for marker, y in zip(markers, (5, 12, 19)):
            p.drawText(QRectF(0, y - 4.5, 10, 9), Qt.AlignmentFlag.AlignCenter, marker)
            line((12, y), (22, y))
    elif name in ("text","count"):
        box(5,3,14,18); line((8,7),(16,7)); line((8,11),(16,11)); line((8,15),(14,15))
        if name == "count": line((9,18),(15,18))
    elif name == "guide":
        line((12,5),(9,3),(3,3),(3,20),(9,20),(12,22),(15,20),(21,20),(21,3),(15,3),(12,5)); line((12,5),(12,22)); line((5,7),(9,7)); line((5,11),(9,11)); line((15,7),(19,7)); line((15,11),(19,11))
    elif name == "copy":
        line((6,16),(3,16),(3,3),(16,3),(16,6)); box(7,7,14,14)
    elif name == "bookmark": line((6,3),(18,3),(18,21),(12,16),(6,21),(6,3))
    elif name == "add": line((4,12),(20,12)); line((12,4),(12,20))
    elif name == "sub": line((4,12),(20,12))
    elif name == "mul": line((5,5),(19,19)); line((19,5),(5,19))
    elif name == "div": line((4,12),(20,12)); circle(11,4,2,2); circle(11,18,2,2)
    elif name == "hex":
        line((12,2),(21,7),(21,17),(12,22),(3,17),(3,7),(12,2))
        line((8,8),(8,16)); line((16,8),(16,16)); line((8,12),(16,12))
    elif name == "base64":
        line((8,4),(3,12),(8,20)); line((16,4),(21,12),(16,20)); line((14,5),(10,19))
    elif name == "bin":
        box(3,5,7,14); line((13,8),(17,5),(17,19)); line((13,19),(21,19))
    elif name == "dec":
        line((3,8),(7,5),(7,19)); line((3,19),(11,19)); box(14,5,7,14)
    elif name == "download":
        line((12,3),(12,15),(7,10)); line((12,15),(17,10)); line((4,16),(4,21),(20,21),(20,16))
    elif name == "calculator":
        box(5,2,14,20); box(8,5,8,4)
        for y in (12,16,19):
            for x in (8,12,16): line((x,y),(x+.7,y))
    elif name == "dj": circle(2,5,20,14); circle(6,8,8,8); circle(9,11,2,2); line((17,7),(17,17)); line((15,11),(19,11))
    elif name == "video": box(3,5,13,14); line((16,9),(21,6),(21,18),(16,15))
    elif name == "audio": line((3,12),(6,12),(8,5),(11,19),(14,8),(17,15),(19,12),(21,12))
    elif name == "prompt": box(3,4,18,16); line((6,8),(10,12),(6,16)); line((13,16),(18,16))
    elif name == "table":
        box(3,4,18,16); line((3,9),(21,9)); line((3,14),(21,14)); line((9,4),(9,20)); line((15,4),(15,20))
    elif name == "calendar": box(3,5,18,16); line((3,10),(21,10)); line((8,3),(8,7)); line((16,3),(16,7)); box(8,13,3,3)
    elif name == "folder": line((3,7),(9,7),(11,4),(20,4),(21,8)); box(3,8,18,12)
    elif name == "folder_open":
        line((3,19),(3,5),(9,5),(11,8),(20,8),(20,11)); line((3,19),(7,11),(22,11),(18,19),(3,19))
    elif name == "upload": line((12,16),(12,3),(7,8)); line((12,3),(17,8)); line((4,15),(4,21),(20,21),(20,15))
    elif name == 'fade_now':
        line((3,4),(12,12),(3,20),(3,4)); line((12,4),(21,12),(12,20),(12,4))
    elif name.startswith('fade_'):
        from app.tools.dj.transition_curves import gains
        mode = name[5:]
        steps = [i/16 for i in range(17)]
        line(*[(3+18*t, 21-18*gains(mode,t)[0]) for t in steps])
        p.setPen(QPen(QColor(color), 1.65, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        line(*[(3+18*t, 21-18*gains(mode,t)[1]) for t in steps])
    elif name == "play": line((7,3),(20,12),(7,21),(7,3))
    elif name == "pause": line((8,4),(8,20)); line((16,4),(16,20))
    elif name == "stop": box(5,5,14,14)
    elif name == "save": box(4,3,16,18); box(8,3,8,7); box(8,14,8,7)
    elif name == "resolution": box(3,4,18,13); line((12,17),(12,21)); line((8,21),(16,21))
    elif name == "theme": p.drawArc(QRectF(4,3,16,16), 35*16, 270*16); line((15,4),(18,7))
    elif name == "user": circle(8,3,8,8); p.drawArc(QRectF(4,12,16,15),0,180*16)
    elif name == "language": circle(3,3,18,18); p.drawEllipse(QRectF(8,3,8,18)); line((3,12),(21,12))
    elif name == "check": line((4,12),(9,17),(20,6))
    elif name == "check_all": box(3,3,18,18); line((6,12),(10,16),(18,8))
    elif name == "uncheck_all": box(3,3,18,18)
    elif name == "playlist_clear":
        line((3,5),(21,5)); line((3,11),(13,11)); line((3,17),(10,17))
        line((15,13),(21,19)); line((21,13),(15,19))
    elif name == "trash": line((3,6),(21,6)); box(6,6,12,15); line((9,3),(15,3)); line((10,10),(10,17)); line((14,10),(14,17))
    elif name == "rename": line((4,20),(9,19),(21,7),(17,3),(5,15),(4,20)); line((14,6),(18,10))
    elif name == "crop": line((6,2),(6,18),(22,18)); line((2,6),(18,6),(18,22))
    elif name == "move": line((12,2),(12,22)); line((2,12),(22,12)); line((8,6),(12,2),(16,6)); line((8,18),(12,22),(16,18)); line((6,8),(2,12),(6,16)); line((18,8),(22,12),(18,16))
    elif name == "compress": line((3,3),(10,10),(5,10)); line((10,5),(10,10)); line((21,21),(14,14),(19,14)); line((14,19),(14,14))
    elif name == "alpha": box(3,3,18,18); box(3,3,9,9); box(12,12,9,9)
    elif name == "expand": line((5,9),(12,16),(19,9))
    elif name == "collapse": line((5,15),(12,8),(19,15))
    p.restore()
