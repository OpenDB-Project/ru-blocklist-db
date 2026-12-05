"""SQLite evidence storage."""
import sqlite3
from pathlib import Path

from .store import ingest


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(Path(__file__).with_name("evidence.sql").read_text())
    return conn


__all__ = ["connect", "ingest"]
