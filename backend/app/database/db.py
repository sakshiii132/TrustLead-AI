import os
import re
import sqlite3
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


DATABASE_PATH = Path(__file__).resolve().parent / "trustlead.db"



def translate_placeholders(query: str) -> str:
    """Convert SQLite-style placeholders without altering quoted SQL text."""
    result = []
    i = 0
    length = len(query)
    state = "normal"
    block_depth = 0
    dollar_tag = None

    while i < length:
        char = query[i]
        next_char = query[i + 1] if i + 1 < length else ""

        if state == "normal":
            if char == "'":
                state = "single"
                result.append(char)
                i += 1
            elif char == '"':
                state = "double"
                result.append(char)
                i += 1
            elif char == "-" and next_char == "-":
                state = "line_comment"
                result.append("--")
                i += 2
            elif char == "/" and next_char == "*":
                state = "block_comment"
                block_depth = 1
                result.append("/*")
                i += 2
            elif char == "$":
                match = re.match(r"\$(?:[A-Za-z_][A-Za-z0-9_]*)?\$", query[i:])
                if match:
                    dollar_tag = match.group(0)
                    state = "dollar"
                    result.append(dollar_tag)
                    i += len(dollar_tag)
                else:
                    result.append(char)
                    i += 1
            elif char == "?":
                result.append("%s")
                i += 1
            else:
                result.append(char)
                i += 1

        elif state == "single":
            result.append(char)
            i += 1
            if char == "\\" and i < length:
                result.append(query[i])
                i += 1
            elif char == "'":
                if i < length and query[i] == "'":
                    result.append(query[i])
                    i += 1
                else:
                    state = "normal"

        elif state == "double":
            result.append(char)
            i += 1
            if char == '"':
                if i < length and query[i] == '"':
                    result.append(query[i])
                    i += 1
                else:
                    state = "normal"

        elif state == "line_comment":
            result.append(char)
            i += 1
            if char == "\n":
                state = "normal"

        elif state == "block_comment":
            if char == "/" and next_char == "*":
                result.append("/*")
                block_depth += 1
                i += 2
            elif char == "*" and next_char == "/":
                result.append("*/")
                block_depth -= 1
                i += 2
                if block_depth == 0:
                    state = "normal"
            else:
                result.append(char)
                i += 1

        elif state == "dollar":
            if query.startswith(dollar_tag, i):
                result.append(dollar_tag)
                i += len(dollar_tag)
                state = "normal"
                dollar_tag = None
            else:
                result.append(char)
                i += 1

    return "".join(result)


class PostgresConnection:
    """Compatibility adapter for existing SQLite-style SQL calls."""

    def __init__(self, connection):
        self._connection = connection

    def execute(self, query, parameters=()):
        return self._connection.execute(
            translate_placeholders(query),
            parameters
        )

    def executemany(self, query, parameters):
        cursor = self._connection.cursor()
        cursor.executemany(
            translate_placeholders(query),
            parameters
        )
        return cursor
    def __enter__(self):
        self._connection.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self._connection.__exit__(
            exc_type, exc_value, traceback
        )

    def __getattr__(self, name):
        return getattr(self._connection, name)


def is_postgres():
    return bool(os.getenv("DATABASE_URL", "").strip())


def get_connection():
    database_url = os.getenv("DATABASE_URL", "").strip()

    if database_url:
        if database_url.startswith("postgres://"):
            database_url = database_url.replace(
                "postgres://", "postgresql://", 1
            )

        connection = psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=15
        )
        return PostgresConnection(connection)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    if is_postgres():
        _initialize_postgres()
    else:
        _initialize_sqlite()


