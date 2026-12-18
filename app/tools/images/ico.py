from io import BytesIO
import struct
from PIL import Image
from .quality import check_cancel
from .parallel import parallel_results

# Windows desktop, Explorer and high-DPI sizes; modern 32-bit RGBA entries.
ICO_SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256)


def encode_ico(source, source_format, cancel, thread_limit=None, target_bytes=None):
    if source_format not in ('PNG', 'WEBP') or source.width != source.height or source.width < 600:
        raise ValueError('ICO benötigt ein quadratisches PNG/WEBP ab 600 × 600 Pixeln mit Transparenz.')
    if source.mode not in ('RGBA', 'LA', 'P', 'PA', 'RGB'):
        raise ValueError('ICO benötigt einen 8-Bit-Farbmodus mit Transparenz.')
    rgba = source.convert('RGBA')
    if rgba.getchannel('A').getextrema()[0] == 255:
        raise ValueError('ICO benötigt tatsächlich transparente oder teiltransparente Pixel.')
    def resize(size):
        check_cancel(cancel)
        return rgba.resize((size, size), Image.Resampling.LANCZOS)
    frames = list(parallel_results(resize, ICO_SIZES, cancel, thread_limit))
    out = BytesIO()
    frames[-1].save(out, 'ICO', sizes=[(n,n) for n in ICO_SIZES], append_images=frames[:-1])
    data = out.getvalue()
    if target_bytes is not None and len(data) > target_bytes:
        # Donor ICO fallback: encode all sizes as optimized PNG blocks in a single ICO.
        def png(frame):
            check_cancel(cancel)
            b = BytesIO(); frame.save(b, 'PNG', optimize=True)
            return b.getvalue()
        blocks = list(parallel_results(png, frames, cancel, thread_limit))
        header = bytearray(struct.pack('<HHH', 0, 1, len(frames)))
        offset = 6 + 16 * len(frames)
        for frame, block in zip(frames, blocks):
            n = frame.width % 256
            header.extend(struct.pack('<BBBBHHII', n, n, 0, 0, 1, 32, len(block), offset))
            offset += len(block)
        if offset < len(data): data = bytes(header) + b''.join(blocks)
    with Image.open(BytesIO(data)) as decoded:
        if decoded.ico.sizes() != {(n,n) for n in ICO_SIZES}:
            raise ValueError('ICO-Größenprüfung fehlgeschlagen.')
        for frame in frames:
            check_cancel(cancel)
            actual = decoded.ico.getimage(frame.size).convert('RGBA')
            if actual.tobytes() != frame.tobytes():
                raise ValueError('ICO-Kanalprüfung fehlgeschlagen.')
    return data
