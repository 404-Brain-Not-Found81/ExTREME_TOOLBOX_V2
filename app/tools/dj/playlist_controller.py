"""Ordered, in-memory playlist and two-deck scheduling, independent of Qt."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(eq=False)
class Track:
    path: Path
    serial: int
    status: str = 'waiting'
    started: bool = False


class PlaylistController:
    def __init__(self, decks, engine, schedule, changed, message, missing_components=lambda: ()):
        self.decks, self.engine = decks, engine
        self.schedule, self.changed, self.message = schedule, changed, message
        self.missing_components = missing_components
        self.starting = [False, False]
        self.entries = []
        self.serial = 0
        self.slots = [None, None]
        self.retire = [False, False]
        self.previous = [d.state for d in decks]
        self.continue_from = None
        self.start_pending = None
        self.hold = False
        self.next_deck = 0
        self.closed = False
        self.busy = False

    def _collect_tracks(self, paths):
        tracks, missing = [], []
        for path in map(Path, paths):
            try:
                valid = path.suffix.lower() in ('.mp3', '.mp4') and path.is_file()
            except OSError:
                valid = False
            if not valid:
                missing.append(path)
                continue
            self.serial += 1
            tracks.append(Track(path, self.serial))
        return tracks, missing

    def append(self, paths):
        tracks, _ = self._collect_tracks(paths)
        self.entries.extend(tracks)
        if tracks: self.schedule()
        return tracks

    def replace(self, paths):
        """Validate once, replace the queue, retain already started decks."""
        tracks, missing = self._collect_tracks(paths)
        if missing and not tracks:
            return None, missing
        self.remove(list(self.entries))
        self.entries.extend(tracks)
        # remove() already schedules the existing deferred reconciliation.
        return tracks, missing

    def reorder(self, tracks):
        if len(tracks) != len(self.entries) or set(tracks) != set(self.entries): return False
        self.entries[:] = tracks
        self.schedule(); return True

    def remove(self, tracks):
        removed = set(tracks)
        self.entries[:] = [t for t in self.entries if t not in removed]
        for i, t in enumerate(self.slots):
            if t not in removed: continue
            if self.start_pending == i: self.start_pending = None
            self.starting[i] = False
            # A playing/previously started title becomes manual, not interrupted.
            if t.started or self.decks[i].state == 'playing' or self._in_fade(i):
                self.slots[i] = None
                if not self._in_fade(i): self.engine.eligible[i] = False
            else:
                self.retire[i] = True
                self.engine.eligible[i] = False
        if not self.entries:
            self.continue_from = None; self.start_pending = None
        self.schedule()

    def _in_fade(self, i):
        f = self.engine.active
        return f is not None and i in (f.source, f.target)

    def owns(self, i):
        return self.slots[i] is not None or self.retire[i]

    def user_action(self, i, action):
        if self.closed: return
        self.start_pending = None; self.continue_from = None
        if action in ('stop', 'pause'): self.hold = True
        elif action in ('start', 'load'): self.hold = False
        if action == 'start': self.starting[i] = self.slots[i] is not None
        else: self.starting[i] = False
        if action == 'load':
            t = self.slots[i]
            self.slots[i] = None; self.retire[i] = False
            if t:
                t.status = 'played' if t.started else 'waiting'
            self.previous[i] = 'loading'
            if t: self.changed(t)
        self.schedule()

    def observe(self, i):
        if self.closed: return
        state = self.decks[i].state
        old = self.previous[i]
        if state == old: return
        self.previous[i] = state
        t = self.slots[i]
        if self.start_pending == i and state in ('playing','error','ended'):
            self.start_pending = None
        if state in ('playing','error','ended'): self.starting[i] = False
        if state == 'playing':
            self.next_deck = 1-i
            self.continue_from = None
        if t:
            if state == 'playing':
                t.started = True; t.status = 'playing'
                # An automatic start confirms the playlist may continue.
            elif state == 'paused': t.status = 'paused' if t.started else 'ready'
            elif state == 'error':
                t.status = 'error'; self.retire[i] = True
                if (old == 'playing' or t.started) and not self.hold:
                    self.continue_from = i
            elif state == 'ended' and not self._in_fade(i):
                t.status = 'played'; self.retire[i] = True
                if t.started and not self.hold: self.continue_from = i
            self.changed(t)
        # A manual title may lead into a queued title as well. Without a
        # playlist, the existing transition engine retains full control.
        elif state == 'ended' and old == 'playing' and not self.hold:
            if self.slots[1-i] is not None or any(t.status == 'waiting' for t in self.entries):
                if not self._in_fade(i):
                    self.retire[i] = True; self.continue_from = i
        if state in ('playing','ended','error') or self.continue_from is not None:
            self.schedule()

    def completed(self, source, target):
        """Called only for a successful automatic/manual transition."""
        if self.closed: return
        t = self.slots[source]
        if t:
            t.status = 'played'; self.retire[source] = True
        elif self.slots[target] is not None or any(t.status == 'waiting' for t in self.entries):
            self.retire[source] = True
        incoming = self.slots[target]
        if incoming and self.decks[target].state == 'ended':
            incoming.started = True; incoming.status = 'played'; self.retire[target] = True
            if not self.hold: self.continue_from = target
        self.changed(*(t for t in (t, incoming) if t is not None)); self.schedule()

    def _unload(self, i):
        t = self.slots[i]
        self.slots[i] = None; self.retire[i] = False; self.starting[i] = False
        if t and t.status not in ('played', 'error'):
            t.status = 'played' if t.started else 'waiting'
        self.engine.eligible[i] = False
        self.decks[i].unload()
        self.previous[i] = self.decks[i].state

    def _load(self, i, t):
        self.slots[i] = t; t.status = 'loading'
        self.engine.eligible[i] = True
        if not self.hold and self.engine.blocked == 1-i:
            self.engine.blocked = None
        if self.decks[i].load(t.path, automatic=True):
            self.previous[i] = self.decks[i].state
            return True
        self.slots[i] = None; self.engine.eligible[i] = False
        t.status = 'error'; self.message('Nicht ladbar: ' + t.path.name)
        return False

    def reconcile(self):
        """Run once after state/queue changes, never during a process signal."""
        if self.closed or self.busy or self.engine.active: return
        self.busy = True
        modified = []
        try:
            for i in range(2):
                if self.slots[i] is not None and self.decks[i].state == 'ended':
                    self.slots[i].status = 'played'; self.retire[i] = True
                if self.retire[i]:
                    if self.slots[i]: modified.append(self.slots[i])
                    self._unload(i)
            # Do not replace manual decks or titles that have already started.
            available = [i for i in range(2) if i != self.start_pending and not self.starting[i] and
                         ((self.slots[i] is not None and not self.slots[i].started)
                          or self.decks[i].state in ('empty','error'))]
            # Keep next track on the other deck when one title has just ended.
            available.sort(key=lambda i: i != self.next_deck)
            reserved = tuple(self.slots[i] for i in range(2) if i == self.start_pending or self.starting[i])
            pending = iter(t for t in self.entries if t not in reserved and not t.started and t.status not in ('error','played'))
            # Assign the first pending tracks in playlist order, preserving an
            # already loaded medium if it still occupies the correct deck.
            desired = [(i, next(pending, None)) for i in available]
            if any(t is not None and self.slots[i] is not t for i, t in desired):
                missing = self.missing_components()
                if missing:
                    self.message('Medienkomponenten fehlen: ' + ', '.join(missing))
                    if modified: self.changed(*modified)
                    return
            for i, t in desired:
                if self.slots[i] is not None and self.slots[i] is not t:
                    modified.append(self.slots[i]); self._unload(i)
            for i, t in desired:
                if t is not None and self.slots[i] is not t:
                    modified.append(t)
                    if not self._load(i, t):
                        # Keep processing other decks; re-evaluate the queue
                        # on the next event after a failed file.
                        self.schedule()
            if self.continue_from is not None and not self.hold and self.start_pending is None:
                if any(d.state == 'playing' for d in self.decks):
                    self.continue_from = None
                else:
                    order = (1-self.continue_from, self.continue_from)
                    candidate = next((i for i in order if self.slots[i] is not None and
                                      (not self.slots[i].started or (self.decks[i].state == 'paused' and self.engine.eligible[i]))), None)
                    if candidate is not None:
                        if self.decks[candidate].state in ('paused','ended'):
                            if self.decks[candidate].mix('mix-start',100.):
                                self.start_pending = candidate
                            else:
                                self.slots[candidate].status = 'error'; self.retire[candidate] = True
                                modified.append(self.slots[candidate]); self.schedule()
                    elif not any(t.status == 'waiting' for t in self.entries):
                        self.continue_from = None
            if modified: self.changed(*modified)
        finally:
            self.busy = False

    def shutdown(self):
        self.closed = True; self.continue_from = self.start_pending = None
