"""Independent video checkbox, enabled by default."""
from PySide6.QtWidgets import QCheckBox


def create_button():
    button = QCheckBox('VIDEO_ON')
    button.setChecked(True)
    button.setStyleSheet('QCheckBox { color:#ffe2e2; font-weight:bold; padding:5px; spacing:8px; border:1px solid #865050; background:#2A0101; } QCheckBox:checked { background:#530707; }')
    button.setToolTip('VIDEO_ON: MP4-Video / stumme MP3-Videoschleife. VIDEO_OFF: nur Audio, MP3-Standbild.')
    button.setAccessibleName('Video ein- oder ausschalten')
    button.toggled.connect(lambda checked: button.setText('VIDEO_ON' if checked else 'VIDEO_OFF'))
    return button
