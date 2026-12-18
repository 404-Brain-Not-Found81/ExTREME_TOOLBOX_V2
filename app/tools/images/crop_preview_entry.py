"""Decode only the selected editing preview in a cancellable child process."""
import struct
import sys
from .edit import crop_preview


def main():
    try:
        size, data = crop_preview(sys.argv[1])
        sys.stdout.buffer.write(struct.pack('>II', *size))
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return 0
    except Exception as exc:
        sys.stderr.buffer.write(str(exc).encode('utf-8', errors='replace'))
        return 1


if __name__ == '__main__':
    sys.exit(main())
