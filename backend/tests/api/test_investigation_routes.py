from uuid import uuid4

from app.api.routes import investigation as investigation_routes


def create_fake_ai_result(incident_id):
    return {
        "investigation_id": str(uuid4()),
        "incident_id": str(incident_id),
        "status": "completed",
        "analysis": {
            "likely_root_cause": "Database connection timeout",
            "confidence": 0.92,
            "explanation": "The database became unavailable.",
            "supporting_evidence": [
                "Database connection timeout detected."
            ],
            "alternative_causes": [
                "Network connectivity issue"
            ],
            "recommended_actions": [
                "Check database availability."
            ],
            "missing_information": []
        },
        "generation": {
            "provider": "groq",
            "model": "test-model",
            "usage": {},
            "finish_reason": "stop"
        },
        "model_discovery": {
            "total_discovered": 1,
            "provider_discovery_failures": []
        }
    }

def prepare_fake_incident(fake_db):
    from datetime import datetime, timezone

    fake_db.incident.description = "Test incident description"
    fake_db.incident.severity = "high"
    fake_db.incident.status = "open"
    fake_db.incident.created_at = datetime.now(timezone.utc)

def test_ai_investigation_endpoint_returns_success(
    client, fake_db, monkeypatch
):
    incident_id = uuid4()
    prepare_fake_incident(fake_db)
    fake_result = create_fake_ai_result(incident_id)

    monkeypatch.setattr(
        investigation_routes,
        "investigate_incident",
        lambda db, incident_id: {}
    )

    async def fake_run_investigation(db, incident_id):
        return {
            "incident_id": incident_id,
            "status": "completed",
            "investigation_report": {},
            "ai_investigation_result": fake_result,
            "result": {}
        }

    monkeypatch.setattr(
        investigation_routes,
        "run_investigation",
        fake_run_investigation
    )

    response = client.post(
        f"/api/v1/incidents/{incident_id}/ai-investigation"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_ai_investigation_endpoint_handles_missing_result(
    client, monkeypatch
):
    incident_id = uuid4()
    prepare_fake_incident(fake_db)

    # Prevent the deterministic investigation from querying the fake DB.
    monkeypatch.setattr(
        investigation_routes,
        "investigate_incident",
        lambda db, incident_id: {}
    )

    async def fake_run_investigation(db, incident_id):
        return {
            "incident_id": incident_id,
            "status": "completed",
            "investigation_report": {},
            "ai_investigation_result": None,
            "result": {}
        }

    monkeypatch.setattr(
        investigation_routes,
        "run_investigation",
        fake_run_investigation
    )

    response = client.post(
        f"/api/v1/incidents/{incident_id}/ai-investigation"
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "AI investigation did not produce a result."
    )


def test_investigation_history_endpoint(client):
    incident_id = uuid4()

    response = client.get(
        f"/api/v1/incidents/{incident_id}/ai-investigations"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident_id"] == str(incident_id)
    assert data["total"] == 0
    assert data["investigations"] == []


def test_investigation_history_returns_404_for_missing_incident(
    client, fake_db
):
    incident_id = uuid4()
    fake_db.incident = None

    response = client.get(
        f"/api/v1/incidents/{incident_id}/ai-investigations"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"