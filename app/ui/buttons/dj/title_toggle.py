"""Title badge controls, independent of video and transition power."""
from PySide6.QtWidgets import QCheckBox

STYLE = ('QCheckBox { color:#ffe2e2; font-weight:bold; padding:5px; spacing:8px; '
         'border:1px solid #865050; background:#2A0101; } '
         'QCheckBox:checked { background:#530707; } '
         'QCheckBox:disabled { color:#8d7777; background:#211919; border-color:#544444; }')


def create_button(*, persistent=False):
    button = QCheckBox('TITELINFO_ALL' if persistent else 'TITELINFO_ON')
    button.setChecked(not persistent)
    button.setStyleSheet(STYLE)
    if persistent:
        button.setEnabled(False)
        button.setToolTip('Dauerhaftes Titel-Badge; nur bei TITELINFO_OFF verfügbar.')
        button.setAccessibleName('Dauerhafte Titelinformation')
    else:
        button.setToolTip('Animiertes Titel-Badge nach 10 Sekunden, 5 Sekunden Anzeige.')
        button.setAccessibleName('Zeitgesteuerte Titelinformation')
        button.toggled.connect(lambda checked: button.setText('TITELINFO_ON' if checked else 'TITELINFO_OFF'))
    return button
