"""Executed only in an isolated Python subprocess on Windows."""
import ctypes
import os
import sys
from pathlib import Path


def main():
    path = Path(sys.argv[1]).resolve(strict=True)
    with os.add_dll_directory(str(path.parent)):
        lib = ctypes.CDLL(str(path))
        api = lib.mpv_client_api_version
        api.argtypes = []
        api.restype = ctypes.c_ulong
        version = api()
        if version >> 16 != 2:
            raise RuntimeError('libmpv Client-API major version must be 2')
        # Verify essential entry points without opening any playback window.
        for name in ('mpv_create', 'mpv_initialize', 'mpv_terminate_destroy'):
            getattr(lib, name)
        print(f'libmpv API {version >> 16}.{version & 0xffff}')


if __name__ == '__main__':
    main()
