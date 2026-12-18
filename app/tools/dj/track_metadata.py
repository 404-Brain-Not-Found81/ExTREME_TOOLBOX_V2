"""Read the MP3 tags from the existing ffprobe response, without another scan."""
from pathlib import Path


def track_metadata(path, payload=None):
    path = Path(path)
    if path.suffix.lower() != '.mp3':
        return None
    tags = (payload or {}).get('format', {}).get('tags', {})
    def value(key):
        for name, text in tags.items():
            if name.casefold() == key and isinstance(text, str):
                return ' '.join(text.split())
        return ''
    return value('artist') or 'Unbekannter Interpret', value('title') or path.stem
