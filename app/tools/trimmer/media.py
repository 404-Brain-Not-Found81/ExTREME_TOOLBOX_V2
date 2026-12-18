import os
import shutil
import stat
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


class MediaProcessError(RuntimeError):
    pass


# Per-worker process ownership enables safe cancellation without affecting other tools.
from threading import Event, Lock, local
_context = local()

class ProcessScope:
    def __init__(self):
        self.cancelled = Event(); self.lock = Lock(); self.process = None
    def cancel(self):
        self.cancelled.set()
        with self.lock:
            if self.process is not None and self.process.poll() is None:
                self.process.kill()
    def check(self):
        if self.cancelled.is_set(): raise RuntimeError('Vorgang abgebrochen.')
    def __enter__(self):
        _context.scope = self; return self
    def __exit__(self, *args):
        self.cancel(); _context.scope = None

def check_cancelled():
    scope = getattr(_context, 'scope', None)
    if scope: scope.check()

@contextmanager
def popen(args, **kwargs):
    scope = getattr(_context, 'scope', None)
    if scope:
        with scope.lock:
            scope.check(); process = subprocess.Popen(args, **kwargs); scope.process = process
    else: process = subprocess.Popen(args, **kwargs)
    try:
        with process: yield process
        check_cancelled()
    finally:
        if scope:
            with scope.lock: scope.process = None

def run(args, timeout=60, cwd=None):
    with popen([str(x) for x in args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
               creationflags=FLAGS, cwd=cwd) as p:
        try: out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill(); p.communicate(); raise
        check_cancelled()
        if p.returncode:
            raise MediaProcessError(err.decode('utf-8', 'replace').strip()[-1800:] or f'Exit {p.returncode}')
        return out

def check_source(path):
    try:
        with path.open('rb') as source:
            source.read(1)
    except FileNotFoundError as e:
        raise RuntimeError(f'Quelldatei nicht gefunden: {path}. Datei erneut am Originalort bereitstellen.') from e
    except PermissionError as e:
        raise RuntimeError(f'Kein Lesezugriff auf Quelldatei: {path}. Dateisperre oder Windows-Berechtigungen prüfen.') from e
    except OSError as e:
        raise RuntimeError(f'Quelldatei nicht lesbar: {path}: {e}') from e


def path_error(error):
    message = str(error).lower()
    return any(t in message for t in ('no such file', 'permission denied', 'access is denied',
               'access denied', 'filename too long', 'file name too long',
               'protocol not found', 'cannot find the file', 'sharing violation',
               'the system cannot find', 'invalid filename')) or (
                   'invalid argument' in message and 'opening input' in message)


@contextmanager
def source_alias(path, preferred, allow_temp=True):
    # Only on FFmpeg path errors. Relative ASCII names bypass old Windows builds'
    # filename encoding/length limitations. Prefer a hard link, never move the source.
    try:
        stage = tempfile.TemporaryDirectory(prefix='.letz-input-', dir=preferred)
    except OSError:
        if not allow_temp:
            raise
        stage = tempfile.TemporaryDirectory(prefix='letz-input-')
    with stage as directory:
        root = Path(directory).resolve()
        alias = root / ('input.mp3' if path.suffix.lower() == '.mp3' else 'input.mp4')
        try:
            # Avoid a read-only Windows hard link: deleting it can require changing shared attributes.
            if os.name == 'nt' and getattr(path.stat(), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_READONLY:
                shutil.copyfile(path, alias)
            else:
                os.link(path, alias)
        except OSError:
            shutil.copyfile(path, alias)
        yield alias, root


def with_source(path, preferred, operation, allow_temp=True, on_retry=None):
    path = Path(path).absolute()
    check_source(path)
    try:
        return operation(path, None)
    except MediaProcessError as original:
        if not path_error(original):
            raise
        check_source(path)
        if on_retry:
            on_retry()
        try:
            with source_alias(path, preferred, allow_temp) as (alias, root):
                return operation(alias, root)
        except (OSError, RuntimeError) as fallback:
            raise RuntimeError(f'FFmpeg-Dateizugriff fehlgeschlagen: {path}\nDirekt: {original}\nAlternativer Zugriff: {fallback}') from fallback


def positive_duration(*values):
    for v in values:
        try:
            n = float(v)
            if 0 < n < float('inf'):
                return n
        except (ValueError, TypeError):
            pass
    return 0.0


def image_mime(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data.startswith(b'\xff\xd8'):
        return 'image/jpeg'
    raise RuntimeError('Cover besitzt kein unterstütztes Bildformat.')


def publish(temp, directory, stem):
    # Atomic name reservation. For long collision chains, exponential/binary
    # search reduces repeated filesystem calls without an index or cache.
    def candidate(number):
        return directory / (f'{stem}.mp3' if number == 1 else f'{stem} ({number}).mp3')
    def available_from(low):
        high = low * 2
        while candidate(high).exists():
            low, high = high, high * 2
        while high - low > 1:
            middle = (low + high) // 2
            if candidate(middle).exists():
                low = middle
            else:
                high = middle
        return high
    number = 1
    while True:
        output = candidate(number)
        try:
            with output.open('xb'):
                pass
        except FileExistsError:
            number = number + 1 if number < 8 else available_from(number)
            continue
        try:
            os.replace(temp, output)
        except BaseException:
            output.unlink(missing_ok=True)
            raise
        return output


def ensure_output(folder):
    folder = Path(folder).absolute()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if not folder.is_dir():
            raise NotADirectoryError(str(folder))
        # Check actual create/delete access, not os.access's Windows approximation.
        with tempfile.NamedTemporaryFile(prefix='.letz-write-', dir=folder):
            pass
    except OSError as e:
        raise RuntimeError(f'Gemeinsamer MP3-Ausgabeordner nicht beschreibbar: {folder}: {e}') from e
    return folder


