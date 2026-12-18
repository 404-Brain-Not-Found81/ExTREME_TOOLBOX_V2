import argparse
import sys
from backend.bootstrap import install_dependencies
from backend.config import VERSION, LOGICAL_THREADS, WORKERS
from backend.server import BookmarkServer
from backend.http_handler import Handler
from backend.browser import open_interface


def main():
    if sys.version_info < (3, 10):
        raise SystemExit('Python 3.10 oder neuer erforderlich.')
    parser = argparse.ArgumentParser(description='L.E.T.Z. BOOKMARK')
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    install_dependencies()
    with BookmarkServer(('127.0.0.1', args.port), Handler) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(f'L.E.T.Z. BOOKMARK {VERSION} | {WORKERS}/{LOGICAL_THREADS} Worker | {url}', flush=True)
        if not args.no_browser:
            open_interface(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('\nBeendet.')


if __name__ == '__main__':
    main()
