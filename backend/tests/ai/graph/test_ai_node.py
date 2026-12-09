
import asyncio
from uuid import uuid4

import pytest

from app.ai.graph.nodes import create_ai_investigation_node


def test_ai_node_runs_successfully():
    incident_id = uuid4()

    fake_report = {
        "summary": {"total_entries": 10},
        "pattern_analysis": {"findings": []},
        "correlations": {"groups": []},
        "anomalies": {"anomalies": []}
    }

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

    async def fake_ai_runner(db, received_incident_id, report):
        calls.append((received_incident_id, report))
        return fake_result

    node = create_ai_investigation_node(
        db=None,
        ai_runner=fake_ai_runner
    )

    result = asyncio.run(
        node({
            "incident_id": incident_id,
            "investigation_report": fake_report
        })
    )

    assert result["ai_investigation_result"] == fake_result
    assert calls == [(incident_id, fake_report)]


def test_ai_node_rejects_missing_incident_id():
    calls = []

    async def fake_ai_runner(db, incident_id, report):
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
        asyncio.run(
            node({
                "investigation_report": {}
            })
        )

    assert calls == []


def test_ai_node_rejects_invalid_incident_id():
    calls = []

    async def fake_ai_runner(db, incident_id, report):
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
            node({
                "incident_id": "invalid-uuid",
                "investigation_report": {}
            })
        )

    assert calls == []


def test_ai_node_rejects_missing_investigation_report():
    incident_id = uuid4()

    calls = []

    async def fake_ai_runner(db, received_incident_id, report):
        calls.append(received_incident_id)
        return {}

    node = create_ai_investigation_node(
        db=None,
        ai_runner=fake_ai_runner
    )

    with pytest.raises(
        ValueError,
        match="investigation_report is required"
    ):
        asyncio.run(
            node({
                "incident_id": incident_id
            })
        )

    assert calls == []


def test_ai_node_rejects_non_dictionary_result():
    incident_id = uuid4()

    fake_report = {
        "summary": {"total_entries": 0}
    }

    async def fake_ai_runner(db, received_incident_id, report):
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
            node({
                "incident_id": incident_id,
                "investigation_report": fake_report
            })
        )
