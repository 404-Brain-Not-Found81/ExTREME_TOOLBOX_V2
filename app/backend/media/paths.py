from app.config import EXTERNAL

FILES = {'ffmpeg': ('ffmpeg.exe', 'ffplay.exe', 'ffprobe.exe'), 'libmpv': ('libmpv-2.dll',)}
TITLES = {'ffmpeg': 'FFMPEG', 'libmpv': 'LIBMPV-2'}


def media_directory(kind):
    if kind not in FILES:
        raise ValueError('Unbekannte Komponente')
    return EXTERNAL / kind


def media_file(kind, name):
    if name not in FILES[kind]:
        raise ValueError('Unbekannte Datei')
    return media_directory(kind) / name
