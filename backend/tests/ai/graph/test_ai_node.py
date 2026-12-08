
import asyncio

from uuid import uuid4

import pytest

from app.ai.graph.nodes import create_ai_investigation_node


def test_ai_node_runs_successfully():
    incident_id = uuid4()

    fake_result = {
        "investigation_id": "test-investigation-123",
        "incident_id": str(incident_id),
        "status": "completed",
        "analysis": {
            "likely_root_cause": "Database connection timeout",
            "confidence": 0.95
        }
    }

    calls = []

    async def fake_ai_runner(db, received_incident_id):
        calls.append(received_incident_id)
        return fake_result

    node = create_ai_investigation_node(
        db=None,
        ai_runner=fake_ai_runner
    )

    result = asyncio.run(
        node({"incident_id": incident_id})
    )

    assert result["ai_investigation_result"] == fake_result
    assert calls == [incident_id]


def test_ai_node_rejects_missing_incident_id():
    calls = []

    async def fake_ai_runner(db, incident_id):
        calls.append(incident_id)
        return {}

    node = create_ai_investigation_node(
        db=None,
        ai_runner=fake_ai_runner
    )

    with pytest.raises(
        ValueError,
        match="incident_id is required"
    ):
        asyncio.run(node({}))

    assert calls == []


def test_ai_node_rejects_invalid_incident_id():
    calls = []

    async def fake_ai_runner(db, incident_id):
        calls.append(incident_id)
        return {}

    node = create_ai_investigation_node(
        db=None,
        ai_runner=fake_ai_runner
    )

    with pytest.raises(
        ValueError,
        match="incident_id must be a UUID"
    ):
        asyncio.run(
            node({"incident_id": "invalid-uuid"})
        )

    assert calls == []


def test_ai_node_rejects_non_dictionary_result():
    incident_id = uuid4()

    async def fake_ai_runner(db, received_incident_id):
        return "invalid result"

    node = create_ai_investigation_node(
        db=None,
        ai_runner=fake_ai_runner
    )

    with pytest.raises(
        ValueError,
        match="AI investigation must return a dictionary"
    ):
        asyncio.run(
            node({"incident_id": incident_id})
        )
