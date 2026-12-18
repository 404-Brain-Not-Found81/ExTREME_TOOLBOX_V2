"""Local MP3 selection, bounded waveform analysis and sample-based trimming."""
import array

try:
    import numpy as np
except ImportError:  # standalone converter keeps its original minimal requirements
    np = None
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from .media import (FLAGS, MediaProcessError, ensure_output,
                    image_mime, positive_duration, publish, run, with_source, popen, check_cancelled)


def mp3_info(tools, path, cwd):
    info = json.loads(run([tools.exe('ffprobe'), '-v', 'error', '-threads', '1',
        '-select_streams', 'a:0', '-show_entries',
        'stream=codec_name,sample_rate,channels,duration:format=duration:format_tags',
        '-of', 'json', path], cwd=cwd))
    audio = next(iter(info.get('streams', [])), {})
    if audio.get('codec_name') != 'mp3':
        raise RuntimeError('Die ausgewählte Datei enthält keine MP3-Audiospur.')
    rate, channels = int(audio['sample_rate']), int(audio['channels'])
    if rate <= 0 or channels not in (1, 2):
        raise RuntimeError('Ungültiges MP3-Audioformat.')
    return rate, channels, positive_duration(audio.get('duration'), info.get('format', {}).get('duration')), info.get('format', {}).get('tags', {})


def pcm_command(tools, path, start=None, end=None):
    cmd = [tools.exe('ffmpeg'), '-v', 'error', '-nostdin', '-threads', '1',
           '-i', path, '-map', '0:a:0', '-vn', '-sn', '-dn', '-filter_threads', '1']
    if start is not None:
        cmd += ['-af', f'atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS']
    return cmd


def process_error(errors, code):
    errors.seek(0, os.SEEK_END)
    errors.seek(max(0, errors.tell() - 1800))
    return MediaProcessError(errors.read().decode('utf-8', 'replace').strip() or f'FFmpeg Exit {code}')


