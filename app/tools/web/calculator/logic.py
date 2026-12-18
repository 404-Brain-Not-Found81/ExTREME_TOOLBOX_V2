import base64
import binascii
import csv
import io
import re
import sys

# The original calculator accepts arbitrary-length decimal integers.
if hasattr(sys, 'set_int_max_str_digits'):
    sys.set_int_max_str_digits(0)

FORMATS = ('hex', 'base64', 'bin', 'dec')
FORMAT_NAMES = dict(zip(FORMATS, ('HEX', 'BASE64', 'BINÄR', 'DEZIMAL')))
OPERATOR_NAMES = {'add': 'Addition', 'sub': 'Subtraktion', 'mul': 'Multiplikation', 'div': 'Division'}


def parse(value, mode='dec'):
    value = re.sub(r'\s+', '', value)
    if mode == 'base64':
        # RFC 4648, unsigned big-endian magnitude, external minus sign.
        negative = value.startswith('-')
        encoded = value[1:] if negative else value
        try:
            raw = base64.b64decode(encoded, validate=True)
            if not raw or base64.b64encode(raw).decode('ascii') != encoded:
                raise ValueError
        except (ValueError, binascii.Error):
            raise ValueError('Ungültige BASE64-Ganzzahl (Standardalphabet und Padding).') from None
        number = int.from_bytes(raw, 'big')
        return -number if negative else number
    pattern, radix = {
        'dec': (r'[+-]?[0-9]+', 10),
        'hex': (r'[+-]?(?:0[xX])?[0-9a-fA-F]+', 16),
        'bin': (r'[+-]?(?:0[bB])?[01]+', 2),
    }[mode]
    if not re.fullmatch(pattern, value):
        raise ValueError(f'Ungültige Ganzzahl ({FORMAT_NAMES[mode]}).')
    return int(value, radix)


def format_number(number, mode='dec'):
    if mode == 'base64':
        magnitude = abs(number)
        raw = magnitude.to_bytes(max(1, (magnitude.bit_length() + 7) // 8), 'big')
        return ('-' if number < 0 else '') + base64.b64encode(raw).decode('ascii')
    return format(number, {'dec': 'd', 'hex': 'X', 'bin': 'b'}[mode])


def convert_input(text, source, target):
    if source == target or not text.strip():
        return text
    return format_number(parse(text, source), target)


def calculate(operator, a, b):
    if operator == 'div':
        if not b:
            raise ValueError('Division durch 0 ist nicht erlaubt.')
        q = abs(a) // abs(b)
        if (a < 0) != (b < 0):
            q = -q
        product = q*b
        r = a - product
        return q, r, product + r
    n = {'add': int.__add__, 'sub': int.__sub__, 'mul': int.__mul__}[operator](a, b)
    return n, None, None


def format_result(result, mode='dec'):
    return tuple(format_number(n, mode) if n is not None else '' for n in result)


def display_result(formatted):
    value, remainder, check = formatted
    if remainder == '':
        return value
    return f'QUOTIENT: {value}\nREST:     {remainder}\n\nCHECK: q*b + r = {check}'


def result_text(result, mode='dec'):
    return display_result(format_result(result, mode))


def compute(operator, a, b, mode='dec'):
    result = calculate(operator, a, b)
    return result_text(result, mode), result[0]


def csv_payload(rows):
    """One physical line per step; all numerical values remain textual."""
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter=';', quoting=csv.QUOTE_ALL, lineterminator='\r\n')
    writer.writerow(('Rechenschritt', 'Format', 'Eingabe A', 'Rechenart', 'Eingabe B',
                     'Ergebnis / Quotient', 'Rest', 'Kontrollwert'))
    for number, mode, a, operator, b, result in rows:
        writer.writerow((number, FORMAT_NAMES[mode], a, OPERATOR_NAMES[operator], b, *result))
    return stream.getvalue().encode('utf-8-sig')
