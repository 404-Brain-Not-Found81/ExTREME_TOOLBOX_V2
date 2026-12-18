"""Direct sequential MP4 audio conversion; no result cache, index or database."""
from dataclasses import dataclass
from pathlib import Path
from threading import Event, Lock
import json
import math
import os
import re
import subprocess
import tempfile
from io import BytesIO
from PIL import Image
from app.config import LOGOS
from app.backend.media.paths import media_file

FIELDS = ('artist', 'title', 'album', 'album_artist', 'date', 'genre', 'track',
          'disc', 'composer', 'comment', 'copyright', 'lyrics', 'language')
TECHNICAL = {'major_brand', 'minor_version', 'compatible_brands', 'encoder',
             'handler_name', 'vendor_id', 'creation_time', 'duration', 'rotate'}
ALIASES = {'year': 'date', 'performer': 'artist', 'description': 'comment',
           'albumartist': 'album_artist', 'tracknumber': 'track', 'discnumber': 'disc'}


class Cancelled(Exception):
    pass


@dataclass
class Media:
    path: Path
    tags: dict
    duration: float
    audio: int
    cover: int | None
    cover_codec: str
    preview: bytes
    size: int


def executables():
    paths = tuple(media_file('ffmpeg', name) for name in ('ffmpeg.exe', 'ffprobe.exe'))
    if not all(p.is_file() for p in paths):
        raise ValueError('FFmpeg und FFprobe fehlen. Bitte unter EINSTELLUNGEN → FFMPEG den bin-Ordner importieren.')
    return tuple(map(str, paths))


def collect(paths, check=lambda: None):
    for value in paths:
        check()
        p = Path(value)
        candidates = p.rglob('*') if p.is_dir() else (p,)
        for item in candidates:
            check()
            if item.suffix.lower() == '.mp4' and item.is_file():
                yield item.resolve()


def validate_stem(value):
    # The extension is appended later, so a final dot in the stem is legal.
    if (not value or value != value.strip()
            or len(value.encode('utf-16-le')) > 400 or re.search(r'[<>:"/\\|?*\x00-\x1f]', value)
            or (os.name != 'nt' and len(value.encode('utf-8')) > 240)):
        raise ValueError('Ungültiger MP3-Dateiname (max. 200 UTF-16-Einheiten, keine verbotenen Windows-Zeichen oder Rand-Leerzeichen).')
    if re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³]', value.split('.')[0].rstrip(), re.I):
        raise ValueError('Dieser Dateiname ist unter Windows reserviert.')
    return value


def renamed_tags(tags, stem):
    """Explicit separators define artist/title; otherwise keep the whole title."""
    validate_stem(stem)
    result = dict(tags)
    for separator in (' - ', '-'):
        artist, found, title = stem.partition(separator)
        if found and artist.strip() and title.strip():
            result.update(artist=artist.strip(), title=title.strip())
            break
    else:
        result['title'] = stem
    return result


def default_stem(tags, path):
    artist, title = (tags.get(k, '').strip() for k in ('artist', 'title'))
    value = f'{artist} - {title}' if artist and title else title or artist or path.stem
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', value).strip()[:180].rstrip()
    while len(value.encode('utf-16-le')) > 398 or (os.name != 'nt' and len(value.encode('utf-8')) > 239):
        value = value[:-1].rstrip()
    try:
        return validate_stem(value)
    except ValueError:
        return validate_stem('_' + (value or 'Audio'))


