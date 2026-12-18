"""Bounded runtime probes; DLLs are never loaded into the GUI process."""
import os
import subprocess
import sys
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .pe import validate_pe
from .paths import FILES


class Cancelled(Exception):
    pass


def check_cancel(token):
    if token.is_set():
        raise Cancelled('Abgebrochen')


def run_probe(args, directory, token):
    check_cancel(token)
    if os.name != 'nt':
        raise OSError('Windows-Laufzeitprüfung nur unter Windows möglich')
    with subprocess.Popen(args, cwd=directory, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        deadline = time.monotonic() + 12
        try:
            while True:
                check_cancel(token)
                if time.monotonic() >= deadline:
                    raise TimeoutError('Zeitlimit der Startprüfung überschritten')
                try:
                    output, _ = proc.communicate(timeout=0.15)
                    break
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            proc.kill(); proc.communicate(); raise
        if proc.returncode != 0:
            raise OSError(f'Startprüfung fehlgeschlagen (Code {proc.returncode}): ' + output.decode(errors='replace')[-350:])
        return output.decode(errors='replace')


def probe_file(path, token):
    check_cancel(token)
    if not path.is_file():
        raise FileNotFoundError(f'{path.name} fehlt')
    dll = path.suffix.lower() == '.dll'
    validate_pe(path, dll=dll)
    if dll:
        output = run_probe([sys.executable, '-I', '-B', str(Path(__file__).with_name('dll_probe.py').resolve()), str(path)], path.parent, token)
        if not output.strip().startswith('libmpv API 2.'):
            raise ValueError(f'{path.name}: keine libmpv-2-Client-API')
        return output.strip()
    output = run_probe([str(path), '-version'], path.parent, token)
    expected = path.stem.lower() + ' version '
    for line in output.splitlines():
        if line.lower().startswith(expected):
            return line[:160]
    raise ValueError(f'{path.name}: erwartete Versionsausgabe fehlt')


def probe_group(kind, directory, token):
    def inspect(name):
        try:
            return name, (True, probe_file(directory / name, token))
        except Cancelled:
            raise
        except Exception as exc:
            return name, (False, str(exc))
    names = FILES[kind]
    # The independent version checks can overlap; only three short probes run.
    with ThreadPoolExecutor(max_workers=len(names)) as executor:
        return dict(executor.map(inspect, names))
