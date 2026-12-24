
from fastapi.testclient import TestClient
from app.main import app
from app.database.db import get_connection

client = TestClient(app)


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["application"] == "TRUSTLEAD AI"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_upload_csv():
    csv_content = (
        "company,industry,location,employees,revenue,email\n"
        "AlphaTech,SaaS,Mumbai,120,5000000,contact@example.com\n"
    )

    response = client.post(
        "/api/upload",
        files={"file": ("test.csv", csv_content, "text/csv")}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_invalid_upload():
    response = client.post(
        "/api/upload",
        files={"file": ("test.txt", "invalid content", "text/plain")}
    )

    assert response.status_code == 400

def test_data_analysis():
    csv_content = (
        "company,industry,location,employees,revenue,email\n"
        "AlphaTech,SaaS,Mumbai,120,5000000,contact@example.com\n"
    )

    response = client.post(
        "/api/analyze",
        files={"file": ("test.csv", csv_content, "text/csv")}
    )

    assert response.status_code == 200


def test_privacy_analysis():
    csv_content = (
        "company,email\n"
        "AlphaTech,contact@example.com\n"
    )

    response = client.post(
        "/api/privacy/analyze",
        files={"file": ("test.csv", csv_content, "text/csv")}
    )

    assert response.status_code == 200
    assert response.json()["report"]["potential_emails_detected"] == 1


def test_lead_scoring():
    csv_content = (
        "company,industry,location,employees,revenue,email\n"
        "AlphaTech,SaaS,Mumbai,120,5000000,contact@example.com\n"
    )

    response = client.post(
        "/api/scoring/analyze",
        files={"file": ("test.csv", csv_content, "text/csv")}
    )

    assert response.status_code == 200
    assert response.json()["report"]["high_priority"] == 1

def test_evidence_json_export():
    response = client.get("/api/evidence/export/json")

    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]

    data = response.json()

    assert data["application"] == "TRUSTLEAD AI"
    assert "exported_at" in data
    assert "evidence" in data
    assert "analysis" in data
    assert "conflict_resolutions" in data
    assert "total_claim_groups" in data


def test_evidence_csv_export():
    response = client.get("/api/evidence/export/csv")

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]

    for column in [
        "Company",
        "Field",
        "Normalized Value",
        "Source Reliability",
        "Freshness",
        "Evidence Status",
        "Evidence Strength Score",
        "Reviewer"
    ]:
        assert column in response.text, f"Missing column: {column}"


def test_suppression_workflow():
    from app.database.db import get_connection

    organization = "pytest_suppression_org"

    try:
        # Add a suppressed email.
        response = client.post(
            "/api/suppression/add",
            json={
                "entity_type": "email",
                "identifier": "blocked@example.com",
                "reason": "User requested no further contact",
                "added_by": "Test Admin",
                "organization_id": organization
            }
        )

        assert response.status_code == 200

        # Verify suppression detection.
        response = client.post(
            "/api/suppression/check",
            json={
                "entity_type": "email",
                "identifier": "BLOCKED@EXAMPLE.COM",
                "organization_id": organization
            }
        )

        assert response.status_code == 200
        assert response.json()["is_suppressed"] is True

        # Verify organization isolation.
        response = client.post(
            "/api/suppression/check",
            json={
                "entity_type": "email",
                "identifier": "blocked@example.com",
                "organization_id": "another_pytest_org"
            }
        )

        assert response.status_code == 200
        assert response.json()["is_suppressed"] is False

        # Reject duplicate suppression.
        response = client.post(
            "/api/suppression/add",
            json={
                "entity_type": "email",
                "identifier": "blocked@example.com",
                "reason": "Duplicate test",
                "added_by": "Test Admin",
                "organization_id": organization
            }
        )

        assert response.status_code == 409

        # Verify suppressed contacts cannot receive outreach.
        blocked_response = client.post(
            "/api/suppression/outreach",
            json={
                "entity_type": "email",
                "identifier": "blocked@example.com",
                "channel": "email",
                "campaign": "Blocked Campaign",
                "organization_id": organization
            }
        )

        assert blocked_response.status_code == 409
        assert "User requested no further contact" in blocked_response.json()["detail"]

        # Verify blocked outreach was not recorded.
        with get_connection() as connection:
            blocked_count = connection.execute(
                """
                SELECT COUNT(*) FROM outreach_history
                WHERE organization_id = ?
                  AND entity_type = 'email'
                  AND normalized_identifier = ?
                """,
                (organization, "blocked@example.com")
            ).fetchone()[0]

        assert blocked_count == 0

        # Record outreach.
        response = client.post(
            "/api/suppression/outreach",
            json={
                "entity_type": "company",
                "identifier": "Example Test Company",
                "channel": "email",
                "campaign": "Test Campaign",
                "organization_id": organization
            }
        )

        assert response.status_code == 200

        # Verify previous outreach detection.
        response = client.post(
            "/api/suppression/outreach/check",
            json={
                "entity_type": "company",
                "identifier": "Example Test Company",
                "organization_id": organization
            }
        )

        assert response.status_code == 200
        assert response.json()["previously_contacted"] is True
        assert response.json()["total_outreach_attempts"] == 1

    finally:
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM suppression_records WHERE organization_id = ?",
                (organization,)
            )
            connection.execute(
                "DELETE FROM outreach_history WHERE organization_id = ?",
                (organization,)
            )



