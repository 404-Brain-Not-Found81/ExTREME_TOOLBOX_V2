"""Ordered DJ playlist files; only absolute local media paths are persisted."""
import json
import os
import tempfile
from pathlib import Path

from app.config import ROOT

PLAYLISTS = ROOT / 'PLAYLISTS'


def playlist_directory():
    PLAYLISTS.mkdir(parents=True, exist_ok=True)
    return PLAYLISTS


def save_playlist(destination, paths):
    destination = Path(destination)
    data = {'version': 1, 'paths': [str(Path(p).absolute()) for p in paths]}
    # Write beside the destination, then replace it only after successful writing.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         dir=destination.parent, prefix='.playlist-',
                                         suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_playlist(source):
    with Path(source).open(encoding='utf-8-sig') as stream:
        data = json.load(stream)
    if (not isinstance(data, dict) or type(data.get('version')) is not int
            or data['version'] != 1 or not isinstance(data.get('paths'), list)):
        raise ValueError('Ungültiges Playlist-Format (Version 1 erwartet).')
    paths = []
    for value in data['paths']:
        if not isinstance(value, str) or not value or '\x00' in value:
            raise ValueError('Ungültiger Dateipfad in der Playlist.')
        path = Path(value)
        if not path.is_absolute():
            raise ValueError('Die Playlist muss absolute Dateipfade enthalten.')
        paths.append(path)
    return paths
