"""Lifecycle of the embedded loopback server; no storage or browser launch."""
from threading import Thread
from .http_handler import Handler
from .server import BookmarkServer


class BookmarkSession:
    def __init__(self):
        self.server = BookmarkServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}/'
        self.thread = Thread(target=self.server.serve_forever, kwargs={'poll_interval': 0.1},
                             name='bookmark-http', daemon=True)
        try:
            self.thread.start()
        except BaseException:
            self.server.server_close()
            raise

    def close(self):
        if self.server is not None:
            server, self.server = self.server, None
            server.shutdown()
            self.thread.join()
            server.server_close()
