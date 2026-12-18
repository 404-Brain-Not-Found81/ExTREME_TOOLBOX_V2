"""Local-only HTTP server, with a bounded worker pool and stateless APIs."""
from concurrent.futures import ThreadPoolExecutor
from http.server import HTTPServer
from .config import WORKERS


class BookmarkServer(HTTPServer):
    request_queue_size = 32

    def __init__(self, address, handler):
        super().__init__(address, handler)
        self.pool = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix='bookmark')

    def process_request(self, request, client_address):
        self.pool.submit(self._handle, request, client_address)

    def _handle(self, request, address):
        try:
            request.settimeout(45)
            self.finish_request(request, address)
        except Exception:
            self.handle_error(request, address)
        finally:
            self.shutdown_request(request)

    def server_close(self):
        super().server_close()
        self.pool.shutdown(wait=True, cancel_futures=False)
