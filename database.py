"""SQLite persistence for simulated SmartStep readings."""

import math
import sqlite3
from contextlib import closing
from pathlib import Path


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent / "smartstep.db"


def _connect(database_path=None):
    database_path = database_path or DEFAULT_DATABASE_PATH
    connection = sqlite3.connect(str(database_path))
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(database_path=None):
    """Create the simulated readings table if it does not exist."""
    with closing(_connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS footsteps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    pressure_level TEXT NOT NULL,
                    voltage_v REAL NOT NULL,
                    power_w REAL NOT NULL,
                    energy_j REAL NOT NULL,
                    simulated INTEGER NOT NULL DEFAULT 1
                )
                """
            )


def add_footsteps(records, database_path=None):
    """Save a list of reading dictionaries and return their database IDs."""
    if not records:
        return []
    required = {
        "timestamp", "session_id", "pressure_level",
        "voltage_v", "power_w", "energy_j",
    }
    for record in records:
        if not required.issubset(record):
            raise ValueError("Each record must include all reading fields.")
        if record["pressure_level"] not in ("Low", "Medium", "High"):
            raise ValueError("Pressure must be Low, Medium, or High.")
        for field in ("voltage_v", "power_w", "energy_j"):
            value = record[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value < 0
            ):
                raise ValueError("{} must be a non-negative number.".format(field))

    record_ids = []
    with closing(_connect(database_path)) as connection:
        with connection:
            for record in records:
                cursor = connection.execute(
                    """
                    INSERT INTO footsteps
                        (timestamp, session_id, pressure_level, voltage_v, power_w, energy_j)
                    VALUES
                        (:timestamp, :session_id, :pressure_level, :voltage_v, :power_w, :energy_j)
                    """,
                    record,
                )
                record_ids.append(cursor.lastrowid)
    return record_ids


def get_footsteps(database_path=None):
    """Return saved readings in newest-first order as dictionaries."""
    with closing(_connect(database_path)) as connection:
        rows = connection.execute(
            "SELECT id, timestamp, session_id, pressure_level, voltage_v, "
            "power_w, energy_j, simulated FROM footsteps ORDER BY timestamp DESC, id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def delete_footsteps(record_ids, database_path=None):
    """Delete selected readings and return the number of records removed."""
    if not record_ids:
        return 0
    if any(isinstance(record_id, bool) or not isinstance(record_id, int) or record_id < 1
           for record_id in record_ids):
        raise ValueError("Record IDs must be positive whole numbers.")
    placeholders = ",".join("?" for _ in record_ids)
    with closing(_connect(database_path)) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM footsteps WHERE id IN ({})".format(placeholders),
                tuple(record_ids),
            )
            return cursor.rowcount
