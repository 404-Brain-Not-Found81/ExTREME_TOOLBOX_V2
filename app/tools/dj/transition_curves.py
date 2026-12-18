"""Normalized amplitude curves used by playback and the waveform overlays."""
import math

MODES = (
    ('linear', 'Linearer Crossfade – gleichmäßige Überblendung'),
    ('power', 'Equal Power – konstante Leistung bei unkorrelierten Signalen'),
    ('smooth', 'S-Kurve – sanfter Beginn und sanftes Ende'),
    ('early', 'Früher Einstieg – neues Lied wird schnell hörbar'),
    ('late', 'Später Einstieg – bisheriges Lied bleibt länger hörbar'),
    ('dip', 'Fade über Stille – in der Mitte sind beide Decks stumm'),
)


def gains(mode, progress):
    t = min(1., max(0., float(progress)))
    if t == 0.: return 1., 0.
    if t == 1.: return 0., 1.
    if mode == 'power':
        return math.cos(t*math.pi/2), math.sin(t*math.pi/2)
    if mode == 'smooth': t = t*t*(3-2*t)
    elif mode == 'early': t = math.sqrt(t)
    elif mode == 'late': t = t*t
    elif mode == 'dip': return max(0., 1-2*t), max(0., 2*t-1)
    elif mode != 'linear': raise ValueError('Unbekannter Übergang')
    return 1-t, t
