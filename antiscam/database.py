"""PostgreSQL access for imported reports and public suspicious-message samples."""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row


DATABASE_NAME = "antiscamdb"
DATABASE_URL_ENV = "ANTISCAM_DATABASE_URL"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def connect() -> psycopg.Connection[Any]:
    """Connect only to the project database configured by the operator."""
    database_url = os.environ.get(DATABASE_URL_ENV)
    if not database_url:
        raise RuntimeError(f"Set {DATABASE_URL_ENV} to connect to PostgreSQL database {DATABASE_NAME}.")
    connection = psycopg.connect(database_url, row_factory=dict_row)
    database = connection.execute("SELECT current_database() AS name").fetchone()["name"]
    if database != DATABASE_NAME:
        connection.close()
        raise RuntimeError(
            f"{DATABASE_URL_ENV} must connect to database {DATABASE_NAME!r}, got {database!r}."
        )
    return connection


def list_suspicious_messages(limit: int, offset: int) -> dict[str, Any]:
    with connect() as connection:
        total = connection.execute(
            "SELECT count(*) AS total FROM antiscam_import.suspicious_messages"
        ).fetchone()["total"]
        items: Sequence[dict[str, Any]] = connection.execute(
            """SELECT id, source_dataset, source_label, message, imported_at
               FROM antiscam_import.suspicious_messages
               ORDER BY id
               LIMIT %s OFFSET %s""",
            (limit, offset),
        ).fetchall()
    return {"total": total, "limit": limit, "offset": offset, "items": items}


def get_suspicious_message(message_id: int) -> dict[str, Any] | None:
    with connect() as connection:
        return connection.execute(
            """SELECT id, source_dataset, source_label, message, imported_at
               FROM antiscam_import.suspicious_messages
               WHERE id = %s""",
            (message_id,),
        ).fetchone()
