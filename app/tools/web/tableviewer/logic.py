import csv
import io
import re
from collections import Counter
from itertools import islice


def parse_content(text):
    def lines():
        return (line for line in io.StringIO(text, newline=None) if line.strip())
    def split(line, delim):
        if delim in (',',';'):
            return [x.strip() for x in next(csv.reader([line], delimiter=delim, skipinitialspace=True))]
        return [x.strip() for x in re.split(delim, line)]
    sample = [line.rstrip("\r\n") for line in islice(lines(), 50)]
    candidates = [(',', 'Komma'), (';', 'Semikolon'), (r'\|', 'Pipe'), (r'\t', 'Tab'), (r'\s{2,}', 'Mehrere Leerzeichen'), (r' +', 'Ein Leerzeichen')]
    if not sample:
        return [], [], '-'
    def score(candidate):
        counts = [len(split(line, candidate[0])) for line in sample]
        mode, freq = max(Counter(counts).items(), key=lambda item:(item[1],item[0]))
        return freq*5 + sum(counts)/len(counts) - (1000 if mode == 1 else 0)
    delim, name = max(candidates, key=score)
    rows = [split(line.rstrip("\r\n"), delim) for line in lines()]
    width = len(rows[0]); n = 1
    for row in rows[1:3]:
        if len(row) != width or any(re.match(r'^[+-]?(?:\d|\.\d)|^\d{4}-\d{2}-\d{2}', c) for c in row):
            break
        n += 1
    headers = [' / '.join(row[i] for row in rows[:n]).strip() or f'Spalte {i+1}' for i in range(width)]
    last = rows[n-1]
    full_width = max(map(len, rows))
    headers.extend(f'Spalte {i+1}' for i in range(width, full_width))
    width = full_width
    write = 0
    for read in range(n, len(rows)):
        row = rows[read]
        if row == last: continue
        rows[write] = row + ['']*(width-len(row))
        write += 1
    del rows[write:]
    return headers, rows, name
