"""Decode browser exports, honoring BOM and declared HTML charset."""
import codecs
import re


def decode_html(data):
    for bom, encoding in ((codecs.BOM_UTF32_LE, 'utf-32'), (codecs.BOM_UTF32_BE, 'utf-32'), (codecs.BOM_UTF16_LE, 'utf-16'), (codecs.BOM_UTF16_BE, 'utf-16'), (codecs.BOM_UTF8, 'utf-8-sig')):
        if data.startswith(bom):
            return data.decode(encoding)
    match = re.search(rb'<meta\b[^>]*?charset\s*=\s*["\']?\s*([\w.-]+)', data[:16384], re.I)
    if match:
        try:
            return data.decode(match.group(1).decode('ascii'))
        except (UnicodeError, LookupError):
            pass
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return data.decode('cp1252')
