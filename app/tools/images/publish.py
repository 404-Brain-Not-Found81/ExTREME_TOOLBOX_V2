"""Publish completed files without overwriting existing files or originals."""
import os
from pathlib import Path


def publish(staged, destination):
    staged, destination = Path(staged), Path(destination)
    for number in range(100000):
        target = destination / (staged.name if number == 0 else f'{staged.stem}_{number}{staged.suffix}')
        try:
            if os.name == 'nt':
                os.rename(staged, target)  # Windows rename fails if destination exists.
            else:
                os.link(staged, target)  # Atomic no-overwrite publication on POSIX.
                staged.unlink()
            return target
        except FileExistsError:
            continue
    raise OSError('Kein freier Dateiname gefunden.')