def fallback_cover(size=800):
    with Image.open(LOGOS / 'Logo_2.webp') as source:
        logo = source.convert('RGBA'); logo.thumbnail((int(size*.96), int(size*.96)), Image.Resampling.LANCZOS)
    image = Image.new('RGB', (size, size), 'black')
    image.paste(logo, ((size-logo.width)//2, (size-logo.height)//2), logo)
    out = BytesIO(); image.save(out, 'PNG'); return out.getvalue()


def metadata(payload, audio):
    tags = {}
    for source in (audio.get('tags', {}), payload.get('format', {}).get('tags', {})):
        for name, value in source.items():
            key = ALIASES.get(name.casefold(), name.casefold())
            if key not in TECHNICAL and isinstance(value, str) and '\x00' not in key + value and '=' not in key:
                tags[key] = value
    return tags


class Runner:
    def __init__(self, ffmpeg, ffprobe):
        self.ffmpeg, self.ffprobe = ffmpeg, ffprobe
        self.cancelled = Event(); self.lock = Lock(); self.process = None

    def check(self):
        if self.cancelled.is_set(): raise Cancelled()

    def cancel(self):
        self.cancelled.set()
        with self.lock:
            if self.process is not None and self.process.poll() is None:
                self.process.kill()

    def start(self, args, **kwargs):
        with self.lock:
            self.check()
            self.process = subprocess.Popen(args, stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), **kwargs)
            return self.process

    def finish(self, p):
        with self.lock:
            if self.process is p: self.process = None

    def capture(self, args):
        p = self.start(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            try: out, err = p.communicate(timeout=90)
            except subprocess.TimeoutExpired:
                p.kill(); p.communicate(); raise ValueError('Zeitüberschreitung beim Medienimport.')
            self.check()
            if p.returncode: raise ValueError(err.decode('utf-8', 'replace')[-3000:].strip() or 'Medienanalyse fehlgeschlagen.')
            return out
        finally:
            self.finish(p)

    def inspect(self, path):
        payload = json.loads(self.capture([self.ffprobe, '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(path)]))
        streams = payload.get('streams', [])
        audio = next((s for s in streams if s.get('codec_type') == 'audio' and s.get('disposition', {}).get('default')), None)
        audio = audio or next((s for s in streams if s.get('codec_type') == 'audio'), None)
        if audio is None: raise ValueError('Keine Audiospur vorhanden.')
        cover = next((s for s in streams if s.get('codec_type') == 'video' and s.get('disposition', {}).get('attached_pic')), None)
        tags = metadata(payload, audio)
        if not tags.get('title'):
            if ' - ' in path.stem:
                artist, title = path.stem.split(' - ', 1)
                tags.setdefault('artist', artist); tags['title'] = title
            else: tags['title'] = path.stem
        duration = 0.
        for raw in (audio.get('duration'), payload.get('format', {}).get('duration')):
            try:
                number = float(raw)
                if math.isfinite(number) and number > 0: duration = number; break
            except (TypeError, ValueError): pass
        if cover:
            preview = self.capture([self.ffmpeg, '-nostdin', '-v', 'error', '-i', str(path), '-map', f"0:{cover['index']}", '-frames:v', '1', '-vf', 'scale=320:320:force_original_aspect_ratio=decrease', '-c:v', 'png', '-threads', '1', '-f', 'image2pipe', 'pipe:1'])
            if not preview: raise ValueError('Eingebettetes Titelbild ist nicht lesbar.')
        else:
            preview = fallback_cover(320)
        return Media(path, tags, duration, audio['index'], cover['index'] if cover else None,
                     cover.get('codec_name', '') if cover else '', preview, path.stat().st_size)

    def convert(self, media, tags, stem, folder, progress):
        validate_stem(stem); self.check()
        folder = Path(folder)
        # Private staging directory on the destination filesystem; always cleaned.
        with tempfile.TemporaryDirectory(prefix='.extreme-mp4-', dir=folder) as temp:
            temp = Path(temp); output = temp / 'audio.mp3'
            args = [self.ffmpeg, '-nostdin', '-hide_banner', '-loglevel', 'error', '-nostats', '-progress', 'pipe:1', '-i', str(media.path)]
            if media.cover is None:
                picture = temp / 'cover.png'; picture.write_bytes(fallback_cover())
                args += ['-i', str(picture)]; mapping = '1:v:0'; codec = 'copy'
            else:
                mapping = f'0:{media.cover}'; codec = 'copy' if media.cover_codec in ('mjpeg', 'png') else 'mjpeg'
            args += ['-map', f'0:{media.audio}', '-map', mapping, '-map_metadata', '-1', '-map_chapters', '-1',
                     '-c:a', 'libmp3lame', '-q:a', '0', '-c:v', codec, '-disposition:v:0', 'attached_pic',
                     '-id3v2_version', '3', '-metadata:s:v:0', 'title=Album cover', '-metadata:s:v:0', 'comment=Cover (Front)']
            for key, value in tags.items():
                if value and '=' not in key and '\x00' not in key + value:
                    args += ['-metadata', f'{key}={value}']
            args += ['-f', 'mp3', str(output)]
            errors = []
            p = self.start(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            try:
                last = -1
                with p.stdout:
                    for raw in p.stdout:
                        line = raw.decode('utf-8', 'replace').strip()
                        if line.startswith('out_time_us=') and media.duration:
                            try: percent = max(0, min(99, int(int(line.split('=',1)[1]) / (media.duration * 10000))))
                            except ValueError: continue
                            if percent != last: progress(percent); last = percent
                        elif '=' not in line or line.startswith('['): errors.append(line); errors = errors[-20:]
                p.wait(); self.check()
                if p.returncode or not output.is_file() or not output.stat().st_size:
                    raise ValueError('\n'.join(errors) or 'FFmpeg-Konvertierung fehlgeschlagen.')
                # Publish without overwriting existing tracks (including concurrent writers).
                for i in range(1, 100000):
                    self.check()
                    destination = folder / (f'{stem}.mp3' if i == 1 else f'{stem} ({i}).mp3')
                    try:
                        if os.name == 'nt': os.rename(output, destination)
                        else: os.link(output, destination)
                    except FileExistsError: continue
                    progress(100); return destination
                raise ValueError('Kein freier Ausgabedateiname.')
            finally:
                if p.poll() is None: p.kill(); p.wait()
                self.finish(p)
