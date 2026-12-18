from pathlib import Path
from .quality import check_cancel


def save_unique(directory, source, suffix, data, cancel, *, stem=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for number in range(100000):
        check_cancel(cancel)
        name = f'{Path(source).stem if stem is None else stem}{"" if number == 0 else "_"+str(number)}{suffix}'
        target = directory / name
        try:
            stream = target.open('xb')
        except FileExistsError:
            continue
        try:
            with stream:
                for offset in range(0, len(data), 1024*1024):
                    check_cancel(cancel)
                    stream.write(data[offset:offset+1024*1024])
            check_cancel(cancel)
            return target
        except BaseException:
            target.unlink(missing_ok=True)
            raise
    raise OSError('Kein freier Dateiname gefunden.')
