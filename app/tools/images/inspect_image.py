from pathlib import Path
from io import BytesIO
from PIL import Image, ImageOps


def inspect_image(path, crop=None):
    path = Path(path)
    with Image.open(path) as image:
        fmt = image.format or '?'
        size = image.size
        if image.getexif().get(274) in (5,6,7,8): size = size[::-1]
        # Decoder-side JPEG scaling avoids full-resolution thumbnail decoding.
        if fmt == 'JPEG' and crop is None:
            image.draft('RGB', (320, 320))
        if crop is not None:
            from .edit import apply_crop, check_crop_source
            check_crop_source(image)
        ImageOps.exif_transpose(image, in_place=True)
        if crop is not None:
            image = apply_crop(image, crop); size = image.size
        if image.mode in ('P', '1'): image = image.convert('RGBA')
        image.thumbnail((256, 160), Image.Resampling.LANCZOS, reducing_gap=2.0)
        buf = BytesIO(); image.convert('RGBA').save(buf, 'PNG', compress_level=1)
        return fmt, size, path.stat().st_size, buf.getvalue()