def waveform(tools, source, cwd, rate, channels, estimate):
    # Full-rate signed extrema, across both channels. Bounded memory even for
    # long files and misleading MP3 duration headers. No decoded file on disk.
    block = max(1, math.ceil(rate * estimate / 1800))
    block = min(block, 65536)  # bound a single read; merge dynamically below
    peaks, pending, total = [], b'', 0
    low, high, used = 32767, -32768, 0
    args = pcm_command(tools, source) + ['-c:a', 'pcm_s16le', '-f', 's16le', 'pipe:1']
    with tempfile.TemporaryFile() as errors:
        with popen([str(x) for x in args], cwd=cwd, stdout=subprocess.PIPE,
                              stderr=errors, creationflags=FLAGS) as p:
            try:
                while True:
                    raw = p.stdout.read(65536)
                    if not raw:
                        break
                    raw = pending + raw
                    size = len(raw) // (2 * channels) * (2 * channels)
                    pending = raw[size:]
                    if np is not None:
                        values = np.frombuffer(raw, dtype='<i2', count=size // 2)
                    else:
                        values = array.array('h'); values.frombytes(raw[:size])
                        if sys.byteorder != 'little': values.byteswap()
                    pos = 0
                    while pos < len(values):
                        n = min((block - used) * channels, len(values) - pos)
                        segment = values[pos:pos+n]
                        if np is not None:
                            lo, hi = int(segment.min()), int(segment.max())
                        else:
                            lo, hi = min(segment), max(segment)
                        low, high = min(low, lo), max(high, hi)
                        pos += n; used += n // channels; total += n // channels
                        if used == block:
                            peaks.append([low, high]); used = 0; low, high = 32767, -32768
                            if len(peaks) == 3600:
                                peaks = [[min(a[0], b[0]), max(a[1], b[1])] for a, b in zip(peaks[::2], peaks[1::2])]
                                block *= 2
                code = p.wait()
                if code: raise process_error(errors, code)
            finally:
                if p.poll() is None: p.kill()
    if used: peaks.append([low, high])
    if not total: raise RuntimeError('Die MP3 enthält keine dekodierbaren Audiodaten.')
    return peaks, block, total


def decoded_count(tools, path, cwd, channels):
    args = pcm_command(tools, path) + ['-c:a', 'pcm_s16le', '-f', 's16le', 'pipe:1']
    with tempfile.TemporaryFile() as errors:
        with popen([str(x) for x in args], cwd=cwd, stdout=subprocess.PIPE,
                              stderr=errors, creationflags=FLAGS) as p:
            total = 0
            while chunk := p.stdout.read(262144): total += len(chunk)
            code = p.wait()
            if code: raise process_error(errors, code)
    return total // (2*channels)


def read_id3(path):
    from mutagen.id3 import ID3, ID3NoHeaderError
    try: return ID3(path, translate=False)
    except ID3NoHeaderError: return ID3()


def signature(path):
    s = path.stat()
    return s.st_size, s.st_mtime_ns


def metadata(path):
    tags = read_id3(path)
    cover = None
    pictures = tags.getall('APIC')
    if pictures:
        pic = next((p for p in pictures if p.type == 3), pictures[0])
        try: image_mime(pic.data); cover = pic.data
        except RuntimeError: pass  # unsupported preview formats remain in original ID3
    return str(tags.get('TIT2') or ''), cover


def analyze(tools, path, metadata_future=None, before=None):
    before = signature(path) if before is None else before
    def work(source, cwd):
        local = source.name if cwd else source
        rate, channels, estimate, fmt = mp3_info(tools, local, cwd)
        peaks, block, frames = waveform(tools, local, cwd, rate, channels, estimate)
        return rate, channels, frames, peaks, block, fmt
    rate, channels, frames, peaks, block, fmt = with_source(path, path.parent, work)
    title, cover = metadata_future.result() if metadata_future is not None else metadata(path)
    title = title or fmt.get('title') or path.stem
    if signature(path) != before: raise RuntimeError('Quelldatei wurde während der Analyse verändert.')
    return dict(rate=rate, channels=channels, frames=frames, duration=frames/rate,
                peaks=peaks, block=block, title=title, cover=cover, signature=before,
                minimum_frames=min(frames, math.ceil(rate*0.05)))


def bounds(info, start, end):
    if type(start) not in (int, float) or type(end) not in (int, float):
        raise RuntimeError('Ungültige Schnittmarkierungen.')
    if not math.isfinite(start) or not math.isfinite(end) or not 0 <= start < end <= info['duration'] + 0.000001:
        raise RuntimeError('Start und Ende müssen innerhalb der Audiodauer liegen.')
    a = round(start * info['rate']); b = min(info['frames'], round(end * info['rate']))
    if not 0 <= a < b <= info['frames']:
        raise RuntimeError('Der gewählte Bereich ist zu kurz.')
    return a, b


def copy_tags(source, target, tags, replacement_cover, a, b, rate, fallback_title):
    from mutagen.id3 import APIC, TIT2, TLEN
    from mutagen.apev2 import APEv2, APENoHeaderError
    version = 3 if tags.version[:2] == (2, 3) else 4
    if tags.version[:2] == (2, 2): tags.update_to_v24()
    # FFmpeg's newly generated Xing/LAME header is NOT copied from the source.
    # Drop stale offsets, seek tables and old encoder-delay private metadata.
    for key in ('ASPI', 'SEEK', 'MLLT', 'ETCO', 'SYTC', 'POSS', 'RBUF', 'TSIZ', 'RVA2', 'RVAD', 'RGAD'):
        tags.delall(key)
    for key in list(tags.keys()):
        frame = tags[key]
        if frame.FrameID in ('PRIV', 'TXXX', 'COMM') and any(x in (key + ' ' + str(getattr(frame, 'desc', '')) + ' ' + str(getattr(frame, 'owner', ''))).lower() for x in ('itunsmpb', 'itunnorm', 'mp3gain', 'replaygain', 'encoder delay')):
            del tags[key]
    start_ms, end_ms = round(a*1000/rate), round(b*1000/rate)
    # Synchronized lyrics retain only entries inside the excerpt, rebased to zero.
    for lyrics in tags.getall('SYLT'):
        if lyrics.format == 2:
            lo, hi = start_ms, end_ms
        elif lyrics.format == 1:
            frame_samples = 1152 if rate >= 32000 else 576
            lo, hi = a/frame_samples, b/frame_samples
        else:
            tags.delall(lyrics.HashKey); continue
        lyrics.text = [(text, max(0, round(stamp-lo))) for text, stamp in lyrics.text if lo <= stamp < hi]
    removed = set()
    for chapter in tags.getall('CHAP'):
        if chapter.end_time <= start_ms or chapter.start_time >= end_ms:
            removed.add(chapter.element_id); del tags[chapter.HashKey]
        else:
            chapter.start_time = max(0, chapter.start_time-start_ms)
            chapter.end_time = min(end_ms, chapter.end_time)-start_ms
            chapter.start_offset = chapter.end_offset = 0xffffffff
    for toc in tags.getall('CTOC'):
        toc.child_element_ids = [x for x in toc.child_element_ids if x not in removed]
    if 'TLEN' in tags: tags.add(TLEN(encoding=3 if version == 4 else 1, text=[str(round((b-a)*1000/rate))]))
    if 'TIT2' not in tags: tags.add(TIT2(encoding=3 if version == 4 else 1, text=[fallback_title]))
    if replacement_cover is not None:
        tags.add(APIC(encoding=0, mime='image/png', type=3, desc='Album cover', data=replacement_cover))
    # Keep ID3v1 only if the input had it; preserve original ID3v2 revision when possible.
    with source.open('rb') as f:
        f.seek(max(0, source.stat().st_size-128)); v1 = f.read(3) == b'TAG'
    tags.save(target, v2_version=version, v1=2 if v1 else 0, padding=lambda p: max(0, p.padding))
    try: ape = APEv2(source)
    except APENoHeaderError: return
    for key in list(ape.keys()):
        if key.lower() in ('length', 'duration', 'tlen') or any(s in key.lower() for s in ('replaygain', 'mp3gain', 'itunsmpb')): del ape[key]
    if ape: ape.save(target)


def export(tools, path, info, a, b, placeholder, progress, folder):
    if signature(path) != info['signature']: raise RuntimeError('Quelldatei verändert. Bitte erneut auswählen.')
    if b-a < info['minimum_frames']:
        raise RuntimeError('Der MP3-Schnitt muss mindestens 50 ms lang sein (bei kürzeren Quellen: gesamte Datei).')
    folder = ensure_output(folder)
    rate = info['rate']; duration = (b-a)/rate
    def work(source, stage):
        cwd = stage or folder; local = source.name if stage else source
        temp = cwd / f'.letz-trim-{uuid.uuid4().hex}.part.mp3'
        # Read original tags once per attempt, not from analysis. Reserve their
        # space in advance to avoid a complete MP3 rewrite in the usual case.
        tags = read_id3(path)
        replacement_cover = None if tags.getall('APIC') else placeholder
        padding = min(32*1024*1024, getattr(tags, 'size', 0) + len(replacement_cover or b'') + 4096)
        try:
            args = pcm_command(tools, local, a, b) + ['-y', '-stats_period', '0.25', '-progress', 'pipe:1', '-nostats',
                '-map_metadata', '-1', '-c:a', 'libmp3lame', '-q:a', '0', '-threads:a', '1',
                '-id3v2_version', '4', '-metadata_header_padding', str(padding), '-f', 'mp3', temp.name]
            with tempfile.TemporaryFile() as errors:
                with popen([str(x) for x in args], cwd=cwd, stdout=subprocess.PIPE, stderr=errors,
                                      text=True, encoding='utf-8', errors='replace', creationflags=FLAGS) as p:
                    for line in p.stdout:
                        if line.startswith('out_time_us='):
                            try: progress(min(95, max(0, int(line.split('=',1)[1])/1e6/duration*95)))
                            except ValueError: pass
                    code = p.wait()
                    if code: raise process_error(errors, code)
            copy_tags(path, temp, tags, replacement_cover, a, b, rate, info['title'])
            # Decode-count validation verifies the audible samples, not MP3 frame padding.
            actual = decoded_count(tools, temp.name, cwd, info['channels'])
            if actual != b-a:
                raise RuntimeError(f'Ausgabekontrolle: {actual} statt {b-a} Audiosamples.')
            if signature(path) != info['signature']: raise RuntimeError('Quelldatei während des Exports verändert.')
            check_cancelled()
            progress(99)
            return publish(temp, folder, path.stem)
        finally: temp.unlink(missing_ok=True)
    return with_source(path, folder, work, allow_temp=False)


def wav_header(rate, channels, frames):
    n = frames*channels*2
    if n > 0xffffffff-36: raise RuntimeError('Der Vorschaubereich ist zu groß für WAV. Bitte kürzer wählen.')
    return struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', n+36, b'WAVE', b'fmt ', 16, 1, channels,
                       rate, rate*channels*2, channels*2, 16, b'data', n)


def stream_preview(tools, path, info, a, b, begin, write):
    if signature(path) != info['signature']: raise RuntimeError('Quelldatei verändert. Bitte erneut auswählen.')
    header = wav_header(info['rate'], info['channels'], b-a)
    def work(source, cwd):
        args = pcm_command(tools, source.name if cwd else source, a, b) + ['-c:a','pcm_s16le','-f','s16le','pipe:1']
        with tempfile.TemporaryFile() as errors:
            with popen([str(x) for x in args], cwd=cwd, stdout=subprocess.PIPE,
                                  stderr=errors, creationflags=FLAGS) as p:
                try:
                    chunk = p.stdout.read(65536)
                    if not chunk: raise process_error(errors, p.wait())
                    begin(len(header) + (b-a)*info['channels']*2)
                    write(header); write(chunk)
                    while chunk := p.stdout.read(65536): write(chunk)
                    if p.wait(): raise RuntimeError('Audio-Vorschau konnte nicht vollständig dekodiert werden.')
                finally:
                    if p.poll() is None: p.kill()
    with_source(path, path.parent, work)