def test_dataset_evidence_analysis_is_idempotent():
    csv_content = (
        "company,industry,location\n"
        "RepeatTestCompany,SaaS,Mumbai\n"
    )

    upload_response = client.post(
        "/api/upload",
        files={"file": ("repeat_test.csv", csv_content, "text/csv")}
    )

    assert upload_response.status_code == 200
    dataset_id = upload_response.json()["dataset_id"]

    endpoint = f"/api/evidence/dataset/{dataset_id}/analyze"

    first_response = client.post(endpoint)
    assert first_response.status_code == 200
    assert first_response.json()["evidence_claims"] == 2

    with get_connection() as connection:
        first_count = connection.execute(
            "SELECT COUNT(*) FROM evidence_history WHERE dataset_id = ?",
            (dataset_id,)
        ).fetchone()[0]

    second_response = client.post(endpoint)
    assert second_response.status_code == 200

    with get_connection() as connection:
        second_count = connection.execute(
            "SELECT COUNT(*) FROM evidence_history WHERE dataset_id = ?",
            (dataset_id,)
        ).fetchone()[0]

    assert first_count == 2
    assert second_count == first_count


def test_suppression_management_lifecycle():
    organization = "test_suppression_management"
    identifier = "lifecycle@example.com"

    try:
        # 1. Create a suppression record.
        add_response = client.post(
            "/api/suppression/add",
            json={
                "entity_type": "email",
                "identifier": identifier,
                "reason": "Automated lifecycle test",
                "added_by": "Pytest",
                "organization_id": organization
            }
        )

        assert add_response.status_code == 200
        record_id = add_response.json()["record"]["id"]

        # 2. Confirm the record appears in the active list.
        active_response = client.get(
            "/api/suppression/records",
            params={"organization_id": organization, "active": "true"}
        )

        assert active_response.status_code == 200
        assert active_response.json()["total_records"] == 1
        assert active_response.json()["records"][0]["active"] == 1

        # 3. Deactivate the record.
        deactivate_response = client.patch(
            f"/api/suppression/records/{record_id}/deactivate",
            params={"organization_id": organization}
        )

        assert deactivate_response.status_code == 200
        assert deactivate_response.json()["record"]["active"] == 0

        # 4. Confirm the record remains in inactive history.
        inactive_response = client.get(
            "/api/suppression/records",
            params={"organization_id": organization, "active": "false"}
        )

        assert inactive_response.status_code == 200
        assert inactive_response.json()["total_records"] == 1
        assert inactive_response.json()["records"][0]["id"] == record_id

        # 5. Confirm inactive records no longer block outreach.
        check_response = client.post(
            "/api/suppression/check",
            json={
                "entity_type": "email",
                "identifier": identifier,
                "organization_id": organization
            }
        )

        assert check_response.status_code == 200
        assert check_response.json()["is_suppressed"] is False

        outreach_response = client.post(
            "/api/suppression/outreach",
            json={
                "entity_type": "email",
                "identifier": identifier,
                "channel": "email",
                "campaign": "Lifecycle Test",
                "organization_id": organization
            }
        )

        assert outreach_response.status_code == 200

    finally:
        # Remove only this test organization's data.
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM suppression_records WHERE organization_id = ?",
                (organization,)
            )
            connection.execute(
                "DELETE FROM outreach_history WHERE organization_id = ?",
                (organization,)
            )
