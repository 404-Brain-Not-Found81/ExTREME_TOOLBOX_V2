from dataclasses import dataclass
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageOps
from .quality import check_cancel, prepare_pixels
from .compress import choose_encoding
from .ico import encode_ico
from .output import save_unique
from .edit import apply_crop, check_crop_source, validate_stem

EXTENSIONS = {'PNG': '.png', 'WEBP': '.webp', 'JPEG': '.jpg', 'ICO': '.ico'}


@dataclass(frozen=True)
class Result:
    path: Path
    original_bytes: int
    output_bytes: int
    message: str
    ssim: float | None = None
    guard_limited: bool = False
    target_reached: bool | None = None


def convert_image(path, directory, options, cancel, thread_limit=None, *, output_stem=None, crop=None):
    score = None; limited = False
    check_cancel(cancel)
    path = Path(path); original = path.read_bytes()
    check_cancel(cancel)
    with Image.open(BytesIO(original)) as opened:
        fmt = opened.format
        target = fmt if options.format == 'ORIGINAL' else ('JPEG' if options.format == 'JPG' else options.format)
        if target not in EXTENSIONS:
            raise ValueError('Originalformat nicht unterstützt; bitte ein Zielformat wählen.')
        multi = getattr(opened, 'n_frames', 1) != 1
        orientation = opened.getexif().get(274, 1)
        if fmt == 'ICO' and target != 'ICO':
            raise ValueError('ICO mit mehreren Auflösungen wird nicht auf ein Einzelbild reduziert.')
        if multi and (crop is not None or target == 'ICO'):
            raise ValueError('Mehrbild-/Animationsdatei kann nicht zugeschnitten oder als ICO konvertiert werden.')
        if multi and target == fmt and crop is None and (options.transparent or options.format == 'ORIGINAL'):
            data = original; note = 'Mehrbild-/Animationsdatei unverändert übernommen'
        else:
            if multi and (options.strict_lossless or fmt not in ('GIF','PNG','WEBP')):
                raise ValueError('Mehrbild-/Animationsdatei wird nicht auf ein Einzelbild reduziert.')
            if options.strict_lossless:
                if fmt == 'PNG' and original[24] == 16:
                    raise ValueError('16-Bit-PNG wird im strikten Modus nicht auf 8 Bit reduziert.')
                if fmt == 'TIFF':
                    bits = opened.tag_v2.get(258, (8,))
                    if any(n > 8 for n in (bits if isinstance(bits, tuple) else (bits,))):
                        raise ValueError('TIFF mit mehr als 8 Bit pro Kanal wird nicht reduziert.')
            ImageOps.exif_transpose(opened, in_place=True)
            source = opened
            if crop is not None:
                check_crop_source(opened)
                source = apply_crop(source, crop)
            check_cancel(cancel)
            note = 'Pixelidentisch'
            if target == 'ICO':
                if crop is None and fmt == 'ICO' and options.format == 'ORIGINAL':
                    data = original; note = 'ICO unverändert übernommen'
                else:
                    if source.info.get('icc_profile'):
                        from PIL import ImageCms
                        profile = ImageCms.getOpenProfile(BytesIO(source.info['icc_profile']))
                        if 'srgb' not in ImageCms.getProfileName(profile).lower():
                            raise ValueError('ICO-Konvertierung mit Nicht-sRGB-Farbprofil nicht möglich.')
                    data = encode_ico(source, fmt, cancel, thread_limit,
                                      None if options.compression is None else len(original)*(100-options.compression)//100); note = '15 RGBA-Icongrößen; notwendige Skalierung'
            else:
                transparent = options.transparent if options.format != 'ORIGINAL' else True
                eligible = not multi and crop is None and fmt == target and (transparent or ('A' not in source.getbands() and 'transparency' not in source.info))
                if options.strict_lossless:
                    prepared = prepare_pixels(source, target, transparent)
                    data = choose_encoding(source, prepared, target, original, eligible, options, cancel, thread_limit)
                    score = 1.0
                else:
                    from .adaptive.engine import encode_adaptive
                    data, note, score, limited = encode_adaptive(path, source, fmt, target, original, eligible, options, cancel, thread_limit,
                                                 keep_tables=fmt=='JPEG' and crop is None and orientation in (1,None))
                if target in ('PNG', 'WEBP') and not transparent:
                    note += ' · Hintergrund Weiß'
            if multi: note = 'Nur erstes Animationsbild; ' + note
            if crop is not None: note = 'Zugeschnitten; ' + note
        check_cancel(cancel)
    suffix = '.jpeg' if target == 'JPEG' and (options.format == 'JPEG' or (options.format=='ORIGINAL' and path.suffix.lower()=='.jpeg')) else EXTENSIONS[target]
    output = save_unique(directory, path, suffix, data, cancel, stem=validate_stem(output_stem) if output_stem is not None else None)
    percent = (1 - len(data)/len(original))*100
    message = f'{note}; {percent:+.2f}% Platzersparnis' if percent < 99.995 else f'{note}; >99.99% Platzersparnis'
    if options.compression is not None and len(data)*100 > len(original)*(100-options.compression):
        message += f' (Ziel {options.compression}% nicht erreicht)'
    reached = None if options.compression is None else len(data)*100 <= len(original)*(100-options.compression)
    return Result(output, len(original), len(data), message, score, limited, reached)
