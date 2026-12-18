"""Fortschritt und Restzeit-Schätzung.

Gewichtet wird mit der Pixelanzahl (Rechenaufwand ~ Pixel), nicht mit der
Bildanzahl - so bleibt die Prognose bei gemischten Bildgrößen stabil:

    Durchsatz  r   = W_fertig / t_vergangen         (Pixel/s über alle Worker)
    Restzeit   ETA = (W_gesamt - W_fertig) / r
"""
from __future__ import annotations

import time


class EtaEstimator:
    def __init__(self, total_weight: float, clock=time.monotonic):
        self.total = max(1.0, float(total_weight))
        self.done = 0.0
        self._clock = clock
        self.start = clock()
        self._eta: float | None = None
        self._eta_stamp = self.start

    def add(self, weight: float) -> None:
        self.done = min(self.total, self.done + max(0.0, float(weight)))
        now = self._clock()
        elapsed = now - self.start
        if self.done > 0 and elapsed > 0:
            rate = self.done / elapsed
            self._eta = (self.total - self.done) / rate
            self._eta_stamp = now

    @property
    def fraction(self) -> float:
        return self.done / self.total

    def elapsed(self) -> float:
        return self._clock() - self.start

    def remaining(self) -> float | None:
        """Restzeit in Sekunden; zwischen zwei Meldungen läuft sie live herunter."""
        if self._eta is None:
            return None
        return max(0.0, self._eta - (self._clock() - self._eta_stamp))


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "--:--"
    s = int(round(seconds))
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def format_bytes(n: float) -> str:
    """Dateigröße mit deutschem Dezimalkomma (1024er-Schritte)."""
    units = ("B", "KB", "MB", "GB", "TB")
    v, i = float(n), 0
    while abs(v) >= 1024 and i < len(units) - 1:
        v /= 1024
        i += 1
    txt = f"{v:.0f}" if i == 0 else f"{v:.1f}".replace(".", ",")
    return f"{txt} {units[i]}"
