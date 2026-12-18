"""Select one visual deck independently of the two-deck audio mix."""


class VideoSelection:
    def __init__(self):
        self.active = None
        self.previous = ('empty', 'empty')

    def select(self, states, fade=None, positions=None):
        states = tuple(states)
        playing = [i for i, state in enumerate(states) if state == 'playing']
        if len(playing) == 1:
            self.active = playing[0]
        elif len(playing) == 2:
            if fade is not None:
                self.active = fade.target if fade.started and fade.progress >= .5 else fade.source
            else:
                newly_playing = [i for i in playing if self.previous[i] != 'playing']
                if newly_playing:
                    self.active = newly_playing[-1]
                elif self.active not in playing:
                    self.active = playing[0]
        elif self.active is not None:
            if states[self.active] != 'paused' or (positions is not None and positions[self.active] <= .05):
                self.active = None
        self.previous = states
        return self.active
