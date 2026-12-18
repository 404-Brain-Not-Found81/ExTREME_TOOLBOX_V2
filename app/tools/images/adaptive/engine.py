"""Adapter from Toolbox jobs to the supplied LETZ_FETZ compression engine."""
from io import BytesIO
from pathlib import Path
import math
import os
from PIL import Image, ImageCms
from ..quality import check_cancel
from ..parallel import cpu_threads
from . import config as C
from .imaging import Source, Rung, prepare, ladder_for, _webp_is_lossless, _has_alpha
from .quality import Reference, estimate_jpeg_quality, cv2
from .compressor import choose


def probe_limit(pixels, requested):
    """Bound full-resolution encoder/SSIM scratch memory, not CPU availability."""
    available = None
    if os.name == 'nt':
        import ctypes
        class Memory(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('total','avail','total_page','avail_page','total_virtual','avail_virtual','extended')]
        state = Memory(); state.length = ctypes.sizeof(state)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
            available = state.avail
    else:
        try:
            available = os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
            limit = Path('/sys/fs/cgroup/memory.max').read_text().strip()
            if limit != 'max':
                available = min(available, max(1, int(limit) - int(Path('/sys/fs/cgroup/memory.current').read_text())))
        except (OSError, ValueError, AttributeError):
            pass
    # Each candidate may need multiple full-size buffers; bound simultaneous probes.
    budget = int((available or 2 * 1024**3) * .55)
    return max(1, min(requested or cpu_threads(), budget // max(96*1024**2, pixels*80)))


class ProtectedReference:
    def __init__(self, image, preserve_alpha):
        self.image = image
        self.reference = None
        from threading import Lock
        self.lock = Lock()
        self.alpha = image.convert('RGBA').getchannel('A').tobytes() if preserve_alpha else None
        self.high_depth = image.mode in ('I;16', 'I;16B', 'I;16L', 'I;16N', 'I')

    def ssim(self, decoded, pool=None):
        if decoded.size != self.image.size:
            return -1.0
        if self.high_depth:
            import numpy as np
            return 1.0 if np.array_equal(np.asarray(decoded), np.asarray(self.image)) else -1.0
        if self.alpha is not None and decoded.convert('RGBA').getchannel('A').tobytes() != self.alpha:
            return -1.0
        # Exact equality also handles a PNG palette reduction or mode change.
        if decoded.mode == self.image.mode and decoded.mode not in ('P','PA') and decoded.tobytes() == self.image.tobytes():
            return 1.0
        if (decoded.mode != self.image.mode or decoded.mode in ('P','PA')) and decoded.convert('RGBA').tobytes() == self.image.convert('RGBA').tobytes():
            return 1.0
        if self.reference is None:
            with self.lock:
                if self.reference is None:
                    self.reference = Reference(self.image)
        q = self.reference.ssim(decoded, pool)
        return min(1.0, q) if math.isfinite(q) else -1.0



def encode_adaptive(path, source, fmt, target, original, eligible, options, cancel, thread_limit, *, keep_tables=False):
    check_cancel(cancel)
    if eligible and options.compression is None:
        return original, 'Original unverändert · SSIM 1.00000', 1.0, False
    exif = source.getexif()
    jpeg_q = estimate_jpeg_quality(source) if keep_tables else None
    lossless = fmt != 'JPEG' and (fmt != 'WEBP' or _webp_is_lossless(str(path)))
    if fmt == 'TIFF':
        lossless = str(source.info.get('compression', '')).lower() not in ('jpeg', 'tiff_jpeg')
    src = Source(str(path), source, fmt, len(original), False, lossless, jpeg_q,
                 source.info.get('icc_profile'), exif if len(exif) else None, source.info.get('dpi'))
    p = prepare(src, target, transpose=False)
    p.keep_ok = p.keep_ok and keep_tables
    if p.exif is not None: p.exif = p.exif.tobytes()
    # Explicit removal of alpha uses the Toolbox's white background convention.
    if target in ('PNG', 'WEBP') and options.format != 'ORIGINAL' and not options.transparent and _has_alpha(p.image):
        p.image = Image.alpha_composite(Image.new('RGBA', p.image.size, 'white'), p.image.convert('RGBA')).convert('RGB')
        p.keep_ok = False
    if p.icc:
        try:
            color = ImageCms.getOpenProfile(BytesIO(p.icc)).profile.xcolor_space.strip()
        except Exception as exc:
            raise ValueError('ICC-Farbprofil konnte nicht geprüft werden.') from exc
        if color == 'GRAY' and p.image.mode not in ('L', 'LA', '1', 'I;16', 'I'):
            # Grayscale source encoded as RGB by WEBP: retain color appearance via ICC conversion.
            if source.mode not in ('L', 'LA'):
                raise ValueError('ICC-Farbprofil passt nicht zum Zielfarbmodus.')
            srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
            converted = ImageCms.profileToProfile(p.image.convert('L'), ImageCms.ImageCmsProfile(BytesIO(p.icc)), srgb, outputMode='RGB')
            if target == 'WEBP' and _has_alpha(p.image):
                converted.putalpha(p.image.convert('RGBA').getchannel('A'))
            p.image = converted; p.icc = srgb.tobytes()
        elif color == 'CMYK' and p.image.mode != 'CMYK':
            raise ValueError('ICC-Farbprofil passt nicht zum Zielfarbmodus.')
    if cv2 is not None:
        cv2.setNumThreads(1)
    rungs = ladder_for(target, p, src)
    replaced_lossless = eligible and target == 'WEBP' and rungs[0].lossless
    if replaced_lossless:
        # Original pixels already satisfy the highest quality rung; avoid an expensive
        # redundant lossless WEBP encode before testing the target size.
        rungs[0] = Rung('Original', lambda: original, True)
    # No optional palette/quality reduction when only converting. JPEG may still be lossy.
    if options.compression is None:
        if target == 'WEBP':
            from .imaging import encode_webp
            rungs = [Rung('WEBP verlustfrei', lambda: encode_webp(p, None, lossless=True), True)]
        else:
            rungs = rungs[:1]
    target_bytes = None if options.compression is None else max(1, len(original)*(100-options.compression)//100)
    preserve_alpha = target in ('PNG', 'WEBP') and (options.format == 'ORIGINAL' or options.transparent) and _has_alpha(p.image)
    reference = ProtectedReference(p.image, preserve_alpha)
    try:
        choice = choose(rungs, target_bytes, reference, C.SSIM_GUARD,
                        threads=probe_limit(p.image.width*p.image.height, thread_limit), cancel=cancel)
    except ValueError as exc:
        if eligible and str(exc).startswith('Qualitätsschutz SSIM'):
            return original, 'Original unverändert · SSIM 1.00000 · Qualitätsschutz', 1.0, True
        # WEBP sourced from lossy codecs may require a lossless fallback for the guard.
        if target == 'WEBP' and not rungs[0].lossless and str(exc).startswith('Qualitätsschutz SSIM'):
            from .imaging import encode_webp
            choice = choose([Rung('WEBP verlustfrei', lambda: encode_webp(p, None, lossless=True), True)], target_bytes, reference, C.SSIM_GUARD, threads=1, cancel=cancel)
        else:
            raise
    check_cancel(cancel)
    if replaced_lossless and len(choice.data) >= len(original):
        from .imaging import encode_webp
        candidate = choose([Rung('WEBP verlustfrei', lambda: encode_webp(p, None, lossless=True), True)], target_bytes, reference, C.SSIM_GUARD, threads=1, cancel=cancel)
        if len(candidate.data) < len(choice.data):
            candidate.guard_limited = choice.guard_limited
            choice = candidate
    if eligible and len(choice.data) >= len(original):
        return original, 'Original unverändert · SSIM 1.00000', 1.0, choice.guard_limited
    note = f'{choice.label} · SSIM {choice.ssim:.5f}'
    if choice.guard_limited:
        note += ' · Qualitätsschutz'
    if target == 'JPEG' and _has_alpha(source):
        note += ' · Hintergrund Weiß (JPEG ohne Alpha)'
    if source.mode in ('I;16','I;16B','I;16L','I;16N','I','F') and p.image.mode != source.mode:
        note += ' · Farb-/Bittiefenkonvertierung'
    return choice.data, note, choice.ssim, choice.guard_limited
