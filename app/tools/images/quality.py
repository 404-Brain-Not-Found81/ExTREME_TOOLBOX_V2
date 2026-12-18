from io import BytesIO
from PIL import Image, ImageOps


class Cancelled(Exception):
    pass


def check_cancel(cancel):
    if cancel.is_set():
        raise Cancelled('Abgebrochen')


def exact_pixels(reference, data, reference_bytes=None):
    """Compare all decoded RGBA channels, including RGB under zero alpha."""
    with Image.open(BytesIO(data)) as decoded:
        if getattr(decoded, 'n_frames', 1) != 1:
            return False
        decoded = ImageOps.exif_transpose(decoded).convert('RGBA')
        return decoded.size == reference.size and decoded.tobytes() == (reference.tobytes() if reference_bytes is None else reference_bytes)


def prepare_pixels(source, target, transparent):
    if source.mode not in ('1', 'L', 'LA', 'P', 'PA', 'RGB', 'RGBA', 'RGBX'):
        raise ValueError(f'Farbmodus {source.mode} kann nicht ohne garantierten Präzisionsverlust konvertiert werden.')
    rgba = source.convert('RGBA')
    alpha = rgba.getchannel('A')
    if target == 'JPEG' and alpha.getextrema()[0] != 255:
        raise ValueError('JPEG unterstützt keinen Alphakanal. Erst bewusst als PNG/WEBP ohne Transparenz konvertieren.')
    if target in ('PNG', 'WEBP') and not transparent:
        base = Image.new('RGBA', rgba.size, 'white')
        return Image.alpha_composite(base, rgba).convert('RGB')
    if target == 'JPEG':
        return source.convert('L') if source.mode in ('1', 'L') else rgba.convert('RGB')
    if target == 'PNG' and source.mode in ('1', 'L') and 'transparency' not in source.info:
        return source.convert('L')
    return rgba if ('A' in source.getbands() or 'transparency' in source.info) else rgba.convert('RGB')
