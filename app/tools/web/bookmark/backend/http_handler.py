from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit
import json
import re
from .config import FRONTEND, LOGICAL_THREADS, WORKERS, VERSION, MAX_REQUEST
from .bookmarks.parser import parse_bookmarks
from .bookmarks.exporter import export_bookmarks


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # No bookmark data or request logs are stored.

    def send_data(self, data, mime, status=200, download=False):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if download:
            self.send_header('Content-Disposition', 'attachment; filename="LETZ_Bookmarks.html"')
        self.end_headers()
        self.wfile.write(data)

    def json_data(self, obj, status=200):
        self.send_data(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 'application/json; charset=utf-8', status)

    def trusted(self):
        host = f'127.0.0.1:{self.server.server_port}'
        return self.headers.get('Host') == host and self.headers.get('Origin') in (None, 'http://' + host)

    def do_GET(self):
        if not self.trusted():
            return self.json_data({'error': 'Unzulässiger Zugriff.'}, 403)
        location = urlsplit(self.path)
        path = location.path
        if path == '/api/info':
            return self.json_data({'threads': LOGICAL_THREADS, 'workers': WORKERS, 'version': VERSION})
        relative = 'index.html' if path == '/' else path.lstrip('/')
        target = (FRONTEND / ("index.en.html" if relative == "index.html" and getattr(self.server,"ui_language","de") == "en" else relative)).resolve()
        if not target.is_relative_to(FRONTEND) or not target.is_file() or target.suffix not in ('.html', '.css', '.js', '.png'):
            return self.json_data({'error': 'Nicht gefunden.'}, 404)
        mime = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
                '.js': 'text/javascript; charset=utf-8', '.png': 'image/png'}[target.suffix]
        data = target.read_bytes()
        if relative == "index.html" and location.query == "embedded=1":
            data = data.replace(b"<body>", b'<body class="embedded">')
            data = re.sub(rb'<img\b[^>]*\bclass="logo"[^>]*>', b"", data)
        self.send_data(data, mime)

    def do_POST(self):
        if not self.trusted() or self.headers.get('X-LETZ-Request') != '1':
            return self.json_data({'error': 'Unzulässiger Zugriff.'}, 403)
        path = urlsplit(self.path).path
        if path not in ('/api/import', '/api/export'):
            return self.json_data({'error': 'Nicht gefunden.'}, 404)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_REQUEST:
                return self.json_data({'error': 'Datei leer oder über 128 MiB.'}, 413)
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError('Unvollständige Anfrage.')
            if path == '/api/import':
                return self.json_data({'tree': parse_bookmarks(body)})
            data = export_bookmarks(json.loads(body))
            self.send_data(data, 'text/html; charset=utf-8', download=True)
        except (ValueError, UnicodeError, RecursionError, LookupError) as exc:
            self.json_data({'error': str(exc) or 'Ungültige Daten.'}, 400)
