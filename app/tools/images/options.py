from dataclasses import dataclass


@dataclass(frozen=True)
class ImageOptions:
    format: str = 'WEBP'
    transparent: bool = True
    compression: int | None = 50
    strict_lossless: bool = False

    def __post_init__(self):
        if self.format not in ('ORIGINAL', 'PNG', 'JPEG', 'JPG', 'WEBP', 'ICO'):
            raise ValueError('Unbekanntes Zielformat')
        if self.compression not in (None, 20, 50, 80):
            raise ValueError('Unbekannte Kompressionsstufe')
