from functools import cmp_to_key
from PySide6.QtCore import QCollator, QLocale, Qt
from . import bild_konverter_kompressor
from . import text_writer
from . import bookmark_manager
from . import rechner
from . import extreme_dj
from . import mp4_converter
from . import mp3_trimmer
from . import shortprompts
from . import tableviewer
from . import anleitung
from . import zeichenzaehler


# Input order records creation order; display order is locale-dependent.
FACTORIES = (bild_konverter_kompressor.create_button, text_writer.create_button, bookmark_manager.create_button, rechner.create_button, extreme_dj.create_button, mp4_converter.create_button, mp3_trimmer.create_button, shortprompts.create_button, tableviewer.create_button, zeichenzaehler.create_button,)
NEW_BUTTON = 'ZEICHENZÄHLER'
CONNECTORS = {
    'BILD_KONVERTER/KOMPRESSOR': bild_konverter_kompressor.connect_button,
    'BOOKMARK_MANAGER': bookmark_manager.connect_button,
    'ExTREME_DJ': extreme_dj.connect_button,
    'MP3_TRIMMER': mp3_trimmer.connect_button,
    'MP4_CONVERTER': mp4_converter.connect_button,
    'RECHNER': rechner.connect_button,
    'SHORT_PROMPTS': shortprompts.connect_button,
    'TABLEVIEWER': tableviewer.connect_button,
    'ANLEITUNG': anleitung.connect_button,
    'TEXT_WRITER': text_writer.connect_button,
    'ZEICHENZÄHLER': zeichenzaehler.connect_button,
}


def sorted_buttons(locale=None):
    collator = QCollator(locale if locale is not None else QLocale())
    collator.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    collator.setNumericMode(True)
    buttons = [factory() for factory in FACTORIES]
    return [anleitung.create_button(), *sorted(buttons, key=cmp_to_key(lambda a,b: collator.compare(a.text(),b.text())))]
