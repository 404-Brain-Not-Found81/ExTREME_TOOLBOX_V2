"""Local text/Word import. No macros, network calls or persistent conversion data."""
import codecs
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from .logic import check

W = ('http://schemas.openxmlformats.org/wordprocessingml/2006/main',
     'http://purl.oclc.org/ooxml/wordprocessingml/main')
MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'
PART = re.compile(r'word/(?:header[^/]*|footer[^/]*|footnotes|endnotes)\.xml$')


def decode_text(data):
    for bom, encoding in ((codecs.BOM_UTF32_LE, 'utf-32'), (codecs.BOM_UTF32_BE, 'utf-32'),
                          (codecs.BOM_UTF8, 'utf-8-sig'), (codecs.BOM_UTF16_LE, 'utf-16'),
                          (codecs.BOM_UTF16_BE, 'utf-16')):
        if data.startswith(bom):
            return data.decode(encoding)
    # Also recognize common BOM-less UTF-16/32 ASCII-heavy text.
    sample = data[:4096]
    if sample and b'\x00' in sample:
        for encoding, stride, zero_lanes in [('utf-32-le', 4, (1, 2, 3)), ('utf-32-be', 4, (0, 1, 2)),
                                               ('utf-16-le', 2, (1,)), ('utf-16-be', 2, (0,))]:
            if len(data) % stride == 0 and all(sample[lane::stride] and
                    sample[lane::stride].count(0) / len(sample[lane::stride]) > .65 for lane in zero_lanes):
                try:
                    return data.decode(encoding)
                except UnicodeError:
                    pass
    for encoding in ('utf-8', 'cp1252', 'latin-1'):
        try:
            return data.decode(encoding)
        except UnicodeError:
            pass
    raise ValueError('Unbekannte Textkodierung.')


def _word_tag(node):
    ns, _, name = node.tag.rpartition('}')
    return name if ns[1:] in W else ''


def _paragraphs(root, cancel):
    """Traverse in document order, including nested text boxes and table cells."""
    paragraphs, current = [], None
    visited = 0
    def visit(node):
        nonlocal current, visited
        visited += 1
        if visited % 2048 == 0:
            check(cancel)
        name = _word_tag(node)
        if name in ('del', 'moveFrom', 'instrText', 'delText'):
            return
        if name == 'altChunk':
            raise ValueError('Eingebetteter altChunk-Inhalt: Bitte in Word als reguläre DOCX-Datei neu speichern.')
        if name in ('footnote', 'endnote') and any(node.get('{'+ns+'}type', '') in ('separator', 'continuationSeparator') for ns in W):
            return
        if node.tag == MC + 'AlternateContent':
            # Choice and Fallback describe the same content; never count twice.
            choice = node.find(MC + 'Choice')
            fallback = node.find(MC + 'Fallback')
            selected = choice if choice is not None else fallback
            if selected is not None:
                visit(selected)
            return
        if name == 'p':
            previous = current
            if previous is not None and previous:
                paragraphs.append(''.join(previous)); previous.clear()
            current = []
            before = len(paragraphs)
            for child in node:
                visit(child)
            if current or len(paragraphs) == before:
                paragraphs.append(''.join(current))
            current = previous
        elif current is not None and name in ('t', 'tab', 'ptab', 'br', 'cr', 'noBreakHyphen', 'softHyphen'):
            current.append((node.text or '') if name == 't' else
                           {'tab':'\t','ptab':'\t','br':'\n','cr':'\n','noBreakHyphen':'‑','softHyphen':'\u00ad'}[name])
        else:
            for child in node:
                visit(child)
    visit(root)
    check(cancel)
    return '\n'.join(paragraphs)


def read_docx(source, cancel=None):
    check(cancel)
    with ZipFile(source) as archive:
        names = archive.namelist()
        if 'word/document.xml' not in names:
            raise ValueError('Keine gültige Word-DOCX-Datei.')
        auxiliary = [name for name in names if PART.fullmatch(name)]
        order = ('header', 'footer', 'footnotes', 'endnotes')
        parts = ['word/document.xml', *sorted(auxiliary, key=lambda name: (
            next(i for i, prefix in enumerate(order) if name.startswith('word/' + prefix)), name))]
        sections = []
        for name in parts:
            check(cancel)
            with archive.open(name) as stream:
                root = ET.parse(stream).getroot()
            check(cancel)
            if name == parts[0] and _word_tag(root) != 'document':
                raise ValueError('Ungültiger Word-Dokumentinhalt.')
            text = _paragraphs(root, cancel)
            if name == parts[0] or text.strip():
                sections.append(text)
        return '\n\n'.join(sections)


def _office_executable():
    for name in ('soffice', 'libreoffice'):
        found = shutil.which(name)
        if found:
            return found
    if os.name == 'nt':
        for variable in ('ProgramFiles', 'ProgramFiles(x86)'):
            if os.environ.get(variable):
                candidate = Path(os.environ[variable]) / 'LibreOffice/program/soffice.exe'
                if candidate.is_file():
                    return str(candidate)
    return None


def read_legacy_word(path, cancel=None):
    executable = _office_executable()
    if not executable:
        raise ValueError('Für alte .doc-Dateien LibreOffice installieren oder die Datei in Microsoft Word als .docx speichern.')
    check(cancel)
    with tempfile.TemporaryDirectory(prefix='extreme_word_') as directory:
        target = Path(directory)
        args = [executable, '-env:UserInstallation=' + (target / 'profile').as_uri(),
                '--headless', '--nologo', '--nodefault', '--norestore', '--convert-to', 'docx',
                '--outdir', directory, str(path.resolve())]
        options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}
        with subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options) as proc:
            try:
                deadline = time.monotonic() + 120
                while proc.poll() is None:
                    check(cancel)
                    if time.monotonic() >= deadline:
                        raise ValueError('Zeitlimit bei der DOC-Konvertierung überschritten.')
                    time.sleep(.05)
                converted = target / (path.stem + '.docx')
                if proc.returncode or not converted.is_file():
                    raise ValueError('DOC-Konvertierung fehlgeschlagen (Datei beschädigt oder geschützt).')
                return read_docx(converted, cancel)
            finally:
                if proc.poll() is None:
                    if os.name == 'nt':
                        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       creationflags=subprocess.CREATE_NO_WINDOW, check=False)
                    else:
                        import signal
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    proc.kill()
                    proc.wait()


def read_document(path, cancel=None):
    path = Path(path)
    check(cancel)
    extension = path.suffix.casefold()
    if extension == '.txt':
        text = decode_text(path.read_bytes())
    elif extension == '.docx':
        text = read_docx(path, cancel)
    elif extension == '.doc':
        text = read_legacy_word(path, cancel)
    elif extension == '.gdoc':
        raise ValueError('Google Docs: Datei → Herunterladen → Microsoft Word (.docx). Eine .gdoc-Datei enthält nur einen Cloud-Verweis.')
    else:
        raise ValueError('Bitte TXT, DOCX oder DOC auswählen.')
    check(cancel)
    return text
