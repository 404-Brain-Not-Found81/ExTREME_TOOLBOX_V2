from PySide6.QtCore import QSettings, QSize
from PySide6.QtGui import QGuiApplication
from app.config import NAME, WINDOW_SIZE

RESOLUTIONS = ((800, 600), (1024, 768), (1280, 720), (1280, 800), (1366, 768), (1440, 900), (1600, 900), (1920, 1080), (1920, 1200), (2560, 1440), (3440, 1440), (3840, 2160))


def saved_resolution():
    settings = QSettings(NAME, NAME)
    try:
        width = int(settings.value('window/width', WINDOW_SIZE[0]))
        height = int(settings.value('window/height', WINDOW_SIZE[1]))
        if (width, height) in RESOLUTIONS:
            return width, height
    except (ValueError, TypeError):
        pass
    return WINDOW_SIZE


def save_resolution(size):
    if size not in RESOLUTIONS:
        raise ValueError('Unbekannte Auflösung')
    settings = QSettings(NAME, NAME)
    settings.setValue('window/width', size[0]); settings.setValue('window/height', size[1]); settings.sync()
    if settings.status() != QSettings.Status.NoError:
        raise OSError('Auflösung konnte nicht gespeichert werden.')


def fit_resolution(size, screen=None):
    screen = screen or QGuiApplication.primaryScreen()
    if screen is None:
        return QSize(*size)
    area = screen.availableGeometry()
    return QSize(min(size[0], area.width()), min(size[1], area.height()))
