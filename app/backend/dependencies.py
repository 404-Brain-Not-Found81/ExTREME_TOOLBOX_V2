"""Check and install missing dependencies in the selected system Python."""
import base64
import ctypes
import os
import subprocess
import sys

REQUIREMENTS = (
    ('PySide6', ('PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets', 'PySide6.QtMultimedia'), (6, 8), 7),
    ('mutagen', ('mutagen.id3', 'mutagen.apev2'), (1, 47), 2),
    ('Pillow', ('PIL.Image',), (11, 0), 14),
    ('numpy', ('numpy',), (1, 26), 3),
    ('opencv-python-headless', ('cv2',), (4, 8), 5),
)

# Probe in a fresh interpreter: do not keep DLLs loaded during a pip repair,
# and do not accept packages from the per-user site or PYTHONPATH.
_PROBE = '''
import importlib
from importlib.metadata import version, PackageNotFoundError
import sys
name, major, minor, upper, *modules = sys.argv[1:]
try:
    parts = version(name).split('.')
    current = (int(parts[0]), int(parts[1]))
except (PackageNotFoundError, ValueError, IndexError):
    sys.exit(1)
if not (int(major), int(minor)) <= current < (int(upper), 0):
    sys.exit(1)
try:
    for module in modules:
        importlib.import_module(module)
except Exception as exc:
    print(f'{name}: {exc}', file=sys.stderr)
    sys.exit(2)
'''

# Only fixed installer instructions and package specifications are elevated.
# Never execute project modules or start the GUI with elevated privileges here.
_INSTALL = (
    'import subprocess, sys; '
    'base = [sys.executable, "-I", "-B", "-m"]; '
    'missing_pip = subprocess.call(base + ["pip", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); '
    'rc = subprocess.call(base + ["ensurepip", "--upgrade"]) if missing_pip else 0; '
    'sys.exit(rc or subprocess.call(base + ["pip", "--isolated", "install", "--no-user", "--no-cache-dir"] + sys.argv[1:]))'
)


def _probe_requirement(requirement):
    name, modules, minimum, upper = requirement
    result = subprocess.run([sys.executable, '-I', '-B', '-c', _PROBE,
                             name, str(minimum[0]), str(minimum[1]), str(upper), *modules])
    return f'{name}>={minimum[0]}.{minimum[1]},<{upper}', result.returncode


def _missing_dependencies():
    from concurrent.futures import ThreadPoolExecutor
    missing = []
    repair = False
    with ThreadPoolExecutor(max_workers=len(REQUIREMENTS)) as pool:
        for specification, status in pool.map(_probe_requirement, REQUIREMENTS):
            if status:
                missing.append(specification)
                repair = repair or status != 1
    return missing, repair


def _is_admin():
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def _ps_literal(value):
    return "'" + value.replace("'", "''") + "'"


def _run_elevated(arguments):
    """Request Windows UAC once and propagate the actual installer exit code."""
    windows = os.environ.get('SystemRoot', r'C:\Windows')
    powershell = os.path.join(windows, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
    executable = _ps_literal(sys.executable)
    commandline = _ps_literal(subprocess.list2cmdline(arguments))
    working_dir = _ps_literal(os.path.dirname(sys.executable))
    script = (
        '$ErrorActionPreference = "Stop"; '
        'try { '
        f'$p = Start-Process -FilePath {executable} -ArgumentList {commandline} '
        f'-WorkingDirectory {working_dir} -Verb RunAs -Wait -PassThru; '
        'exit $p.ExitCode '
        '} catch { Write-Host $_.Exception.Message; exit 1 }'
    )
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    return subprocess.run([powershell, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded]).returncode


def ensure_dependencies():
    if sys.prefix != sys.base_prefix:
        raise RuntimeError('Bitte eine systemweit installierte Python-Version ohne venv verwenden.')
    missing, repair = _missing_dependencies()
    if not missing:
        return
    arguments = ['-I', '-B', '-c', _INSTALL]
    if repair:
        arguments.append('--force-reinstall')
    arguments.extend(missing)
    print('Fehlende oder defekte Bibliotheken: ' + ', '.join(missing), flush=True)
    if os.name == 'nt' and not _is_admin():
        print('Bitte die Windows-Administratorabfrage fuer die systemweite Installation bestaetigen.', flush=True)
        status = _run_elevated(arguments)
    else:
        status = subprocess.run([sys.executable, *arguments]).returncode
    if status:
        raise RuntimeError(f'Systemweite Bibliotheksinstallation fehlgeschlagen (Exitcode {status}). '
                           'Administratorfreigabe, Internetverbindung und pip-Ausgabe pruefen.')
    remaining, _ = _missing_dependencies()
    if remaining:
        raise RuntimeError('Bibliotheken nach Installation nicht verwendbar: ' + ', '.join(remaining))


if __name__ == '__main__':
    try:
        ensure_dependencies()
    except (RuntimeError, OSError) as exc:
        print(f'ExTREME_TOOLBOX: {exc}', file=sys.stderr)
        sys.exit(1)
