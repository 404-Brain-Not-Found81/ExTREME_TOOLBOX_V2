"""Local SHORT_PROMPTS file-backed application; Python 3.9+."""
import argparse
import json
import os
import subprocess
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'prompt_generator_defaults.json'
HOST, PORT = '127.0.0.1', 8765
URL = f'http://{HOST}:{PORT}/'
LOCK = threading.Lock()
STATIC = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/index.html': ('index.html', 'text/html; charset=utf-8'),
          '/assets/app.js': ('assets/app.js', 'text/javascript; charset=utf-8'),
          '/assets/style.css': ('assets/style.css', 'text/css; charset=utf-8'),
          '/assets/favicon.svg': ('assets/favicon.svg', 'image/svg+xml')}

class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def load_data():
    with DATA.open(encoding='utf-8') as file:
        return json.load(file)


def save_data(data):
    # Replace the complete file only after the new contents are written successfully.
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         dir=DATA.parent, prefix='.prompts-', suffix='.tmp', delete=False) as file:
            name = file.name
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write('\n')
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, DATA)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def field(payload, key, limit):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise RequestError(f'Ungültiges Feld: {key}.')
    return value.strip()


def change(data, payload):
    action = payload.get('action')
    category = field(payload, 'category', 200)
    group = next((g for g in data if g['name'] == category), None)
    if action == 'add':
        prompt = field(payload, 'prompt', 300)
        description = field(payload, 'description', 10000)
        if not prompt.startswith('/') or not prompt[1:].strip() or any(c in prompt for c in '\r\n\t'):
            raise RequestError('Der Kurzprompt muss mit / beginnen und einzeilig sein.')
        if any(prompt.casefold() in (p['prompt'].casefold(), p.get('prompt_en', p['prompt']).casefold())
               for g in data for p in g['prompts']):
            raise RequestError('Dieser Kurzprompt existiert bereits.', 409)
        if payload.get('newCategory') is True:
            if any(category.casefold() in (g['name'].casefold(), g.get('name_en', g['name']).casefold())
                   for g in data):
                raise RequestError('Diese Kategorie existiert bereits.', 409)
            group = {'name': category, 'prompts': []}
            data.append(group)
        elif group is None:
            raise RequestError('Die gewählte Kategorie existiert nicht mehr.', 409)
        group['prompts'].append({'prompt': prompt, 'description': description})
    elif action == 'deleteCategory':
        if group is None:
            raise RequestError('Die Kategorie existiert nicht mehr.', 409)
        data.remove(group)
    elif action == 'deletePrompt':
        prompt = field(payload, 'prompt', 300)
        if group is None:
            raise RequestError('Die Kategorie existiert nicht mehr.', 409)
        entry = next((p for p in group['prompts'] if p['prompt'] == prompt), None)
        if entry is None:
            raise RequestError('Der Kurzprompt existiert nicht mehr.', 409)
        group['prompts'].remove(entry)
    else:
        raise RequestError('Unbekannte Aktion.')
    return data


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self, status, data):
        self.reply(status, json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 'application/json; charset=utf-8')

    def check_host(self):
        if self.headers.get('Host') != f'{HOST}:{self.server.server_port}':
            raise RequestError('Unzulässiger Host.', 403)

    def do_GET(self):
        try:
            self.check_host()
            path = urlsplit(self.path).path
            if path == '/api/prompts':
                with LOCK:
                    data = load_data()
                self.json_reply(200, data)
            elif path in STATIC:
                filename, kind = STATIC[path]
                self.reply(200, (ROOT / filename).read_bytes(), kind)
            else:
                raise RequestError('Nicht gefunden.', 404)
        except RequestError as error:
            self.json_reply(error.status, {'error': str(error)})
        except (OSError, ValueError):
            self.json_reply(500, {'error': 'Projektdatei konnte nicht gelesen werden.'})

    def do_POST(self):
        try:
            self.check_host()
            if self.path != '/api/prompts':
                raise RequestError('Nicht gefunden.', 404)
            if self.headers.get('Origin') != f'http://{HOST}:{self.server.server_port}' or self.headers.get_content_type() != 'application/json':
                raise RequestError('Unzulässige Anfrage.', 403)
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 65536:
                raise RequestError('Ungültige Anfragegröße.', 413)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise RequestError('Ungültige Anfragedaten.')
            with LOCK:
                data = change(load_data(), payload)
                save_data(data)
            self.json_reply(200, data)
        except RequestError as error:
            self.json_reply(error.status, {'error': str(error)})
        except (ValueError, UnicodeError):
            self.json_reply(400, {'error': 'Ungültige JSON-Daten.'})
        except OSError:
            self.json_reply(500, {'error': 'Die Änderung konnte nicht in der Projektdatei gespeichert werden.'})


def open_browser(url):
    """Prefer the most recently foregrounded recognizable Windows browser."""
    if os.name == 'nt':
        try:
            import ctypes
            from ctypes import wintypes
            user = ctypes.windll.user32
            kernel = ctypes.windll.kernel32
            user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
            user.GetWindowThreadProcessId.restype = wintypes.DWORD
            user.IsWindowVisible.argtypes = [wintypes.HWND]
            user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
            kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            browsers = {'chrome.exe', 'msedge.exe', 'firefox.exe', 'brave.exe', 'vivaldi.exe', 'opera.exe', 'opera_gx.exe', 'waterfox.exe', 'librewolf.exe'}
            found = []
            callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            @callback_type
            def visit(hwnd, _):
                if not user.IsWindowVisible(hwnd) or not user.GetWindowTextLengthW(hwnd):
                    return True
                pid = wintypes.DWORD()
                user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                handle = kernel.OpenProcess(0x1000, False, pid.value)
                if handle:
                    try:
                        buf = ctypes.create_unicode_buffer(32768)
                        size = wintypes.DWORD(len(buf))
                        if kernel.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)) and Path(buf.value).name.lower() in browsers:
                            found.append(buf.value)
                            return False
                    finally:
                        kernel.CloseHandle(handle)
                return True
            user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
            user.EnumWindows(visit, 0)
            if found:
                exe = found[0]
                args = ['-new-tab'] if Path(exe).name.lower() in {'firefox.exe', 'waterfox.exe', 'librewolf.exe'} else []
                subprocess.Popen([exe, *args, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
        except (OSError, AttributeError, ValueError):
            pass
    return webbrowser.open_new_tab(url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--open-browser', action='store_true')
    args = parser.parse_args()
    try:
        load_data()
        with ThreadingHTTPServer((HOST, PORT), Handler) as server:
            print(f'SHORT_PROMPTS: {URL}\nZum Beenden Strg+C drücken oder dieses Fenster schließen.', flush=True)
            if args.open_browser:
                # The listening socket is already bound; browser requests can connect immediately.
                if not open_browser(URL):
                    print(f'Browser bitte manuell öffnen: {URL}', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        print('\nServer beendet.')
    except (OSError, ValueError) as error:
        print(f'Start fehlgeschlagen: {error}')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
