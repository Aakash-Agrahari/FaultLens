from datetime import datetime, timezone
from uuid import uuid4

import pytest
from unittest.mock import MagicMock

from app.ai.tools.tool_registry import ToolRegistry
from app.ai.tools import investigation_tools


@pytest.fixture
def db():
    return MagicMock()


@pytest.fixture
def user_id():
    return uuid4()


@pytest.fixture
def registry(db, user_id):
    tool_registry = ToolRegistry()
    investigation_tools.register_investigation_tools(
        tool_registry,
        db,
        user_id=user_id,
    )
    return tool_registry


def get_function(registry, name):
    return registry.get_tool(name).function


def test_registers_all_investigation_tools(registry):
    expected_tools = {
        "get_incident_details",
        "get_incident_logs",
        "get_log_analysis",
        "get_rule_based_investigation",
        "search_historical_incidents",
        "update_incident_status",
    }

    assert set(registry.get_tool_names()) == expected_tools
    assert registry.count() == 6


def test_all_investigation_tools_have_correct_permissions(registry):
    for name in registry.get_tool_names():
        tool = registry.get_tool(name)

        if name == "update_incident_status":
            assert tool.read_only is False
            assert tool.requires_approval is True
        else:
            assert tool.read_only is True
            assert tool.requires_approval is False


def test_incident_details_returns_serializable_data(
    registry,
    monkeypatch,
):
    incident_id = uuid4()

    monkeypatch.setattr(
        investigation_tools,
        "get_incident_by_id",
        lambda db, parsed_id, user_id: {
            "id": parsed_id,
            "title": "Database failure",
            "created_at": datetime(
                2026, 12, 13, tzinfo=timezone.utc
            ),
        },
    )

    function = get_function(registry, "get_incident_details")
    result = function(str(incident_id))

    assert result["id"] == str(incident_id)
    assert result["title"] == "Database failure"
    assert result["created_at"] == "2026-12-13T00:00:00+00:00"


def test_incident_details_rejects_invalid_uuid(registry):
    function = get_function(registry, "get_incident_details")

    with pytest.raises(ValueError, match="Invalid incident ID"):
        function("invalid-uuid")


def test_incident_details_rejects_missing_incident(
    registry,
    monkeypatch,
):
    monkeypatch.setattr(
        investigation_tools,
        "get_incident_by_id",
        lambda db, incident_id, user_id: None,
    )

    function = get_function(registry, "get_incident_details")

    with pytest.raises(ValueError, match="Incident not found"):
        function(str(uuid4()))


def test_incident_logs_returns_limited_entries(
    registry,
    monkeypatch,
):
    incident_id = uuid4()

    logs = [
        {"line_number": 1, "message": "Application started"},
        {"line_number": 2, "message": "Connection timeout"},
        {"line_number": 3, "message": "Database unavailable"},
    ]

    monkeypatch.setattr(
        investigation_tools,
        "get_incident_logs",
        lambda db, parsed_id: logs,
    )

    function = get_function(registry, "get_incident_logs")
    result = function(str(incident_id), limit=2)

    assert result["incident_id"] == str(incident_id)
    assert result["total_entries"] == 3
    assert result["returned_entries"] == 2
    assert result["truncated"] is True
    assert len(result["logs"]) == 2


def test_incident_logs_returns_all_entries_when_within_limit(
    registry,
    monkeypatch,
):
    logs = [
        {"line_number": 1, "message": "Application started"},
        {"line_number": 2, "message": "Request completed"},
    ]

    monkeypatch.setattr(
        investigation_tools,
        "get_incident_logs",
        lambda db, parsed_id: logs,
    )

    function = get_function(registry, "get_incident_logs")
    result = function(str(uuid4()), limit=10)

    assert result["returned_entries"] == 2
    assert result["truncated"] is False


@pytest.mark.parametrize("limit", [0, 201, -1, True, 1.5])
def test_incident_logs_rejects_invalid_limit(registry, limit):
    function = get_function(registry, "get_incident_logs")

    with pytest.raises(ValueError):
        function(str(uuid4()), limit=limit)


def test_log_analysis_returns_serializable_result(
    registry,
    monkeypatch,
):
    expected = {
        "total_entries": 10,
        "analyzed_entries": 5,
        "findings": [
            {
                "rule_id": "TIMEOUT_DETECTED",
                "occurrences": 2,
            }
        ],
    }

    monkeypatch.setattr(
        investigation_tools,
        "get_log_analysis",
        lambda db, incident_id: expected,
    )

    function = get_function(registry, "get_log_analysis")
    result = function(str(uuid4()))

    assert result == expected


def test_rule_based_investigation_returns_report(
    registry,
    monkeypatch,
):
    expected = {
        "summary": {"total_entries": 10},
        "pattern_analysis": {"findings": []},
        "correlations": {"groups": []},
        "anomalies": {"anomalies": []},
    }

    monkeypatch.setattr(
        investigation_tools,
        "investigate_incident",
        lambda db, incident_id, user_id: expected,
    )

    function = get_function(
        registry,
        "get_rule_based_investigation",
    )

    result = function(str(uuid4()))

    assert result == expected


def test_rule_based_investigation_converts_datetime_and_uuid(
    registry,
    monkeypatch,
):
    incident_id = uuid4()
    generated_at = datetime(
        2026, 12, 13, tzinfo=timezone.utc
    )

    monkeypatch.setattr(
        investigation_tools,
        "investigate_incident",
        lambda db, parsed_id, user_id: {
            "incident_id": parsed_id,
            "generated_at": generated_at,
        },
    )

    function = get_function(
        registry,
        "get_rule_based_investigation",
    )

    result = function(str(incident_id))

    assert result["incident_id"] == str(incident_id)
    assert result["generated_at"] == generated_at.isoformat()


