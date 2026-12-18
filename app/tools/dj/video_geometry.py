"""Fit the shared video screen to its allocated area, without cropping."""

def screen_geometry(width, height, *, centered=False):
    if width <= 0 or height <= 0:
        return 0, 0, 0, 0
    vw = min(width, max(1, height * 16 // 9))
    vh = min(height, max(1, vw * 9 // 16))
    return (width - vw) // 2, (height - vh) // 2 if centered else 0, vw, vh

