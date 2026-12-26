from uuid import uuid4
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.main import app
from app.api.dependencies import get_current_user, get_owned_incident
from app.api.routes import investigation as investigation_routes


@pytest.fixture
def authenticated_client(client, fake_db):
    test_user = SimpleNamespace(id=uuid4())

    def override_current_user():
        return test_user

    def override_owned_incident():
        if fake_db.incident is None:
            raise HTTPException(
                status_code=404,
                detail="Incident not found",
            )
        return fake_db.incident

    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[get_owned_incident] = override_owned_incident

    yield client

    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_owned_incident, None)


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


def mock_ai_endpoint_dependencies(monkeypatch, fake_result):
    """
    Mock external dependencies used by the AI investigation endpoint.
    No database investigation, model discovery, or LLM API calls.
    """

    monkeypatch.setattr(
        investigation_routes,
        "investigate_incident",
        lambda db, incident_id, user_id: {}
    )

    monkeypatch.setattr(
        investigation_routes,
        "prepare_ai_investigation",
        lambda db, incident_id, user_id, investigation_report=None: {
            "system_prompt": "Test system prompt",
            "user_prompt": "Test user prompt"
        }
    )

    async def fake_create_tool_loop(user_id):
        return object()

    monkeypatch.setattr(
        investigation_routes,
        "create_investigation_tool_loop",
        fake_create_tool_loop
    )

    async def fake_run_investigation(**kwargs):
        return {
            "incident_id": kwargs["incident_id"],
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


def test_ai_investigation_endpoint_returns_success(
    authenticated_client, monkeypatch
):
    incident_id = uuid4()
    fake_result = create_fake_ai_result(incident_id)

    mock_ai_endpoint_dependencies(
        monkeypatch,
        fake_result
    )

    response = authenticated_client.post(
        f"/api/v1/incidents/{incident_id}/ai-investigation"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident_id"] == str(incident_id)
    assert data["status"] == "completed"
    assert data["analysis"]["likely_root_cause"] == (
        "Database connection timeout"
    )


def test_ai_investigation_endpoint_handles_missing_result(
    authenticated_client, monkeypatch
):
    incident_id = uuid4()

    mock_ai_endpoint_dependencies(
        monkeypatch,
        None
    )

    response = authenticated_client.post(
        f"/api/v1/incidents/{incident_id}/ai-investigation"
    )

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "AI investigation did not produce a result."
    )


def test_investigation_history_endpoint(authenticated_client):
    incident_id = uuid4()

    response = authenticated_client.get(
        f"/api/v1/incidents/{incident_id}/ai-investigations"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident_id"] == str(incident_id)
    assert data["total"] == 0
    assert data["investigations"] == []


def test_investigation_history_returns_404_for_missing_incident(
    authenticated_client, fake_db
):
    incident_id = uuid4()

    fake_db.incident = None

    response = authenticated_client.get(
        f"/api/v1/incidents/{incident_id}/ai-investigations"
    )

    assert response.status_code == 404

    assert response.json()["detail"] == "Incident not found"