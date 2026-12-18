"""Non-destructive output edits, in EXIF-oriented source pixel coordinates."""
from pathlib import Path
import re
from PIL import Image, ImageOps


def validate_stem(value):
    if not value or value != value.strip() or value.endswith('.') or len(value) > 200 or re.search(r'[<>:"/\\|?*\x00-\x1f]', value):
        raise ValueError('Ungültiger Dateiname (1–200 Zeichen, keine verbotenen Windows-Zeichen oder Rand-Leerzeichen).')
    if re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³]', value.split('.')[0].rstrip(), re.I):
        raise ValueError('Dieser Dateiname ist unter Windows reserviert.')
    return value


def validate_crop(box, size):
    if box is None: return None
    if len(box) != 4 or any(type(v) is not int for v in box):
        raise ValueError('Ungültiger Zuschnittrahmen.')
    l,t,r,b = box; w,h = size
    if not (0 <= l < r <= w and 0 <= t < b <= h):
        raise ValueError('Zuschnittrahmen liegt außerhalb des Bildes.')
    return (l,t,r,b)


def apply_crop(source, box):
    box = validate_crop(box, source.size)
    if box is None: return source
    result = source.crop(box)
    if result.info.get('exif'):
        exif = result.getexif()
        for tag, value in ((256,result.width),(257,result.height)):
            if tag in exif: exif[tag] = value
        if 34665 in exif:
            sub = exif.get_ifd(34665)
            for tag,value in ((40962,result.width),(40963,result.height)):
                if tag in sub: sub[tag] = value
        result.info['exif'] = exif.tobytes()
    return result


def check_crop_source(opened):
    if getattr(opened, 'n_frames', 1) != 1 or opened.format == 'ICO':
        raise ValueError('Mehrbild-, Animations- und ICO-Dateien können nicht zugeschnitten werden.')


def crop_preview(path):
    with Image.open(Path(path)) as opened:
        check_crop_source(opened)
        size = opened.size
        if opened.getexif().get(274) in (5,6,7,8): size = size[::-1]
        if opened.format == 'JPEG': opened.draft('RGB', (1600,1600))
        ImageOps.exif_transpose(opened, in_place=True)
        im = opened
        im.thumbnail((1600,1600), Image.Resampling.LANCZOS)
        from io import BytesIO
        out = BytesIO(); im.convert('RGBA').save(out, 'PNG', compress_level=1)
        return size, out.getvalue()
