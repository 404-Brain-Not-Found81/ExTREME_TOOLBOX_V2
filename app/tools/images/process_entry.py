"""Isolated codec process. Only the GUI may publish a finished output."""
import json
import sys
from threading import Event
from .convert import convert_image
from .options import ImageOptions


def main():
    try:
        job = json.loads(sys.argv[1])
        result = convert_image(job['path'], job['directory'], ImageOptions(**job['options']), Event(),
                               job['threads'], output_stem=job['stem'], crop=job['crop'])
        print(json.dumps(dict(name=result.path.name, original=result.original_bytes,
                              output=result.output_bytes, message=result.message, ssim=result.ssim,
                              guard_limited=result.guard_limited, target_reached=result.target_reached)), flush=True)
        return 0
    except Exception as exc:
        print(json.dumps({'error': str(exc)}), flush=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
