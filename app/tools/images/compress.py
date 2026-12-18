from io import BytesIO
from functools import partial
from PIL import ImageCms
from .quality import check_cancel, exact_pixels
from .parallel import parallel_results


def encoding_options(target, compression):
    # First try an inexpensive, lossless encoding. More expensive alternatives
    # are only needed if the requested reduction cannot be reached immediately.
    if target == 'PNG':
        return [{'compress_level': 3}, {'compress_level': 6}, {'optimize': True}] if compression else [{'compress_level': 6}]
    if target == 'WEBP':
        return [{'lossless': True, 'exact': True, 'quality': 50, 'method': 2},
                {'lossless': True, 'exact': True, 'quality': 75, 'method': 4},
                {'lossless': True, 'exact': True, 'quality': 100, 'method': 6}] if compression else [{'lossless': True, 'exact': True, 'method': 4}]
    if target == 'JPEG':
        return [{'quality': 100, 'subsampling': 0, 'optimize': True},
                {'quality': 100, 'subsampling': 0, 'optimize': True, 'progressive': True}] if compression else [{'quality': 100, 'subsampling': 0}]
    raise ValueError('Kompression für dieses Format nicht unterstützt.')


def metadata_for(source, prepared, target):
    result = {}
    profile = source.info.get('icc_profile')
    if profile:
        try:
            color = ImageCms.getOpenProfile(BytesIO(profile)).profile.xcolor_space.strip()
        except Exception as exc:
            raise ValueError('ICC-Farbprofil konnte nicht geprüft werden.') from exc
        if color != ('GRAY' if prepared.mode == 'L' else 'RGB'):
            raise ValueError('Farbprofil passt nicht zum verlustfreien Zielfarbmodus.')
        result['icc_profile'] = profile
    if source.info.get('exif'):
        result['exif'] = source.getexif().tobytes()
    if target in ('PNG', 'JPEG') and source.info.get('dpi'):
        result['dpi'] = source.info['dpi']
    return result


def encode_candidate(kwargs, *, prepared, target, metadata, cancel):
    check_cancel(cancel)
    out = BytesIO()
    # Each encoder owns its image object. Shared Pillow objects are not mutated
    # concurrently (save() may update encoder metadata on the image instance).
    image = prepared.copy()
    image.save(out, target, **metadata, **kwargs)
    check_cancel(cancel)
    return out.getvalue()


def choose_encoding(source, prepared, target, original, original_eligible, options, cancel, thread_limit=None):
    reference = prepared.convert('RGBA')
    pixels = reference.tobytes()
    metadata = metadata_for(source, prepared, target)
    # Source is already the decoded, EXIF-oriented original. Avoid decoding it
    # a second time; compare to the intended pixels instead.
    best = original if original_eligible and source.convert('RGBA').tobytes() == pixels else None
    if options.compression is None and best is not None:
        return best
    target_bytes = len(original) * (100 - (options.compression or 0)) // 100
    choices = encoding_options(target, options.compression)
    encode = partial(encode_candidate, prepared=prepared, target=target, metadata=metadata, cancel=cancel)

    def consider(candidate):
        nonlocal best
        check_cancel(cancel)
        # A candidate that cannot improve the verified result need not be decoded.
        if best is not None and len(candidate) >= len(best):
            return
        if exact_pixels(reference, candidate, reference_bytes=pixels):
            best = candidate

    consider(encode(choices[0]))
    if options.compression and (best is None or len(best) > target_bytes):
        # Independent alternative encodings of this image run concurrently.
        # Finish them before starting the next image; keep only verified pixels.
        with_results = parallel_results(encode, choices[1:], cancel, thread_limit)
        try:
            for candidate in with_results:
                consider(candidate)
                if best is not None and len(best) <= target_bytes:
                    break
        finally:
            with_results.close()
    if best is None:
        raise ValueError(f'{target}: Keine pixelidentische Konvertierung möglich; keine Datei gespeichert.')
    return best
