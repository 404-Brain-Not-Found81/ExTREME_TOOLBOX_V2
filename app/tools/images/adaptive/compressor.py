"""Suche der optimalen Kodierung auf einer Encoder-Leiter.

Problem (pro Bild):
    Gegeben sind Sprossen 0..n-1 mit absteigender Qualität (Dateigröße s_i und
    SSIM q_i fallen mit i), die Zielgröße T = S_orig * (1 - p) und der
    Qualitätsschutz G.

    1. i* = min { i : s_i <= T }            (beste Qualität, die das Ziel erreicht)
       Gibt es keine solche Sprosse, ist i* = n-1 (näher geht es nicht).
    2. Ist q_i* >= G  ->  Ergebnis i*.
       Sonst hat die Qualität Vorrang:  j* = max { j < i* : q_j >= G }.

Beide Grenzen werden mit einer abgesicherten Interpolationssuche (Regula falsi
mit Illinois-Rückfall auf Bisektion) bestimmt; stehen mehrere Threads zur
Verfügung, werden pro Runde k Stützstellen parallel ausgewertet (k-äre Suche).
Die Suche hält nur ihre aktuellen Grenzen und Stützstellen; kein Ergebnis-Cache.
"""
from __future__ import annotations

import io
import math
from ..quality import check_cancel
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable

from PIL import Image, ImageOps

from .imaging import Rung
from .quality import Reference


@dataclass
class Choice:
    index: int
    label: str
    data: bytes
    ssim: float | None
    target_bytes: int | None
    reached: bool                      # Zielgröße erreicht?
    guard_limited: bool                # Qualitätsschutz hat die Kompression begrenzt


@dataclass
class _Sample:
    """Aktuelle Stützstelle einer Suche, kein wiederverwendbarer Ergebnis-Cache."""
    index: int
    data: bytes
    score: float


def _boundary(lo: _Sample, hi: _Sample, evaluate: Callable[[int], _Sample],
              pool: ThreadPoolExecutor | None, k: int, *, inclusive: bool = False) -> tuple[_Sample, _Sample]:
    """Größte gültige Stützstelle; nur aktive Intervallgrenzen bleiben erhalten."""
    w_lo = w_hi = 1.0
    last = None
    while hi.index - lo.index > 1:
        a, b = lo.index, hi.index
        if k <= 1:
            s_lo, s_hi = lo.score * w_lo, hi.score * w_hi
            p = a + round(s_lo / (s_lo - s_hi) * (b - a)) if s_lo > 0 > s_hi else (a + b) // 2
            probes = [min(b - 1, max(a + 1, p))]
        else:
            m = min(k, b - a - 1)
            probes = sorted({a + round((b - a) * j / (m + 1)) for j in range(1, m + 1)})
            probes = [p for p in probes if a < p < b] or [(a + b) // 2]
        samples = list(pool.map(evaluate, probes)) if pool is not None and len(probes) > 1 else [evaluate(i) for i in probes]
        new_lo, new_hi = lo, hi
        for sample in samples:
            valid = sample.score >= 0 if inclusive else sample.score > 0
            if not valid and sample.index < new_hi.index:
                new_hi = sample
        for sample in samples:
            valid = sample.score >= 0 if inclusive else sample.score > 0
            if valid and new_lo.index < sample.index < new_hi.index:
                new_lo = sample
        moved = "hi" if new_hi.index != hi.index else "lo"
        if moved == "hi":
            w_hi = 1.0
            w_lo = w_lo / 2 if last == "hi" else 1.0
        else:
            w_lo = 1.0
            w_hi = w_hi / 2 if last == "lo" else 1.0
        last = moved
        lo, hi = new_lo, new_hi
        del samples, sample
    return lo, hi


def choose(rungs: list[Rung], target_bytes: int | None, ref: Reference | Callable[[], Reference] | None,
           guard: float | None, threads: int = 1, cancel=None) -> Choice:
    """Wählt die beste Sprosse gemäß Zielgröße und Qualitätsschutz."""
    pool = ThreadPoolExecutor(max_workers=threads) if threads > 1 else None
    try:
        n = len(rungs)
        target = max(1, int(target_bytes)) if target_bytes is not None else None

        def size_sample(i: int) -> _Sample:
            if cancel is not None: check_cancel(cancel)
            blob = rungs[i].encode()
            return _Sample(i, blob, math.log(len(blob)) - math.log(target) if target is not None else 0.0)

        def quality_sample(i: int, blob: bytes | None = None, parallel=False) -> _Sample:
            if cancel is not None: check_cancel(cancel)
            if blob is None:
                blob = rungs[i].encode()
            with Image.open(io.BytesIO(blob)) as dec:
                dec.load()
                ImageOps.exif_transpose(dec, in_place=True)
                q = ref.ssim(dec, pool if parallel else None)
            return _Sample(i, blob, q)

        # Zielgröße: aktuelle Grenzen genügen; keine Ablage aller Kodierungen.
        first, last = size_sample(0), None
        if target is None or len(first.data) <= target or n == 1:
            selected = first
        else:
            if last is None:
                last = size_sample(n - 1)
            if len(last.data) > target:
                selected = last
            else:
                _, selected = _boundary(first, last, size_sample, pool, min(4, threads))
                del _
        # Keep the initial high-quality fallback only while this search is active.
        initial = first
        del first, last

        # Qualitätsgrenze: tatsächliche SSIM neu bestimmen; nur laufende
        # Intervallgrenzen tragen ihre Messwerte als Rechenzwischenzustand.
        guard_limited = False
        q = 1.0 if rungs[selected.index].lossless else None
        if guard is not None and ref is not None:
            if callable(ref):
                ref = ref()
            selected = quality_sample(selected.index, selected.data, parallel=True)
            q = selected.score
            if q < guard:
                guard_limited = True
                if selected.index != 0:
                    first = quality_sample(0, initial.data, parallel=True)
                    if first.score < guard:
                        selected = first
                    else:
                        def quality_boundary(i: int) -> _Sample:
                            sample = quality_sample(i)
                            sample.score -= guard
                            return sample
                        first.score -= guard
                        selected.score -= guard
                        selected, _ = _boundary(first, selected, quality_boundary, pool, min(4, threads), inclusive=True)
                        del _
                        selected.score += guard
                    q = selected.score
        if guard is not None and (q is None or not math.isfinite(q) or q < guard):
            raise ValueError(f"Qualitätsschutz SSIM {guard:.2f} nicht erreichbar.")
        size = len(selected.data)
        return Choice(index=selected.index, label=rungs[selected.index].label, data=selected.data, ssim=q,
                      target_bytes=target_bytes,
                      reached=target_bytes is None or size <= target_bytes,
                      guard_limited=guard_limited)
    finally:
        if pool is not None:
            pool.shutdown(wait=True)
