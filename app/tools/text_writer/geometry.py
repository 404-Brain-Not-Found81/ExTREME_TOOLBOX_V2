"""A4 geometry in 96-dpi logical pixels; independent of the Qt viewport."""
from math import ceil, floor

DPI = 96
PAGE_WIDTH = round(210 * DPI / 25.4)
PAGE_HEIGHT = round(297 * DPI / 25.4)
MARGIN = DPI  # Word's normal 25.4 mm margins
GAP = 24
STRIDE = PAGE_HEIGHT + GAP
OUTER = 18
MIN_FONT_SIZE = 5
MAX_FONT_SIZE = 50
DEFAULT_FONT_SIZE = 16
FONT_SIZES = range(MIN_FONT_SIZE, MAX_FONT_SIZE + 1)


def pages_for_height(height):
    """Keep one complete sheet even for an empty document."""
    return max(1, ceil(height / STRIDE))


def visible_pages(top, bottom, count):
    """Return only page slots intersecting the exposed vertical interval."""
    first = max(0, min(count, floor(top / STRIDE)))
    end = max(first, min(count, ceil(bottom / STRIDE)))
    return range(first, end)


def paper_top(index):
    return index * STRIDE + GAP / 2
