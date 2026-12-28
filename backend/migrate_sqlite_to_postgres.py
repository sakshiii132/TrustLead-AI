import argparse
import sqlite3
from pathlib import Path

import psycopg

SOURCE = Path(__file__).resolve().parent / "app" / "database" / "trustlead.db"

TABLES = {
    "datasets": [
        "id", "organization_id", "filename", "file_type",
        "total_records", "total_columns", "columns_json", "uploaded_at"
    ],
    "dataset_records": [
        "id", "dataset_id", "row_number", "record_json"
    ],
    "evidence_history": [
        "id", "company", "field", "value", "source", "source_url",
        "checked_at", "recorded_at", "source_type", "dataset_id"
    ],
    "conflict_resolutions": [
        "id", "company", "field", "selected_value", "reviewer",
        "reason", "resolved_at"
    ],
    "suppression_records": [
        "id", "organization_id", "entity_type", "identifier",
        "normalized_identifier", "reason", "added_by", "active", "created_at"
    ],
    "outreach_history": [
        "id", "organization_id", "entity_type", "identifier",
        "normalized_identifier", "channel", "campaign", "outcome", "contacted_at"
    ],
}

TIMESTAMP_COLUMNS = {
    "datasets": {"uploaded_at"},
    "evidence_history": {"recorded_at"},
    "conflict_resolutions": {"resolved_at"},
    "suppression_records": {"created_at"},
    "outreach_history": {"contacted_at"},
}



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write records to Neon. Without this flag, only inspect."
    )
    args = parser.parse_args()

    if not SOURCE.exists():
        raise SystemExit(f"SQLite database not found: {SOURCE}")

    source = sqlite3.connect(
        f"{SOURCE.resolve().as_uri()}?mode=ro", uri=True
    )
    source.row_factory = sqlite3.Row

    rows = {}
    print("SOURCE: SQLite (read-only)")
    for table, columns in TABLES.items():
        rows[table] = source.execute(
            f'SELECT {", ".join(columns)} FROM "{table}"'
        ).fetchall()
        print(f"{table}: {len(rows[table])} records")

    total = sum(len(value) for value in rows.values())
    print(f"TOTAL: {total} records")

    if not args.apply:
        print("DRY RUN ONLY. No data was written.")
        print("Review the counts before running with --apply.")
        source.close()
        return

    import os
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise SystemExit("DATABASE_URL is not configured. No data written.")

    from app.database.db import initialize_database
    initialize_database()

    with psycopg.connect(database_url) as target:
        with target.cursor() as cursor:
            for table in TABLES:
                cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
                count = cursor.fetchone()[0]
                if count != 0:
                    raise SystemExit(
                        f"Target table {table} is not empty ({count} rows). "
                        "Migration stopped without inserting records."
                    )

            for table, columns in TABLES.items():
                placeholders = []
                for column in columns:
                    if column in TIMESTAMP_COLUMNS.get(table, set()):
                        placeholders.append("%s::timestamp")
                    else:
                        placeholders.append("%s")

                sql = (
                    f'INSERT INTO "{table}" '
                    f'({", ".join(columns)}) '
                    f'VALUES ({", ".join(placeholders)})'
                )

                values = [tuple(row[column] for column in columns)
                          for row in rows[table]]

                if values:
                    cursor.executemany(sql, values)

                print(f"Migrated {table}: {len(values)} records")

            for table in TABLES:
                if table == "datasets":
                    continue

                sequence_row = source.execute(
                    "SELECT seq FROM sqlite_sequence WHERE name = ?",
                    (table,)
                ).fetchone()

                sequence_value = sequence_row["seq"] if sequence_row else 0

                cursor.execute(
                    "SELECT setval(pg_get_serial_sequence(%s, 'id'), %s, %s)",
                    (table, sequence_value, sequence_value > 0)
                )

        target.commit()

    source.close()
    print(f"SUCCESS: Migrated {total} records to Neon.")


if __name__ == "__main__":
    main()
