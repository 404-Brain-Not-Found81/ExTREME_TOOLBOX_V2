import sqlite3
from pathlib import Path
from app.config import DATABASE


def initialize_database(path: Path = DATABASE) -> bool:
    """Create a valid empty SQLite database, without adding application tables."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size:
        return False
    connection = sqlite3.connect(path)
    try:
        # VACUUM writes the SQLite header even without user tables.
        connection.execute("VACUUM")
    finally:
        connection.close()
    return True
