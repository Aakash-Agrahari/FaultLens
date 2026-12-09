from uuid import uuid4

import pytest

from app.api.routes import investigation as investigation_routes


def create_fake_ai_result(incident_id):
    return {
        "investigation_id": "test-investigation-123",
        "incident_id": str(incident_id),
        "status": "completed",
        "analysis": {
            "likely_root_cause": "Database connection timeout",
            "confidence": 0.95,
            "explanation": "Database connections timed out during the incident.",
            "supporting_evidence": [
                "Connection timeout detected in application logs."
            ],
            "alternative_causes": [
                "Temporary network interruption"
            ],
            "recommended_actions": [
                "Check database connection pool settings."
            ],
            "missing_information": []
        },
        "generation": {
            "provider": "mock-provider",
            "model": "mock-model",
            "usage": {
                "input_tokens": 100,
                "output_tokens": 50
            },
            "finish_reason": "stop"
        },
        "model_discovery": {
            "total_discovered": 5,
            "provider_discovery_failures": []
        }
    }


def test_ai_investigation_endpoint_returns_success(
    client,
    monkeypatch
):
    incident_id = uuid4()
    fake_result = create_fake_ai_result(incident_id)

    async def fake_run_investigation(db, received_incident_id):
        assert received_incident_id == incident_id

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

    data = response.json()

    assert data["incident_id"] == str(incident_id)
    assert data["status"] == "completed"
    assert data["analysis"]["likely_root_cause"] == (
        "Database connection timeout"
    )
    assert data["generation"]["provider"] == "mock-provider"


def test_ai_investigation_endpoint_handles_missing_result(
    client,
    monkeypatch
):
    incident_id = uuid4()

    async def fake_run_investigation(db, received_incident_id):
        return {
            "incident_id": received_incident_id,
            "status": "completed",
            "investigation_report": {},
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


def test_rule_based_investigation_endpoint(
    client,
    monkeypatch
):
    incident_id = uuid4()

    fake_report = {
        "summary": {
            "total_entries": 10
        },
        "pattern_analysis": {
            "findings": []
        },
        "correlations": {
            "groups": []
        },
        "anomalies": {
            "anomalies": []
        }
    }

    def fake_investigate_incident(db, received_incident_id):
        assert received_incident_id == incident_id
        return fake_report

    monkeypatch.setattr(
        investigation_routes,
        "investigate_incident",
        fake_investigate_incident
    )

    response = client.get(
        f"/api/v1/incidents/{incident_id}/investigation"
    )

    assert response.status_code == 200
    assert response.json() == fake_report


def test_investigation_history_endpoint(
    client
):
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
    client,
    fake_db
):
    incident_id = uuid4()

    fake_db.incident = None

    response = client.get(
        f"/api/v1/incidents/{incident_id}/ai-investigations"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"
