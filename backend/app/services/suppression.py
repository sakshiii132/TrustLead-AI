from app.database.db import get_connection, is_postgres


class SuppressedContactError(Exception):
    """Raised when outreach targets a suppressed identifier."""



def normalize_identifier(entity_type: str, identifier: str) -> str:
    """Normalize identifiers before storing or comparing them."""

    value = identifier.strip()

    if not value:
        raise ValueError("Identifier cannot be empty.")

    if entity_type == "email":
        return value.casefold()

    if entity_type == "company":
        return " ".join(value.casefold().split())

    if entity_type == "phone":
        normalized = "".join(
            character for character in value
            if character.isdigit()
        )

        if not normalized:
            raise ValueError("Phone number must contain digits.")

        return normalized

    raise ValueError("Entity type must be company, email or phone.")


def add_suppression_record(
    entity_type: str,
    identifier: str,
    reason: str,
    added_by: str,
    organization_id: str = "default"
):
    """Add a company or contact to an organization's suppression list."""

    normalized = normalize_identifier(entity_type, identifier)

    if not reason.strip():
        raise ValueError("Suppression reason cannot be empty.")

    if not added_by.strip():
        raise ValueError("Added-by field cannot be empty.")

    with get_connection() as connection:
        if is_postgres():
            record = connection.execute(
                """
                INSERT INTO suppression_records (
                    organization_id,
                    entity_type,
                    identifier,
                    normalized_identifier,
                    reason,
                    added_by
                )
                VALUES (?, ?, ?, ?, ?, ?)
                RETURNING *
                """,
                (
                    organization_id,
                    entity_type,
                    identifier.strip(),
                    normalized,
                    reason.strip(),
                    added_by.strip()
                )
            ).fetchone()
        else:
            cursor = connection.execute(
                """
                INSERT INTO suppression_records (
                    organization_id,
                    entity_type,
                    identifier,
                    normalized_identifier,
                    reason,
                    added_by
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    organization_id,
                    entity_type,
                    identifier.strip(),
                    normalized,
                    reason.strip(),
                    added_by.strip()
                )
            )

            record = connection.execute(
                """
                SELECT * FROM suppression_records
                WHERE id = ?
                """,
                (cursor.lastrowid,)
            ).fetchone()

        return dict(record)



def get_suppression_records(
    organization_id: str = "default",
    entity_type: str = None,
    active: bool = None
):
    """Retrieve suppression records for an organization."""

    query = """
        SELECT * FROM suppression_records
        WHERE organization_id = ?
    """
    parameters = [organization_id]

    if entity_type:
        if entity_type not in ("company", "email", "phone"):
            raise ValueError("Entity type must be company, email or phone.")
        query += " AND entity_type = ?"
        parameters.append(entity_type)

    if active is not None:
        query += " AND active = ?"
        parameters.append(1 if active else 0)

    query += " ORDER BY created_at DESC, id DESC"

    with get_connection() as connection:
        records = connection.execute(query, parameters).fetchall()

    return [dict(record) for record in records]


def deactivate_suppression_record(
    record_id: int,
    organization_id: str = "default"
):
    """Deactivate a suppression record without deleting its history."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE suppression_records
            SET active = 0
            WHERE id = ?
              AND organization_id = ?
              AND active = 1
            """,
            (record_id, organization_id)
        )

        if cursor.rowcount == 0:
            return None

        record = connection.execute(
            """
            SELECT * FROM suppression_records
            WHERE id = ? AND organization_id = ?
            """,
            (record_id, organization_id)
        ).fetchone()

    return dict(record)

def check_suppression(
    entity_type: str,
    identifier: str,
    organization_id: str = "default"
):
    """Check whether an identifier is actively suppressed."""

    normalized = normalize_identifier(entity_type, identifier)

    with get_connection() as connection:
        record = connection.execute(
            """
            SELECT * FROM suppression_records
            WHERE organization_id = ?
              AND entity_type = ?
              AND normalized_identifier = ?
              AND active = 1
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (organization_id, entity_type, normalized)
        ).fetchone()

    return {
        "is_suppressed": record is not None,
        "reason": record["reason"] if record else None,
        "record": dict(record) if record else None
    }


def record_outreach(
    entity_type: str,
    identifier: str,
    channel: str,
    campaign: str = None,
    outcome: str = "contacted",
    organization_id: str = "default"
):
    """Record outreach only when the identifier is not suppressed."""

    normalized = normalize_identifier(entity_type, identifier)

    if not channel.strip():
        raise ValueError("Outreach channel cannot be empty.")

    suppression = check_suppression(
        entity_type,
        identifier,
        organization_id
    )

    if suppression["is_suppressed"]:
        raise SuppressedContactError(
            suppression["reason"] or "This contact is suppressed."
        )

    with get_connection() as connection:
        if is_postgres():
            record = connection.execute(
                """
                INSERT INTO outreach_history (
                    organization_id,
                    entity_type,
                    identifier,
                    normalized_identifier,
                    channel,
                    campaign,
                    outcome
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                RETURNING *
                """,
                (
                    organization_id,
                    entity_type,
                    identifier.strip(),
                    normalized,
                    channel.strip().casefold(),
                    campaign.strip() if campaign else None,
                    outcome.strip()
                )
            ).fetchone()
        else:
            cursor = connection.execute(
                """
                INSERT INTO outreach_history (
                    organization_id,
                    entity_type,
                    identifier,
                    normalized_identifier,
                    channel,
                    campaign,
                    outcome
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    organization_id,
                    entity_type,
                    identifier.strip(),
                    normalized,
                    channel.strip().casefold(),
                    campaign.strip() if campaign else None,
                    outcome.strip()
                )
            )

            record = connection.execute(
                "SELECT * FROM outreach_history WHERE id = ?",
                (cursor.lastrowid,)
            ).fetchone()

        return dict(record)


def check_previous_outreach(
    entity_type: str,
    identifier: str,
    organization_id: str = "default"
):
    """Find previous outreach events for an identifier."""

    normalized = normalize_identifier(entity_type, identifier)

    with get_connection() as connection:
        records = connection.execute(
            """
            SELECT * FROM outreach_history
            WHERE organization_id = ?
              AND entity_type = ?
              AND normalized_identifier = ?
            ORDER BY contacted_at DESC
            """,
            (organization_id, entity_type, normalized)
        ).fetchall()

    return {
        "previously_contacted": len(records) > 0,
        "total_outreach_attempts": len(records),
        "history": [dict(record) for record in records]
    }
