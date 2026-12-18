"""Lightweight PE validation before starting a user-supplied binary."""
import struct


def validate_pe(path, *, dll=False):
    with path.open('rb') as stream:
        dos = stream.read(64)
        if len(dos) != 64 or dos[:2] != b'MZ':
            raise ValueError(f'{path.name}: keine Windows-PE-Datei')
        offset = struct.unpack_from('<I', dos, 60)[0]
        if offset < 64 or offset > path.stat().st_size - 26:
            raise ValueError(f'{path.name}: ungültiger PE-Header')
        stream.seek(offset)
        header = stream.read(24)
        if header[:4] != b'PE\0\0':
            raise ValueError(f'{path.name}: ungültige PE-Signatur')
        machine, sections, _, _, _, optional_size, flags = struct.unpack('<HHIIIHH', header[4:])
        magic = stream.read(2)
        if (machine, magic) not in ((0x14c, b'\x0b\x01'), (0x8664, b'\x0b\x02'), (0xaa64, b'\x0b\x02')) or not sections or optional_size < 2 or offset + 24 + optional_size + 40*sections > path.stat().st_size:
            raise ValueError(f'{path.name}: ungültige oder nicht unterstützte PE-Architektur')
        if not flags & 2 or bool(flags & 0x2000) != dll:
            raise ValueError(f'{path.name}: falscher Dateityp (EXE/DLL)')
        return machine
