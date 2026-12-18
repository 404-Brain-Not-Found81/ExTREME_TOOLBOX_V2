"""Streaming, time-based display envelope; no persisted data or result cache."""
import math
from array import array
import sys

RATE = 12000
CHANNELS = 2
MAX_BINS = 3600


def duration_from_probe(payload):
    streams = payload.get('streams', [])
    if not any(s.get('codec_type') in ('audio', 'video') for s in streams):
        raise ValueError('Keine Audio- oder Videospur gefunden.')
    values = []
    for value in [payload.get('format', {}).get('duration'), *(s.get('duration') for s in streams)]:
        try:
            number = float(value)
            if math.isfinite(number) and number > 0:
                values.append(number)
        except (ValueError, TypeError):
            pass
    if not values:
        raise ValueError('Mediendauer konnte nicht ermittelt werden.')
    # Container duration reflects the playback timeline, including track offsets.
    try:
        total = float(payload.get('format', {}).get('duration'))
        if math.isfinite(total) and total > 0:
            return total, any(s.get('codec_type') == 'audio' for s in streams)
    except (ValueError, TypeError):
        pass
    return max(values), any(s.get('codec_type') == 'audio' for s in streams)


class Envelope:
    def __init__(self, duration):
        self.frames_per_bin = max(RATE // 40, math.ceil(duration * RATE / MAX_BINS))
        self.step = self.frames_per_bin / RATE
        self.bin_samples = self.frames_per_bin * CHANNELS
        self.bins = []
        self.pending = b''
        self.samples = 0
        self.low = self.high = 0
        self.frame_count = 0

    def feed(self, raw):
        raw = self.pending + raw
        size = len(raw) - len(raw) % (2 * CHANNELS)
        self.pending = raw[size:]
        if not size:
            return
        values = array('h'); values.frombytes(raw[:size])
        if sys.byteorder != 'little': values.byteswap()
        self.frame_count += len(values) // CHANNELS
        offset = 0
        while offset < len(values):
            count = min(self.bin_samples - self.samples, len(values) - offset)
            part = values[offset:offset+count]
            self.low = min(self.low, min(part)); self.high = max(self.high, max(part))
            self.samples += count; offset += count
            if self.samples == self.bin_samples:
                self._append()

    def _append(self):
        self.bins.append((self.low / 32768, self.high / 32768))
        self.low = self.high = self.samples = 0
        # Handle malformed duration estimates without unbounded envelope memory.
        if len(self.bins) >= MAX_BINS * 2:
            old = self.bins
            self.bins = [(min(old[i][0], old[i+1][0]), max(old[i][1], old[i+1][1]))
                         for i in range(0, len(old), 2)]
            self.frames_per_bin *= 2; self.bin_samples *= 2; self.step *= 2

    def finish(self):
        if self.pending:
            raise ValueError('Unvollständige PCM-Daten.')
        if self.samples:
            self._append()


def probe_args(path):
    return ['-v', 'error', '-show_entries', 'format=duration:format_tags=artist,title:stream=codec_type,duration:stream_tags=artist,title', '-of', 'json', str(path)]


def decode_args(path, threads):
    return ['-nostdin', '-hide_banner', '-loglevel', 'error', '-threads', str(max(1, threads)),
            '-i', str(path), '-map', '0:a:0', '-vn', '-sn', '-dn',
            '-af', f'aresample={RATE}:async=1:first_pts=0', '-ac', str(CHANNELS),
            '-ar', str(RATE), '-c:a', 'pcm_s16le', '-f', 's16le', 'pipe:1']
