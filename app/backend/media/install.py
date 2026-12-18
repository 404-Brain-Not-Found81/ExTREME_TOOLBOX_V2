"""Copy a complete group, validate the copies, then publish as one directory."""
import shutil
import tempfile
from pathlib import Path
from .paths import FILES, media_directory
from .pe import validate_pe
from .probe import check_cancel, probe_group


def copy_binary(source, destination, token):
    with source.open('rb') as src, destination.open('xb') as dst:
        while True:
            check_cancel(token)
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            dst.write(chunk)


def install_group(kind, source, token):
    source = Path(source).resolve()
    target = media_directory(kind)
    names = FILES[kind]
    if kind == 'libmpv':
        if source.name.lower() != names[0]:
            raise ValueError('Bitte libmpv-2.dll auswählen.')
        sources = [source]
    else:
        sources = [source / name for name in names]
    for path in sources:
        check_cancel(token)
        if not path.is_file():
            raise FileNotFoundError(f'{path.name} fehlt im ausgewählten Ordner.')
        validate_pe(path, dll=kind == 'libmpv')
    target.parent.mkdir(parents=True, exist_ok=True)
    # No staging or replacement when the selected files are already installed.
    if all(path.resolve() == (target / name).resolve() for path, name in zip(sources, names)):
        result = probe_group(kind, target, token)
        if not all(ok for ok, _ in result.values()):
            raise ValueError('\n'.join(f'{name}: {detail}' for name, (ok, detail) in result.items() if not ok))
        return result
    with tempfile.TemporaryDirectory(prefix=f'.{kind}-', dir=target.parent) as temp:
        staging = Path(temp) / 'new'; staging.mkdir()
        for path, name in zip(sources, names):
            copy_binary(path, staging / name, token)
        result = probe_group(kind, staging, token)
        if not all(ok for ok, _ in result.values()):
            raise ValueError('\n'.join(f'{name}: {detail}' for name, (ok, detail) in result.items() if not ok))
        check_cancel(token)
        # Use a backup outside the temporary context so a failed rollback cannot delete it.
        backup = target.with_name(f'.{kind}-backup')
        if backup.exists():
            raise OSError(f'Vorherige Sicherung vorhanden: {backup}. Bitte vor Neuimport prüfen.')
        had_target = target.exists()
        if had_target:
            target.rename(backup)
        try:
            staging.rename(target)
        except BaseException:
            if had_target:
                backup.rename(target)
            raise
        if had_target:
            # Publication succeeded; a failed cleanup leaves an explicit recovery copy.
            shutil.rmtree(backup, ignore_errors=True)
        return result
