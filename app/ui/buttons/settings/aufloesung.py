from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QMessageBox
from app.backend.resolution import RESOLUTIONS, saved_resolution, save_resolution
from app.ui.widgets.accordion import Accordion
from app.ui.widgets.badge import badge
from . import save_resolution as save_button


def create_accordion(main):
    body = QWidget(); layout = QVBoxLayout(body)
    combo = QComboBox(); current = badge('STANDARD')
    info = QLabel('Die gewählte Fenstergröße wird beim nächsten Start verwendet. Bei kleineren Bildschirmen wird sie automatisch begrenzt.'); info.setWordWrap(True)
    def refresh():
        saved = saved_resolution(); combo.clear()
        for size in RESOLUTIONS:
            combo.addItem(f'{size[0]} × {size[1]}' + ('  [STANDARD]' if size == saved else ''), size)
        combo.setCurrentIndex(RESOLUTIONS.index(saved)); current.show()
    refresh()
    combo.currentIndexChanged.connect(lambda _: current.setVisible(tuple(combo.currentData() or ()) == saved_resolution()))
    row = QHBoxLayout(); row.addWidget(combo, 1); row.addWidget(current); layout.addLayout(row)
    def apply_resolution():
        size = tuple(combo.currentData())
        try:
            save_resolution(size)
            main.apply_resolution(size)
            refresh()
        except OSError as exc:
            QMessageBox.warning(body, 'AUFLÖSUNG', str(exc))
    layout.addWidget(save_button.create_button(apply_resolution)); layout.addWidget(info)
    return Accordion('AUFLÖSUNG', 'resolution', body=body)