def test_historical_search_returns_serializable_results(
    registry,
    user_id,
    monkeypatch,
):
    incident_id = uuid4()
    created_at = datetime(
        2026, 12, 13, tzinfo=timezone.utc
    )

    historical_incidents = [
        {
            "id": incident_id,
            "title": "Database connection timeout",
            "description": "Database connections were timing out.",
            "severity": "high",
            "status": "resolved",
            "created_at": created_at,
        }
    ]

    captured = {}

    def fake_search(**kwargs):
        captured.update(kwargs)
        return historical_incidents

    monkeypatch.setattr(
        investigation_tools,
        "search_historical_incidents",
        fake_search,
    )

    function = get_function(
        registry,
        "search_historical_incidents",
    )

    result = function(
        query="database",
        severity="high",
        status="resolved",
        limit=5,
    )

    assert result["query"] == "database"
    assert result["total_returned"] == 1
    assert result["incidents"][0]["id"] == str(incident_id)
    assert result["incidents"][0]["created_at"] == created_at.isoformat()
    assert captured["query"] == "database"
    assert captured["severity"] == "high"
    assert captured["status"] == "resolved"
    assert captured["limit"] == 5
    assert captured["user_id"] == user_id


def test_historical_search_supports_excluding_current_incident(
    registry,
    monkeypatch,
):
    current_incident_id = uuid4()
    captured = {}

    def fake_search(**kwargs):
        captured.update(kwargs)
        return []

    monkeypatch.setattr(
        investigation_tools,
        "search_historical_incidents",
        fake_search,
    )

    function = get_function(
        registry,
        "search_historical_incidents",
    )

    result = function(
        query="database",
        exclude_incident_id=str(current_incident_id),
    )

    assert result["total_returned"] == 0
    assert captured["exclude_incident_id"] == current_incident_id


@pytest.mark.parametrize(
    "query",
    ["", "   ", None, 123],
)
def test_historical_search_rejects_invalid_query(
    registry,
    query,
):
    function = get_function(
        registry,
        "search_historical_incidents",
    )

    with pytest.raises(ValueError):
        function(query=query)


@pytest.mark.parametrize(
    "limit",
    [0, 21, -1, True, 1.5],
)
def test_historical_search_rejects_invalid_limit(
    registry,
    limit,
):
    function = get_function(
        registry,
        "search_historical_incidents",
    )

    with pytest.raises(ValueError):
        function(query="database", limit=limit)


def test_historical_search_rejects_invalid_excluded_incident_id(
    registry,
):
    function = get_function(
        registry,
        "search_historical_incidents",
    )

    with pytest.raises(ValueError, match="Invalid incident ID"):
        function(
            query="database",
            exclude_incident_id="invalid-uuid",
        )


def test_historical_search_is_read_only(registry):
    tool = registry.get_tool("search_historical_incidents")

    assert tool.read_only is True
    assert tool.requires_approval is False


def test_update_incident_status_requires_approval(registry):
    tool = registry.get_tool("update_incident_status")

    assert tool.read_only is False
    assert tool.requires_approval is True


def test_update_incident_status_updates_existing_incident(
    registry,
    monkeypatch,
):
    incident_id = uuid4()
    incident = MagicMock()
    incident.status = "investigating"

    monkeypatch.setattr(
        investigation_tools,
        "get_incident_by_id",
        lambda db, parsed_id, user_id: incident,
    )

    def fake_update(db, incident, incident_data):
        incident.status = incident_data.status
        return incident

    monkeypatch.setattr(
        investigation_tools,
        "update_incident",
        fake_update,
    )

    function = get_function(registry, "update_incident_status")
    result = function(str(incident_id), "resolved")

    assert result["success"] is True
    assert result["incident_id"] == str(incident_id)
    assert result["previous_status"] == "investigating"
    assert result["new_status"] == "resolved"


def test_update_incident_status_rejects_invalid_status(registry):
    function = get_function(registry, "update_incident_status")

    with pytest.raises(ValueError, match="Invalid status"):
        function(str(uuid4()), "invalid")


def test_update_incident_status_rejects_missing_incident(
    registry,
    monkeypatch,
):
    monkeypatch.setattr(
        investigation_tools,
        "get_incident_by_id",
        lambda db, parsed_id, user_id: None,
    )

    function = get_function(registry, "update_incident_status")

    with pytest.raises(ValueError, match="Incident not found"):
        function(str(uuid4()), "resolved")


def test_update_incident_status_handles_unchanged_status(
    registry,
    monkeypatch,
):
    incident = MagicMock()
    incident.status = "resolved"

    monkeypatch.setattr(
        investigation_tools,
        "get_incident_by_id",
        lambda db, parsed_id, user_id: incident,
    )

    update_called = False

    def fake_update(*args, **kwargs):
        nonlocal update_called
        update_called = True

    monkeypatch.setattr(
        investigation_tools,
        "update_incident",
        fake_update,
    )

    function = get_function(registry, "update_incident_status")
    result = function(str(uuid4()), "resolved")

    assert result["success"] is True
    assert result["previous_status"] == "resolved"
    assert result["new_status"] == "resolved"
    assert update_called is False
