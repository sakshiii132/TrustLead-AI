import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent / "trustlead.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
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
