"""Qualitätsmessung für den Qualitätsschutz.

Enthält
* eine exakte, speicherschonende SSIM-Implementierung (reines NumPy),
* die gewichtete Farb-SSIM (Y:Cb:Cr = 6:1:1, Standard in der Codec-Bewertung),
* die Schätzung der Qualitätsstufe einer vorhandenen JPEG-Datei.

Alle Werte werden bei jedem Aufruf neu berechnet (kein Cache, kein Index).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

try:                                   # OpenCV: SIMD-optimierte, exakte Fenstersummen
    import cv2
except ImportError:                    # Fallback: reines NumPy (gleiches Ergebnis, langsamer)
    cv2 = None

# --- SSIM-Parameter (Wang et al. 2004) -------------------------------------
WIN = 8                      # gleitendes 8x8-Fenster (Raster der JPEG-Blöcke)
_N = WIN * WIN
_C1 = (0.01 * 255) ** 2
_C2 = (0.03 * 255) ** 2
_C1N2 = _C1 * _N * _N        # Konstanten auf Fenstersummen skaliert
_C2N2 = _C2 * _N * _N
STRIP_ROWS = 256             # Streifenhöhe -> Speicherbedarf unabhängig von der Bildgröße

# Gewichtung der Farbkanäle (6:1:1 für Y, Cb, Cr)
W_Y, W_CB, W_CR = 6 / 8, 1 / 8, 1 / 8


def _window_sums(z: np.ndarray) -> np.ndarray:
    """Summen aller WIN x WIN-Fenster über ein Integralbild (exakt, int64)."""
    c = np.zeros((z.shape[0] + 1, z.shape[1] + 1), dtype=np.int64)
    np.cumsum(z, axis=0, out=c[1:, 1:])
    np.cumsum(c[1:, 1:], axis=1, out=c[1:, 1:])
    return c[WIN:, WIN:] - c[:-WIN, WIN:] - c[WIN:, :-WIN] + c[:-WIN, :-WIN]


def _strip_ssim_sum(x: np.ndarray, y: np.ndarray) -> tuple[float, int]:
    """Summe der SSIM-Werte aller Fenster eines Streifens.

    Varianzen und Kovarianz werden ganzzahlig aus den Fenstersummen gebildet
    (n*Sxx - Sx^2), dadurch gibt es keine Auslöschungsfehler.
    """
    xi = x.astype(np.int64)
    yi = y.astype(np.int64)
    sx = _window_sums(xi)
    sy = _window_sums(yi)
    vx = _N * _window_sums(xi * xi) - sx * sx
    vy = _N * _window_sums(yi * yi) - sy * sy
    cxy = _N * _window_sums(xi * yi) - sx * sy
    sx = sx.astype(np.float64)
    sy = sy.astype(np.float64)
    num = (2.0 * sx * sy + _C1N2) * (2.0 * cxy + _C2N2)
    den = (sx * sx + sy * sy + _C1N2) * (vx + vy + _C2N2)
    return float(np.sum(num / den)), num.size


def _strip_ssim_sum_cv2(x: np.ndarray, y: np.ndarray) -> tuple[float, int]:
    """Wie _strip_ssim_sum, aber mit OpenCV-Boxfiltern (int32, exakt).

    Wertebereiche: Fenstersumme <= 64*255, Quadratsumme <= 64*255^2 < 2^31,
    n*Sxx - Sx^2 <= 2.7e8 < 2^31 -> int32 ist verlustfrei.
    """
    hv, wv = x.shape[0] - WIN + 1, x.shape[1] - WIN + 1
    kw = dict(normalize=False, anchor=(0, 0), borderType=cv2.BORDER_CONSTANT)
    k = (WIN, WIN)
    f32 = np.float32
    # Fenstersummen (exakt, int32) -> float32; gerechnet wird auf den vollen,
    # zusammenhängenden Arrays, zugeschnitten wird erst bei der Summierung.
    fx = cv2.boxFilter(x, cv2.CV_32S, k, **kw).astype(f32)
    fy = cv2.boxFilter(y, cv2.CV_32S, k, **kw).astype(f32)
    sq = cv2.sqrBoxFilter(x, cv2.CV_32S, k, **kw)
    sq += cv2.sqrBoxFilter(y, cv2.CV_32S, k, **kw)                 # Sxx + Syy
    cov = cv2.boxFilter(np.multiply(x, y, dtype=np.int32), cv2.CV_32S, k, **kw).astype(f32)

    pxy = fx * fy                                                    # Sx*Sy
    fx *= fx
    fy *= fy
    fx += fy                                                         # Sx^2 + Sy^2
    var = sq.astype(f32)
    var *= _N
    var -= fx                                                        # n(Sxx+Syy) - (Sx^2+Sy^2)
    var += _C2N2
    fx += _C1N2                                                      # Nenner Term 1
    var *= fx                                                        # Nenner
    cov *= _N
    cov -= pxy                                                       # n*Sxy - Sx*Sy
    cov *= 2.0
    cov += _C2N2
    pxy *= 2.0
    pxy += _C1N2
    pxy *= cov                                                       # Zähler
    pxy /= var
    return float(np.sum(pxy[:hv, :wv], dtype=np.float64)), hv * wv


def ssim_plane(x: np.ndarray, y: np.ndarray, pool: ThreadPoolExecutor | None = None) -> float:
    """Mittlere SSIM zweier gleich großer uint8-Ebenen (gleitendes 8x8-Fenster)."""
    if x.shape != y.shape:
        raise ValueError("Ebenen haben unterschiedliche Größen")
    x = np.ascontiguousarray(x)
    y = np.ascontiguousarray(y)
    h, w = x.shape
    if h < WIN or w < WIN:                       # Kleinstbilder: ein globales Fenster
        xf, yf = x.astype(np.float64), y.astype(np.float64)
        mx, my = xf.mean(), yf.mean()
        vx, vy = xf.var(), yf.var()
        cxy = ((xf - mx) * (yf - my)).mean()
        return float(((2 * mx * my + _C1) * (2 * cxy + _C2)) /
                     ((mx * mx + my * my + _C1) * (vx + vy + _C2)))

    starts = h - WIN + 1                          # Anzahl Fensterzeilen
    rows = max(1, min(STRIP_ROWS * 4 if cv2 is not None else STRIP_ROWS, 1_000_000 // w))
    strips = [(r, min(r + rows, starts)) for r in range(0, starts, rows)]
    kernel = _strip_ssim_sum_cv2 if cv2 is not None else _strip_ssim_sum

    def run(span: tuple[int, int]) -> tuple[float, int]:
        a, b = span
        return kernel(x[a:b + WIN - 1], y[a:b + WIN - 1])

    results = list(pool.map(run, strips)) if pool is not None and len(strips) > 1 else [run(s) for s in strips]
    total = sum(s for s, _ in results)
    count = sum(n for _, n in results)
    return total / count


# --- Farb-SSIM ---------------------------------------------------------------

def _to_comparable(im: Image.Image) -> Image.Image:
    """Bringt ein Bild in einen vergleichbaren 8-Bit-Modus (L oder RGB).

    Transparenz wird auf neutrales Grau (128) gerechnet, damit Fehler im
    Alphakanal sichtbar in die Messung eingehen.
    """
    if im.mode in ("L", "RGB"):
        return im
    if im.mode == "1":
        return im.convert("L")
    if im.mode in ("I;16", "I;16B", "I;16L", "I"):
        a = np.asarray(im, dtype=np.uint32)
        return Image.fromarray((a >> 8).clip(0, 255).astype(np.uint8), "L")
    if im.mode in ("RGBA", "LA", "PA", "P", "RGBa", "La"):
        rgba = im.convert("RGBA")
        if rgba.getextrema()[3][0] == 255:        # vollständig deckend
            return rgba.convert("RGB")
        bg = Image.new("RGBA", rgba.size, (128, 128, 128, 255))
        return Image.alpha_composite(bg, rgba).convert("RGB")
    return im.convert("RGB")                        # CMYK, YCbCr, ...


class Reference:
    """Vorbereitete Referenzebenen eines Bildes für wiederholte Vergleiche
    innerhalb EINER Bildbearbeitung (wird danach verworfen)."""

    def __init__(self, im: Image.Image):
        cmp_im = _to_comparable(im)
        self.size = cmp_im.size
        self.gray = cmp_im.mode == "L"
        self.planes = _planes(cmp_im)

    def ssim(self, other: Image.Image, pool: ThreadPoolExecutor | None = None) -> float:
        cmp_o = _to_comparable(other)
        if cmp_o.size != self.size:
            raise ValueError("Bildgrößen weichen ab")
        if self.gray:
            if cmp_o.mode != "L":
                cmp_o = cmp_o.convert("L")
            return ssim_plane(self.planes[0], np.asarray(cmp_o), pool)
        if cmp_o.mode != "RGB":
            cmp_o = cmp_o.convert("RGB")
        oy, ocb, ocr = _planes(cmp_o)
        ry, rcb, rcr = self.planes
        return (W_Y * ssim_plane(ry, oy, pool)
                + W_CB * ssim_plane(rcb, ocb, pool)
                + W_CR * ssim_plane(rcr, ocr, pool))


def _planes(im: Image.Image) -> tuple[np.ndarray, ...]:
    """Y in voller Auflösung, Cb/Cr in halber Auflösung (wahrnehmungsgerecht)."""
    if im.mode == "L":
        return (np.asarray(im),)
    y, cb, cr = im.convert("YCbCr").split()
    if im.width >= 2 * WIN and im.height >= 2 * WIN:
        cb, cr = cb.reduce(2), cr.reduce(2)
    return np.asarray(y), np.asarray(cb), np.asarray(cr)


# --- JPEG-Qualitätsschätzung ---------------------------------------------------

_STD_LUMA_SUM = sum((
    16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99,
))


def estimate_jpeg_quality(im: Image.Image) -> int | None:
    """Schätzt die IJG-Qualitätsstufe (1..100) aus der Luminanz-Quantisierungstabelle.

    IJG skaliert die Standardtabelle mit s = 5000/q (q < 50) bzw. s = 200 - 2q.
    Die Umkehrung über das Summenverhältnis ist reihenfolgeunabhängig.
    """
    tables = getattr(im, "quantization", None)
    if not tables or 0 not in tables:
        return None
    s = 100.0 * sum(tables[0]) / _STD_LUMA_SUM
    q = (200.0 - s) / 2.0 if s <= 100.0 else 5000.0 / s
    return int(round(min(100.0, max(1.0, q))))
