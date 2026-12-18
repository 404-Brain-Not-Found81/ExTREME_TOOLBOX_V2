from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional, Union

APP_TITLE = "Termin-Tool für Chatwiedergabe"
MAX_APPOINTMENTS = 100
MAX_REMINDERS = 5
DEFAULT_DURATION_MINUTES = 5
MAX_DURATION_MINUTES = 10080
DURATION_PRESETS = ("1", "5", "10", "15", "20", "30", "45", "60", "90", "120", "180", "240")
DEFAULT_EMOJI = "📆"
GERMAN_MONTHS = ("", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")
OUTPUT_FILENAME = "Termine.txt"
DATE_FORMAT = "%d.%m.%Y"
TIME_FORMAT = "%H:%M"

HEADER_TEXT = (
    "Folgende Termine sind in meinem Terminkalender entsprechend einzutragen, die Regeln sind wie folgt:\n"
    "+ Titel ist immer: Emoji + Terminname\n"
    "+ Die Termindauer ist in Minuten angegeben und beträgt ohne Änderung 5 Minuten.\n"
    "+ Wurde keine Erinnerung hinzugefügt, dann ist automatisch immer eine Erinnerung 30 Minuten vor dem Termin eine Erinnerung strickt hinzuzufügen."
)

START_MARKER = "===== Termin {number:03d} ====="
END_MARKER = "===== Ende Termin ====="


@dataclass
class Appointment:
    emoji: str
    title: str
    date_text: str
    time_text: str
    reminders: List[str] = field(default_factory=list)
    description: str = ""
    duration_minutes: int = DEFAULT_DURATION_MINUTES

    @property
    def effective_emoji(self) -> str:
        return self.emoji.strip() or DEFAULT_EMOJI

    @property
    def full_title(self) -> str:
        return f"{self.effective_emoji} {self.title.strip()}"

    @property
    def effective_reminders(self) -> List[str]:
        cleaned = [item.strip() for item in self.reminders if item.strip()]
        return cleaned if cleaned else ["30 Minuten vorher (automatisch)"]


def app_directory() -> Path:
    """Return the directory containing the executable/script, never the current working directory."""
    return Path(__file__).resolve().parent


def desktop_directory() -> Path:
    """Tatsächlicher Desktop des angemeldeten Benutzers (auch umgeleitet)."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        from uuid import UUID

        folder_id = (ctypes.c_ubyte * 16).from_buffer_copy(
            UUID("B4BFCC3A-DB2C-424C-B029-7FE99A87C641").bytes_le)
        path = ctypes.c_void_p()
        get_path = ctypes.windll.shell32.SHGetKnownFolderPath
        get_path.argtypes = (ctypes.c_void_p, wintypes.DWORD, wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p))
        get_path.restype = ctypes.c_long
        free = ctypes.windll.ole32.CoTaskMemFree
        free.argtypes = (ctypes.c_void_p,)
        free.restype = None
        try:
            result = get_path(ctypes.byref(folder_id), 0, None, ctypes.byref(path))
            if result != 0 or not path.value:
                raise OSError(f"Windows-Desktop konnte nicht ermittelt werden (HRESULT 0x{result & 0xFFFFFFFF:08X}).")
            return Path(ctypes.wstring_at(path))
        finally:
            if path.value:
                free(path)
    return Path.home() / "Desktop"


def output_path() -> Path:
    return desktop_directory() / OUTPUT_FILENAME


def normalize_date(value: str) -> str:
    value = value.strip()
    parts = value.split(".")
    if len(parts) != 3:
        raise ValueError("Datum muss im Format TT.MM.JJJJ eingegeben werden.")
    try:
        day, month, year = (int(part) for part in parts)
        parsed = date(year, month, day)
    except (TypeError, ValueError) as exc:
        raise ValueError("Ungültiges Datum. Erwartet wird TT.MM.JJJJ.") from exc
    return parsed.strftime(DATE_FORMAT)


def normalize_time(value: str) -> str:
    value = value.strip()
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", value)
    if not match:
        raise ValueError("Uhrzeit muss im Format HH:MM eingegeben werden.")
    hour, minute = map(int, match.groups())
    if hour > 23 or minute > 59:
        raise ValueError("Ungültige Uhrzeit. Erwartet wird HH:MM von 00:00 bis 23:59.")
    return f"{hour:02d}:{minute:02d}"


def normalize_duration(value: Union[str, int]) -> int:
    """Validate an editable duration in whole minutes; do not silently round it."""
    if isinstance(value, bool) or not re.fullmatch(r"[0-9]+", str(value).strip()):
        raise ValueError("Termindauer muss als ganze Zahl in Minuten eingegeben werden.")
    duration = int(str(value).strip())
    if not 1 <= duration <= MAX_DURATION_MINUTES:
        raise ValueError(f"Termindauer muss zwischen 1 und {MAX_DURATION_MINUTES} Minuten liegen.")
    return duration


def validate_appointment(appointment: Appointment) -> Appointment:
    title = appointment.title.strip()
    if not title:
        raise ValueError("Bitte einen Termintitel eingeben.")

    normalized_date = normalize_date(appointment.date_text)
    normalized_time = normalize_time(appointment.time_text)
    normalized_duration = normalize_duration(appointment.duration_minutes)
    reminders = [item.strip() for item in appointment.reminders if item.strip()]

    if len(reminders) > MAX_REMINDERS:
        raise ValueError(f"Es sind maximal {MAX_REMINDERS} Erinnerungen erlaubt.")

    if any("\n" in reminder or "\r" in reminder for reminder in reminders):
        raise ValueError("Erinnerungen dürfen keine Zeilenumbrüche enthalten.")

    return Appointment(
        emoji=appointment.emoji.strip() or DEFAULT_EMOJI,
        title=title,
        date_text=normalized_date,
        time_text=normalized_time,
        reminders=reminders,
        description=appointment.description.rstrip(),
        duration_minutes=normalized_duration,
    )


def serialize_appointments(appointments: List[Appointment]) -> str:
    if len(appointments) > MAX_APPOINTMENTS:
        raise ValueError(f"Es können maximal {MAX_APPOINTMENTS} Termine gespeichert werden.")

    lines: List[str] = [HEADER_TEXT, ""]
    for number, raw_appointment in enumerate(appointments, start=1):
        appointment = validate_appointment(raw_appointment)
        lines.append(START_MARKER.format(number=number))
        lines.append(f"Titel: {appointment.full_title}")
        lines.append(f"Datum: {appointment.date_text}")
        lines.append(f"Uhrzeit: {appointment.time_text}")
        unit = "Minute" if appointment.duration_minutes == 1 else "Minuten"
        lines.append(f"Termindauer: {appointment.duration_minutes} {unit}")
        for reminder_number, reminder in enumerate(appointment.effective_reminders, start=1):
            lines.append(f"Erinnerung {reminder_number}: {reminder}")
        lines.append("Beschreibung:")
        if appointment.description:
            lines.extend(appointment.description.splitlines())
        else:
            lines.append("-")
        lines.append(END_MARKER)
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def save_appointments(appointments: List[Appointment], destination: Optional[Path] = None) -> Path:
    destination = destination or output_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = serialize_appointments(appointments)

    # Atomic replace avoids a half-written Termine.txt if saving is interrupted.
    handle, temp_name = tempfile.mkstemp(
        prefix=f".{destination.stem}_",
        suffix=".tmp",
        dir=destination.parent,
        text=False,
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(handle, "wb") as temp_file:
            temp_file.write(content.encode("utf-8-sig"))
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, destination)
    except Exception:
        try:
            temp_path.unlink(missing_ok=True)
        finally:
            raise

    return destination


def parse_appointments(text: str) -> List[Appointment]:
    """Parse files written by this tool. Unknown/free text outside appointment blocks is ignored."""
    text = text.lstrip("\ufeff")
    block_pattern = re.compile(
        r"^===== Termin \d{3} =====\s*$\n(.*?)^===== Ende Termin =====\s*$",
        re.MULTILINE | re.DOTALL,
    )
    appointments: List[Appointment] = []

    for block in block_pattern.findall(text):
        lines = block.splitlines()
        try:
            description_start = lines.index("Beschreibung:")
        except ValueError:
            description_start = len(lines)
        fields = lines[:description_start]
        title_line = next((line for line in fields if line.startswith("Titel: ")), "")
        date_line = next((line for line in fields if line.startswith("Datum: ")), "")
        time_line = next((line for line in fields if line.startswith("Uhrzeit: ")), "")
        duration_line = next((line for line in fields if line.startswith("Termindauer: ")), None)

        if not (title_line and date_line and time_line):
            continue

        full_title = title_line[len("Titel: "):].strip()
        if " " in full_title:
            emoji, title = full_title.split(" ", 1)
        else:
            emoji, title = DEFAULT_EMOJI, full_title

        reminders = []
        for line in fields:
            if re.match(r"^Erinnerung \d+: ", line):
                reminder = line.split(": ", 1)[1].strip()
                if reminder and reminder != "30 Minuten vorher (automatisch)":
                    reminders.append(reminder)

        description = ""
        try:
            desc_index = lines.index("Beschreibung:")
            desc_lines = lines[desc_index + 1 :]
            if desc_lines == ["-"]:
                desc_lines = []
            description = "\n".join(desc_lines).rstrip()
        except ValueError:
            pass

        try:
            # Old Termine.txt files have no duration and therefore use the default.
            duration = DEFAULT_DURATION_MINUTES
            if duration_line is not None:
                match = re.fullmatch(r"([0-9]+) (?:Minute|Minuten)", duration_line[len("Termindauer: "):].strip())
                if match is None:
                    continue
                duration = normalize_duration(match.group(1))
            appointment = validate_appointment(
                Appointment(
                    emoji=emoji,
                    title=title,
                    date_text=date_line[len("Datum: "):].strip(),
                    time_text=time_line[len("Uhrzeit: "):].strip(),
                    reminders=reminders[:MAX_REMINDERS],
                    description=description,
                    duration_minutes=duration,
                )
            )
        except ValueError:
            continue

        appointments.append(appointment)
        if len(appointments) >= MAX_APPOINTMENTS:
            break

    return appointments


def load_appointments(source: Optional[Path] = None) -> List[Appointment]:
    if source is None:
        source = output_path()
        # Bestehende Termine beim ersten Wechsel erhalten; nie in die alte
        # Projektdatei zurückschreiben. Eine vorhandene Desktop-Datei hat Vorrang.
        if not source.exists():
            source = app_directory() / OUTPUT_FILENAME
    if not source.exists():
        return []
    return parse_appointments(source.read_text(encoding="utf-8-sig"))


