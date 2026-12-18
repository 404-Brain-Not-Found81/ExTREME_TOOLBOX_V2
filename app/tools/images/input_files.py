from pathlib import Path
import re

EXTENSIONS = frozenset(('.png','.jpg','.jpeg','.jpe','.jfif','.webp','.ico','.bmp','.tif','.tiff','.gif'))

def natural_key(path):
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r'(\d+)', Path(path).name)]

def folder_images(folder):
    return sorted((p for p in Path(folder).iterdir() if p.suffix.lower() in EXTENSIONS and p.is_file()), key=natural_key)

def supported_files(paths):
    return sorted((Path(p) for p in paths if Path(p).suffix.lower() in EXTENSIONS and Path(p).is_file()), key=natural_key)
