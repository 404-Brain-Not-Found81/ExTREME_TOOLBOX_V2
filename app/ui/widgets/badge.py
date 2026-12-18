from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel


def badge(text, kind='muted'):
    label = QLabel(text)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet('QLabel { background: %s; color: %s; border: 1px solid %s; padding: 3px 6px; font-size: 10px; font-weight: bold; }' % ({'muted':('#1c1c1c','#b2b2b2','#454545'),'new':('#6c1010','#ffffff','#b94848'),'beta':('#2A0101','#f0b5b5','#753535')}[kind]))
    return label
