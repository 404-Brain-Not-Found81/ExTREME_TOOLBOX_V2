"""One loopback-only process per web tool, no browser or background daemon."""
import argparse
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys
from threading import Thread
from urllib.parse import urlsplit, unquote
from app.config import ROOT

HERE = Path(__file__).resolve().parent

# Fixed types for allowed local assets; no Windows registry scan.
ASSET_TYPES = {
    '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8', '.webp': 'image/webp',
    '.png': 'image/png', '.ico': 'image/x-icon', '.svg': 'image/svg+xml',
    '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf',
}


def static_handler(folder):
    root = HERE / folder
    class StaticHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass
        def do_GET(self):
            if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
                self.send_error(403); return
            relative = unquote(urlsplit(self.path).path).lstrip('/') or 'Rechner.html'
            target = (root / relative).resolve()
            if not target.is_relative_to(root) or not target.is_file() or target.suffix.lower() not in ASSET_TYPES:
                self.send_error(404); return
            data = target.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', ASSET_TYPES[target.suffix.lower()])
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(data)
    return StaticHandler


def prepare_prompt_data(data_dir=None):
    from .shortprompts import server as prompts
    destination = (Path(data_dir) if data_dir else ROOT / 'data' / 'shortprompts') / 'prompt_generator_defaults.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        # Exclusive initialization prevents overwriting an existing user catalogue.
        try:
            with destination.open('xb') as output:
                output.write((HERE / 'shortprompts' / destination.name).read_bytes())
        except FileExistsError:
            pass
    prompts.DATA = destination
    # The first GET /api/prompts reads and validates the data; no duplicate startup parse.
    return prompts


def create_server(tool, data_dir=None):
    address = ('127.0.0.1', 0)
    if tool == 'bookmark':
        from .bookmark.backend.server import BookmarkServer
        from .bookmark.backend.http_handler import Handler
        return BookmarkServer(address, Handler), '/?embedded=1'
    if tool == 'shortprompts':
        prompts = prepare_prompt_data(data_dir)
        class Handler(prompts.Handler):
            def log_message(self, *_):
                pass
        class PromptServer(ThreadingHTTPServer):
            request_queue_size = 32
            daemon_threads = False  # Let an atomic save finish during graceful shutdown.
        return PromptServer(address, Handler), '/'
    if tool in ('calculator', 'tableviewer'):
        class StaticServer(ThreadingHTTPServer):
            request_queue_size = 32
        return StaticServer(address, static_handler(tool)), '/'
    raise ValueError('Unbekanntes Werkzeug')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('tool', choices=['calculator','bookmark','shortprompts','tableviewer'])
    args = parser.parse_args()
    with_server, path = create_server(args.tool)
    with with_server as server:
        def stop_on_parent_close():
            sys.stdin.buffer.read(1)
            server.shutdown()
        Thread(target=stop_on_parent_close, daemon=True).start()
        print(json.dumps({'port': server.server_port, 'path': path}), flush=True)
        server.serve_forever(poll_interval=.05)


if __name__ == '__main__':
    main()