def _initialize_sqlite():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS evidence_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                field TEXT NOT NULL,
                value TEXT NOT NULL,
                source TEXT NOT NULL,
                source_type TEXT DEFAULT 'unknown',
                source_url TEXT,
                checked_at TEXT,
                recorded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(evidence_history)"
            ).fetchall()
        }

        if "source_type" not in columns:
            connection.execute("""
                ALTER TABLE evidence_history
                ADD COLUMN source_type TEXT DEFAULT 'unknown'
            """)

        if "dataset_id" not in columns:
            connection.execute("""
                ALTER TABLE evidence_history
                ADD COLUMN dataset_id TEXT
            """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_evidence_dataset_claim
            ON evidence_history (
                dataset_id,
                company COLLATE NOCASE,
                field COLLATE NOCASE,
                value
            )
            WHERE dataset_id IS NOT NULL
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conflict_resolutions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                field TEXT NOT NULL,
                selected_value TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                reason TEXT,
                resolved_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS suppression_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                organization_id TEXT NOT NULL DEFAULT 'default',
                entity_type TEXT NOT NULL
                    CHECK(entity_type IN ('company', 'email', 'phone')),
                identifier TEXT NOT NULL,
                normalized_identifier TEXT NOT NULL,
                reason TEXT NOT NULL,
                added_by TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (
                    organization_id,
                    entity_type,
                    normalized_identifier
                )
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS outreach_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                organization_id TEXT NOT NULL DEFAULT 'default',
                entity_type TEXT NOT NULL
                    CHECK(entity_type IN ('company', 'email', 'phone')),
                identifier TEXT NOT NULL,
                normalized_identifier TEXT NOT NULL,
                channel TEXT NOT NULL,
                campaign TEXT,
                outcome TEXT DEFAULT 'contacted',
                contacted_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_suppression_lookup
            ON suppression_records (
                organization_id,
                entity_type,
                normalized_identifier,
                active
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_outreach_lookup
            ON outreach_history (
                organization_id,
                entity_type,
                normalized_identifier
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS datasets (
                id TEXT PRIMARY KEY,
                organization_id TEXT NOT NULL DEFAULT 'default',
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                total_records INTEGER NOT NULL,
                total_columns INTEGER NOT NULL,
                columns_json TEXT NOT NULL,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS dataset_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_id TEXT NOT NULL,
                row_number INTEGER NOT NULL,
                record_json TEXT NOT NULL,
                FOREIGN KEY (dataset_id)
                    REFERENCES datasets(id) ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_records_dataset
            ON dataset_records (dataset_id)
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS website_scan_history (
                id TEXT PRIMARY KEY,
                requested_url TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT NOT NULL,
                scanned_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_website_scan_history_date
            ON website_scan_history (scanned_at)
        """)



def _initialize_postgres():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS evidence_history (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                company TEXT NOT NULL,
                field TEXT NOT NULL,
                value TEXT NOT NULL,
                source TEXT NOT NULL,
                source_type TEXT DEFAULT 'unknown',
                source_url TEXT,
                checked_at TEXT,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                dataset_id TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conflict_resolutions (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                company TEXT NOT NULL,
                field TEXT NOT NULL,
                selected_value TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                reason TEXT,
                resolved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS suppression_records (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                organization_id TEXT NOT NULL DEFAULT 'default',
                entity_type TEXT NOT NULL
                    CHECK(entity_type IN ('company', 'email', 'phone')),
                identifier TEXT NOT NULL,
                normalized_identifier TEXT NOT NULL,
                reason TEXT NOT NULL,
                added_by TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (
                    organization_id,
                    entity_type,
                    normalized_identifier
                )
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS outreach_history (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                organization_id TEXT NOT NULL DEFAULT 'default',
                entity_type TEXT NOT NULL
                    CHECK(entity_type IN ('company', 'email', 'phone')),
                identifier TEXT NOT NULL,
                normalized_identifier TEXT NOT NULL,
                channel TEXT NOT NULL,
                campaign TEXT,
                outcome TEXT DEFAULT 'contacted',
                contacted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS datasets (
                id TEXT PRIMARY KEY,
                organization_id TEXT NOT NULL DEFAULT 'default',
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                total_records INTEGER NOT NULL,
                total_columns INTEGER NOT NULL,
                columns_json TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS dataset_records (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                dataset_id TEXT NOT NULL REFERENCES datasets(id)
                    ON DELETE CASCADE,
                row_number INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_records_dataset
            ON dataset_records (dataset_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_suppression_lookup
            ON suppression_records (
                organization_id,
                entity_type,
                normalized_identifier,
                active
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_outreach_lookup
            ON outreach_history (
                organization_id,
                entity_type,
                normalized_identifier
            )
        """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_evidence_dataset_claim
            ON evidence_history (
                dataset_id,
                (LOWER(company)),
                (LOWER(field)),
                value
            )
            WHERE dataset_id IS NOT NULL
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS website_scan_history (
                id TEXT PRIMARY KEY,
                requested_url TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT NOT NULL,
                scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_website_scan_history_date
            ON website_scan_history (scanned_at)
        """)
