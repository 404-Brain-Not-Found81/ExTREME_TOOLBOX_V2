"""Fresh Unicode text statistics, independent of Qt and persistent storage."""
from collections import Counter
from dataclasses import dataclass
import re
import unicodedata

READ_WPM = 200
SPEAK_WPM = 130
WORD = re.compile(r"[^\W_]+(?:[’'\-‑][^\W_]+)*")


class Cancelled(Exception):
    pass


def check(cancel):
    if cancel is not None and cancel.is_set():
        raise Cancelled()


def tokens(line, cancel):
    if line.isascii():
        for i, match in enumerate(WORD.finditer(line)):
            if i % 1024 == 0:
                check(cancel)
            yield match.group().casefold()
        return
    line = unicodedata.normalize('NFC', line)
    start = None
    for i, char in enumerate(line):
        if i % 4096 == 0:
            check(cancel)
        if char.isalnum():
            if start is None:
                start = i
        elif start is not None and (unicodedata.category(char).startswith('M') or
                (char in "’'-‑" and i + 1 < len(line) and line[i + 1].isalnum())):
            continue
        elif start is not None:
            yield line[start:i].casefold()
            start = None
    if start is not None:
        yield line[start:].casefold()


@dataclass(frozen=True)
class Statistics:
    characters: int
    words: int
    nonspace: int
    paragraphs: int
    letters: int
    digits: int
    reading_seconds: int
    speaking_seconds: int
    frequencies: tuple


def analyze(text, cancel=None):
    """Count original code points; normalize only the case-insensitive word tally."""
    check(cancel)
    nonspace = letters = digits = paragraphs = words = 0
    counts = Counter()
    # Split by logical lines, not visual wrapping. Work in bounded chunks for
    # character classification and cancellation even for very long number strings.
    for start in range(0, len(text), 65536):
        check(cancel)
        chunk = text[start:start + 65536]
        nonspace += len(chunk) - sum(map(str.isspace, chunk))
        letters += sum(map(str.isalpha, chunk))
        digits += sum(map(str.isdigit, chunk))
    # splitlines handles Unicode paragraph separators and CRLF as one break.
    for line in text.splitlines():
        check(cancel)
        if line.strip():
            paragraphs += 1
        for token in tokens(line, cancel):
            counts[token] += 1
            words += 1
    check(cancel)
    frequencies = tuple(sorted(counts.items(), key=lambda item: (-item[1], item[0])))
    check(cancel)
    return Statistics(len(text), words, nonspace, paragraphs, letters, digits,
                      (words * 60 + READ_WPM - 1) // READ_WPM,
                      (words * 60 + SPEAK_WPM - 1) // SPEAK_WPM, frequencies)


def duration(seconds):
    h, remainder = divmod(seconds, 3600)
    m, s = divmod(remainder, 60)
    return f'{h} h {m:02d} min {s:02d} s' if h else f'{m} min {s:02d} s'


def number(value):
    return f'{value:,}'.replace(',', '.')


def percentage(count, total):
    if not total:
        return '0,00 %'
    value = count * 100 / total
    if 0 < value < 0.005:
        return '< 0,01 %'
    return f'{value:.2f}'.replace('.', ',') + ' %'
