"""UI-independent two-deck transition state machine; no audio re-encoding."""
from dataclasses import dataclass
import time
from .transition_curves import MODES, gains


@dataclass
class Fade:
    source: int
    target: int
    mode: str
    duration: float
    source_start: float
    target_start: float
    requested: float
    started: bool = False
    progress: float = 0.
    last_gains: tuple = (100., 0.)


class TransitionEngine:
    def __init__(self, decks, clock=time.monotonic):
        self.decks = decks
        self.clock = clock
        self.enabled = True
        self.mode = 'linear'
        self.seconds = 5
        self.eligible = [True, True]
        self.blocked = None
        self.active = None
        self.message = ''
        self.previous_single = None
        self.on_completed = lambda source, target: None
        self.allow_fallback = lambda source: True

    def configure(self, mode=None, seconds=None):
        if self.active: return
        if mode is not None:
            if mode not in dict(MODES): raise ValueError('Unbekannter Übergang')
            self.mode = mode
        if seconds is not None: self.seconds = max(1, min(20, int(seconds)))

    def set_enabled(self, value):
        self.enabled = bool(value)
        if not self.enabled:
            self.previous_single = None
            self.cancel('Übergänge deaktiviert')
        else: self.blocked = None; self.message = ''

    def user_action(self, index, action):
        self.previous_single = None
        was_active = self.active is not None
        if was_active: self.cancel('Übergang durch Bedienung beendet')
        if action in ('load', 'start'):
            self.eligible[index] = True
            self.blocked = None; self.message = ''
        elif action == 'stop':
            self.eligible[index] = False
            if not was_active: self.blocked = index
        elif action == 'pause' and not was_active:
            self.blocked = 1-index if self.decks[1-index].state == 'playing' else index

    def pair(self, manual=False):
        if not self.enabled or self.active: return None
        playing = [i for i, d in enumerate(self.decks) if d.state == 'playing']
        if len(playing) != 1: return None
        a = playing[0]; b = 1-a
        source, target = self.decks[a], self.decks[b]
        if ((not manual and not self.eligible[b]) or target.state not in ('paused', 'ended') or
                source.duration <= source.position or target.duration <= 0): return None
        target_start = 0. if target.state == 'ended' else target.position
        if target.duration <= target_start: return None
        return a, b

    def _span(self, a, b):
        source, target = self.decks[a], self.decks[b]
        target_start = 0. if target.state == 'ended' else target.position
        duration = min(float(self.seconds), source.duration-source.position, target.duration-target_start)
        return duration, target_start

    def begin(self, manual=False):
        pair = self.pair(manual=manual)
        if not pair: return False
        a, b = pair
        source, target = self.decks[a], self.decks[b]
        duration, start = self._span(a, b)
        # Short incoming files limit the usable overlap and hence the auto trigger.
        if not manual and (self.blocked == a or source.duration-source.position > min(self.seconds,target.duration-start)):
            return False
        if duration <= 0: return False
        fade = Fade(a, b, self.mode, duration, source.position, start, self.clock())
        if not target.mix('mix-start', 0.):
            self.blocked = a; self.message = 'Zieldeck nicht erreichbar'; return False
        self.active = fade
        self.message = f'DECK {source.name} → {target.name} · START …'
        return True

    def cancel(self, message='Übergang beendet'):
        f = self.active
        self.active = None; self.message = message
        self.previous_single = None
        if not f: return
        self.blocked = f.source
        source, target = self.decks[f.source], self.decks[f.target]
        # Preserve source playback and both positions; pause only the automatically started deck.
        target.mix('mix-pause', 100.)
        source.mix('gain', 100.)

    def finish(self):
        f = self.active
        if not f: return
        self.active = None
        self.previous_single = None
        source, target = self.decks[f.source], self.decks[f.target]
        if not target.mix('gain', 100.):
            source.mix('gain',100.)
            self.blocked = f.source; self.message = 'Zieldeck nicht erreichbar'; return
        source.mix('mix-stop', 100.)
        self.eligible[f.source] = False  # no unattended A→B→A replay
        self.blocked = None
        self.message = f'DECK {target.name} · Übergang abgeschlossen'
        self.on_completed(f.source, f.target)

    def tick(self):
        f = self.active
        if not f:
            # If a late state report misses the final overlap window, continue once
            # without a fade rather than replaying the old track or leaving silence.
            previous = self.previous_single
            playing = [i for i,d in enumerate(self.decks) if d.state == 'playing']
            self.previous_single = playing[0] if self.enabled and len(playing)==1 else None
            if self.begin(): return
            if self.enabled and not playing and previous is not None and self.blocked != previous and self.allow_fallback(previous):
                source,target = self.decks[previous], self.decks[1-previous]
                if (source.state=='ended' and self.eligible[1-previous] and
                    target.state in ('paused','ended') and target.duration>0 and
                    (target.state=='ended' or target.position<target.duration)):
                    if target.mix('mix-start',100.):
                        self.eligible[previous] = False
                        self.message = 'Medienende erreicht · Wechsel ohne Überlappung'
                        self.on_completed(previous, 1-previous)
                    else: self.message = 'Zieldeck nicht erreichbar'
            return
        self.previous_single = None
        source, target = self.decks[f.source], self.decks[f.target]
        if f.started and target.state == 'ended' and (source.state=='ended' or source.position>=f.source_start+f.duration-.05):
            self.finish(); return
        if target.state in ('empty','error','loading','ended') and (f.started or target.state != 'ended'):
            self.cancel('Zieldeck nicht verfügbar'); return
        if source.state not in ('playing','ended'):
            self.cancel('Ausgangsdeck nicht verfügbar'); return
        if not f.started:
            if target.state != 'playing':
                if self.clock()-f.requested >= 4.: self.cancel('Zieldeck hat nicht gestartet')
                return
            if source.state == 'ended': self.finish(); return
            f.started = True
            f.source_start = source.position
            # Time zero is the first confirmed playback position, not IPC send time.
            f.target_start = target.position
            f.duration = min(f.duration, source.duration-source.position, target.duration-target.position)
            if f.duration <= 0: self.finish(); return
        if target.state != 'playing': self.cancel('Zieldeck angehalten'); return
        if source.state == 'ended': self.finish(); return
        # Progress follows actual media time. The outgoing clock determines its fade deadline.
        f.progress = max(f.progress, min(1., max(0., (source.position-f.source_start)/f.duration)))
        if f.progress >= 1.: self.finish(); return
        out, inc = (round(g*100, 2) for g in gains(f.mode, f.progress))
        # Send only changed gains; no duplicate IPC or repeated media decoding.
        # Decrease outgoing first before raising incoming.
        if out != f.last_gains[0] and not source.mix('gain', out):
            self.cancel('Ausgangsdeck nicht erreichbar'); return
        if inc != f.last_gains[1] and not target.mix('gain', inc):
            self.cancel('Zieldeck nicht erreichbar'); return
        f.last_gains = out, inc
        self.message = f'DECK {source.name} → {target.name} · {f.progress*100:.0f} %'

    def overlays(self):
        """Per-deck tuples (start, end, mode, role, active); pure display geometry."""
        result = [None, None]
        f = self.active
        if f:
            result[f.source] = (f.source_start, f.source_start+f.duration, f.mode, 0, True)
            result[f.target] = (f.target_start, f.target_start+f.duration, f.mode, 1, True)
            return result
        pair = self.pair()
        if pair and self.blocked != pair[0]:
            a,b = pair
            source, target = self.decks[a], self.decks[b]
            duration = min(float(self.seconds), source.duration, target.duration-(0. if target.state=='ended' else target.position))
            start = 0. if target.state=='ended' else target.position
            result[a] = (max(0.,source.duration-duration), source.duration, self.mode,0,False)
            result[b] = (start,start+duration,self.mode,1,False)
        elif self.enabled and not any(d.state=='playing' for d in self.decks):
            # Preview default A→B before playback; choose actual direction on START.
            a,b = self.decks
            if all(d.state in ('paused','ended') and d.duration>0 for d in self.decks) and self.eligible[1]:
                start = 0. if b.state=='ended' else b.position
                duration = min(float(self.seconds),a.duration,max(0.,b.duration-start))
                if duration>0:
                    result[0]=(a.duration-duration,a.duration,self.mode,0,False)
                    result[1]=(start,start+duration,self.mode,1,False)
        return result
