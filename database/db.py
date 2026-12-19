"""SQLite connection and schema setup."""

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path("data") / "year_in_review.db"

# Amount is TEXT so decimal values stay exact. Dates are ISO strings.
SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    event_date TEXT,
    source_type TEXT NOT NULL,
    source_file TEXT NOT NULL,
    source_location TEXT NOT NULL,
    title TEXT,
    description TEXT,
    category TEXT,
    project_name TEXT,
    amount TEXT,
    currency TEXT,
    duration_minutes REAL,
    privacy_level TEXT NOT NULL DEFAULT 'private',
    evidence_ref TEXT
)
"""


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open the database, creating the folder and table if they don't exist yet."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    conn.commit()
    return conn