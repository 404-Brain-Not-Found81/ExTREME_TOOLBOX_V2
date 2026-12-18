"""Read the Netscape bookmark tree without interpreting imported HTML as UI."""
from html.parser import HTMLParser
from html import unescape
from html.entities import html5
import re
from .encoding import decode_html

# Known inert bookmark metadata. Event handlers and arbitrary HTML attributes are not imported.
METADATA = frozenset(('add_date', 'last_modified', 'last_visit', 'icon', 'icon_uri', 'personal_toolbar_folder', 'shortcuturl', 'tags', 'feedurl', 'web_panel', 'last_charset', 'id', 'folded', 'unfiled_bookmarks_folder', 'mobile_bookmarks_folder'))


# Chromium exports can contain literal ampersands in URLs. HTMLParser's generic
# attribute unescape would also decode ambiguous fragments such as &copy=1.
_ATTRIBUTE = re.compile(r"""\s+([^\s=<>/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?""")
_REFERENCE = re.compile(r'&(?:#[xX][0-9a-fA-F]+;?|#[0-9]+;?|[A-Za-z][A-Za-z0-9]*;)')


def attribute_values(start_tag):
    def decode(match):
        value = match.group()
        return unescape(value) if value.startswith('&#') else html5.get(value[1:], value)
    result = {}
    for match in _ATTRIBUTE.finditer(start_tag):
        key, *parts = match.groups()
        value = next((part for part in parts if part is not None), None)
        result.setdefault(key.lower(), None if value is None else _REFERENCE.sub(decode, value))
    return result


class BookmarkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = []
        self.stack = [self.root]
        self.pending = None
        self.capture = None
        self.parts = []
        self.attrs = {}
        self.last = None
        self.saw_dl = False
        self.saw_bookmark = False

    def finish_capture(self):
        if self.capture is None:
            return
        kind, text, attrs = self.capture, ''.join(self.parts), self.attrs
        self.capture = None
        self.parts = []
        if kind == 'dd':
            if self.last is not None:
                self.last['description'] = text.strip('\r\n\t ')
            return
        metadata = {k: v for k, v in attrs.items() if k in METADATA and v is not None}
        if kind == 'h3':
            node = {'type': 'folder', 'title': text, 'attrs': metadata, 'children': []}
            self.pending = node
        elif 'href' in attrs and attrs['href'] is not None:
            node = {'type': 'bookmark', 'title': text, 'url': attrs['href'], 'attrs': metadata}
            self.pending = None
        else:
            return
        self.stack[-1].append(node)
        self.last = node
        self.saw_bookmark = True

    def handle_starttag(self, tag, attrs):
        if tag in ('dt', 'h3', 'a', 'dl', 'hr', 'dd'):
            self.finish_capture()
        if tag in ('h3', 'a', 'dd'):
            self.capture = tag
            self.attrs = attribute_values(self.get_starttag_text())
            self.parts = []
        elif tag == 'dt':
            self.pending = None
        elif tag == 'dl':
            self.saw_dl = True
            if self.pending is not None:
                self.stack.append(self.pending['children'])
                self.pending = None
            else:
                # Root and otherwise anonymous lists share the current children.
                self.stack.append(self.stack[-1])
        elif tag == 'hr':
            node = {'type': 'separator'}
            self.stack[-1].append(node)
            self.last = node
            self.pending = None
            self.saw_bookmark = True
        elif tag == 'br' and self.capture == 'dd':
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag == self.capture:
            self.finish_capture()
        if tag == 'dl':
            self.finish_capture()
            if len(self.stack) > 1:
                self.stack.pop()
            self.pending = None

    def handle_data(self, data):
        if self.capture is not None:
            self.parts.append(data)


def parse_bookmarks(data):
    text = decode_html(data)
    parser = BookmarkParser()
    parser.feed(text)
    parser.close()
    parser.finish_capture()
    if not parser.saw_dl or (not parser.saw_bookmark and 'netscape-bookmark-file-1' not in text[:4096].lower()):
        raise ValueError('Keine gültige Bookmark-HTML-Datei erkannt.')
    return parser.root
