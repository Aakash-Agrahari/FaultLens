
import asyncio
from uuid import uuid4

import pytest

from app.ai.graph.workflow import build_investigation_graph


def create_fake_report():
    return {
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


def create_fake_ai_result(incident_id):
    return {
        "investigation_id": "test-investigation-123",
        "incident_id": str(incident_id),
        "status": "completed",
        "analysis": {
            "likely_root_cause": "Database connection timeout",
            "confidence": 0.95
        }
    }


def test_graph_runs_complete_investigation():
    incident_id = uuid4()

    fake_report = create_fake_report()
    fake_ai_result = create_fake_ai_result(incident_id)

    rule_calls = []
    ai_calls = []

    def fake_investigation_runner(db, received_incident_id):
        rule_calls.append(received_incident_id)
        return fake_report

    async def fake_ai_runner(db, received_incident_id, report):
        ai_calls.append((received_incident_id, report))
        return fake_ai_result

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner,
        ai_runner=fake_ai_runner,
    )

    result = asyncio.run(
        graph.ainvoke({
            "incident_id": incident_id
        })
    )

    assert result["status"] == "completed"

    assert result["result"]["incident_id"] == str(incident_id)

    assert result["result"]["investigation"] == fake_report

    assert (
        result["result"]["ai_investigation"]
        == fake_ai_result
    )

    # Rule-based investigation must run exactly once.
    assert rule_calls == [incident_id]

    # The same rule-based report must reach the AI node.
    assert ai_calls == [(incident_id, fake_report)]


def test_graph_rejects_missing_incident_id():
    calls = []

    def fake_investigation_runner(db, incident_id):
        calls.append(incident_id)
        return {}

    async def fake_ai_runner(db, incident_id, report):
        return {}

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner,
        ai_runner=fake_ai_runner,
    )

    with pytest.raises(
        ValueError,
        match="incident_id is required"
    ):
        asyncio.run(graph.ainvoke({}))

    assert calls == []


def test_graph_rejects_invalid_incident_id():
    calls = []

    def fake_investigation_runner(db, incident_id):
        calls.append(incident_id)
        return {}

    async def fake_ai_runner(db, incident_id, report):
        return {}

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner,
        ai_runner=fake_ai_runner,
    )

    with pytest.raises(
        ValueError,
        match="Invalid incident_id"
    ):
        asyncio.run(
            graph.ainvoke({
                "incident_id": "not-a-valid-uuid"
            })
        )

    assert calls == []


def test_graph_propagates_rule_based_investigation_errors():
    incident_id = uuid4()

    def failing_runner(db, received_incident_id):
        raise RuntimeError("Simulated investigation failure")

    async def fake_ai_runner(db, received_incident_id, report):
        return {}

    graph = build_investigation_graph(
        db=None,
        investigation_runner=failing_runner,
        ai_runner=fake_ai_runner,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated investigation failure"
    ):
        asyncio.run(
            graph.ainvoke({
                "incident_id": incident_id
            })
        )


def test_graph_propagates_ai_investigation_errors():
    incident_id = uuid4()

    fake_report = create_fake_report()

    def fake_investigation_runner(db, received_incident_id):
        return fake_report

    async def failing_ai_runner(db, received_incident_id, report):
        raise RuntimeError("Simulated AI investigation failure")

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner,
        ai_runner=failing_ai_runner,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated AI investigation failure"
    ):
        asyncio.run(
            graph.ainvoke({
                "incident_id": incident_id
            })
        )
