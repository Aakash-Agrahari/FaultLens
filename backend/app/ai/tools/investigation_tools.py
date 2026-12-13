from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.tools.tool_registry import ToolRegistry
from app.services.incident_service import get_incident_by_id
from app.services.log_service import (
    get_incident_logs,
    get_log_analysis,
)
from app.services.investigation_service import investigate_incident


MAX_LOG_LIMIT = 200


def _parse_incident_id(incident_id: str) -> UUID:
    try:
        return UUID(str(incident_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError(
            "Invalid incident ID. A valid UUID is required."
        )


def _to_json(value: Any) -> Any:
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, UUID):
        return str(value)

    if isinstance(value, dict):
        return {
            str(key): _to_json(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_to_json(item) for item in value]

    if hasattr(value, "__table__"):
        return {
            column.name: _to_json(
                getattr(value, column.name)
            )
            for column in value.__table__.columns
        }

    raise TypeError(
        f"Unsupported value for JSON serialization: "
        f"{type(value).__name__}"
    )


def register_investigation_tools(
    registry: ToolRegistry,
    db: Session,
) -> ToolRegistry:
    """Register read-only incident investigation tools."""

    def get_incident_details(
        incident_id: str,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        incident = get_incident_by_id(db, parsed_id)

        if incident is None:
            raise ValueError("Incident not found.")

        return _to_json(incident)

    # Different name prevents collision with the imported service.
    def fetch_incident_logs_tool(
        incident_id: str,
        limit: int = 100,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Limit must be an integer.")

        if limit < 1 or limit > MAX_LOG_LIMIT:
            raise ValueError(
                f"Limit must be between 1 and {MAX_LOG_LIMIT}."
            )

        # Module-level service function; remains monkeypatchable in tests.
        logs = get_incident_logs(db, parsed_id)

        selected_logs = logs[:limit]

        return {
            "incident_id": str(parsed_id),
            "total_entries": len(logs),
            "returned_entries": len(selected_logs),
            "truncated": len(logs) > limit,
            "logs": _to_json(selected_logs),
        }

    def get_incident_log_analysis(
        incident_id: str,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        result = get_log_analysis(db, parsed_id)

        return _to_json(result)

    def get_rule_based_investigation(
        incident_id: str,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        result = investigate_incident(db, parsed_id)

        return _to_json(result)

    # Tool 1: Incident details
    registry.register(
        name="get_incident_details",
        description=(
            "Retrieve incident details, including title, description, "
            "severity, status, and creation time."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident.",
                }
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_incident_details,
        read_only=True,
        requires_approval=False,
        timeout_seconds=10.0,
    )

    # Tool 2: Incident logs
    registry.register(
        name="get_incident_logs",
        description=(
            "Retrieve log entries associated with an incident. "
            "Returns the total entries, returned entries, and "
            "whether the results were truncated."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of logs (1-200).",
                    "default": 100,
                },
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=fetch_incident_logs_tool,
        read_only=True,
        requires_approval=False,
        timeout_seconds=15.0,
    )

    # Tool 3: Log analysis
    registry.register(
        name="get_log_analysis",
        description=(
            "Analyze incident logs using deterministic rules "
            "and return detected patterns and findings."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident.",
                }
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_incident_log_analysis,
        read_only=True,
        requires_approval=False,
        timeout_seconds=15.0,
    )

    # Tool 4: Complete rule-based investigation
    registry.register(
        name="get_rule_based_investigation",
        description=(
            "Run the existing deterministic investigation "
            "and retrieve its report for an incident."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident.",
                }
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_rule_based_investigation,
        read_only=True,
        requires_approval=False,
        timeout_seconds=20.0,
    )

    return registry
