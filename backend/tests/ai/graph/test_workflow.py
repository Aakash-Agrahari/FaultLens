from uuid import uuid4

import pytest

from app.ai.graph.workflow import build_investigation_graph


def test_graph_runs_rule_based_investigation():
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

    calls = []

    def fake_investigation_runner(db, received_incident_id):
        calls.append(received_incident_id)
        return fake_report

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner
    )

    result = graph.invoke({
        "incident_id": incident_id
    })

    assert result["status"] == "completed"

    assert result["result"]["incident_id"] == str(
        incident_id
    )

    assert result["result"]["investigation"] == fake_report

    assert calls == [incident_id]


def test_graph_rejects_missing_incident_id():
    calls = []

    def fake_investigation_runner(db, incident_id):
        calls.append(incident_id)
        return {}

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner
    )

    with pytest.raises(ValueError, match="incident_id is required"):
        graph.invoke({})

    assert calls == []


def test_graph_rejects_invalid_incident_id():
    calls = []

    def fake_investigation_runner(db, incident_id):
        calls.append(incident_id)
        return {}

    graph = build_investigation_graph(
        db=None,
        investigation_runner=fake_investigation_runner
    )

    with pytest.raises(ValueError, match="Invalid incident_id"):
        graph.invoke({
            "incident_id": "not-a-valid-uuid"
        })

    assert calls == []


def test_graph_propagates_investigation_errors():
    incident_id = uuid4()

    def failing_runner(db, received_incident_id):
        raise RuntimeError("Simulated investigation failure")

    graph = build_investigation_graph(
        db=None,
        investigation_runner=failing_runner
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated investigation failure"
    ):
        graph.invoke({
            "incident_id": incident_id
        })
