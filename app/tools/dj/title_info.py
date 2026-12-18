"""Direct metadata formatting and media-clock based lower-third timing."""
from pathlib import Path
import math

START = 10.0
END = 15.0
ANIMATION = 0.6


def title_text(path, payload=None):
    """Use container tags first, then media stream tags, then filename."""
    payload = payload or {}
    def clean(value):
        return ' '.join(value.split()) if isinstance(value, str) else ''
    def tags(section):
        return {key.casefold(): clean(value) for key, value in section.get('tags', {}).items()}
    sections = [tags(payload.get('format', {}))]
    sections.extend(tags(s) for s in payload.get('streams', []) if s.get('codec_type') == 'audio')
    sections.extend(tags(s) for s in payload.get('streams', []) if s.get('codec_type') == 'video')
    def first(key):
        return next((section[key] for section in sections if section.get(key)), '')
    stem = clean(Path(path).stem)
    artist, title = first('artist'), first('title')
    if ' - ' in stem:
        left, right = stem.split(' - ', 1)
        artist = artist or clean(left)
        title = title or clean(right)
    return f'{artist or "Unbekannter Interpret"} | {title or stem or "Unbekannter Titel"}'


def badge_frame(mode, state, position):
    """Return reveal fraction and animated highlight, or None when hidden.

    10–15 s is the timed display interval; the exit animation follows it.
    Pausing freezes the media clock; stopped/loaded/ended tracks have no badge.
    """
    if mode == 'off' or state not in ('playing', 'paused') or not math.isfinite(position):
        return None
    if state == 'paused' and position <= .05:
        return None
    if mode == 'all':
        return 1., -1.
    if mode != 'timed' or position < START or position >= END + ANIMATION:
        return None
    if position < START + ANIMATION:
        t = (position - START) / ANIMATION
        return 1. - (1. - t)**3, t
    if position < END:
        return 1., -1.
    t = (position - END) / ANIMATION
    return 1. - t**3, 1. - t
