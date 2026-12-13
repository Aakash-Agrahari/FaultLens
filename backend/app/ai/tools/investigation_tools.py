from datetime import date, datetime
from uuid import UUID
from typing import Any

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
    """Validate and convert an incident ID into a UUID."""
    try:
        return UUID(str(incident_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid incident ID. A valid UUID is required.")


def _to_json(value: Any) -> Any:
    """Convert service results and SQLAlchemy objects to JSON-safe data."""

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

    # Handle SQLAlchemy model instances without exposing
    # internal SQLAlchemy state.
    if hasattr(value, "__table__"):
        return {
            column.name: _to_json(
                getattr(value, column.name)
            )
            for column in value.__table__.columns
        }

    raise TypeError(
        f"Unsupported result type: {type(value).__name__}"
    )


def register_investigation_tools(
    registry: ToolRegistry,
    db: Session,
) -> ToolRegistry:
    """
    Register read-only tools that provide incident evidence
    to the FaultLens investigation agent.
    """

    def get_incident_details(incident_id: str) -> dict:
        """Retrieve the metadata of an incident."""

        parsed_id = _parse_incident_id(incident_id)

        incident = get_incident_by_id(db, parsed_id)

        if incident is None:
            raise ValueError("Incident not found.")

        return _to_json(incident)

    def get_incident_logs(
        incident_id: str,
        limit: int = 100,
    ) -> dict:
        """Retrieve log entries belonging to an incident."""

        parsed_id = _parse_incident_id(incident_id)

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Limit must be an integer.")

        if limit < 1 or limit > MAX_LOG_LIMIT:
            raise ValueError(
                f"Limit must be between 1 and {MAX_LOG_LIMIT}."
            )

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
    ) -> dict:
        """Retrieve deterministic log pattern analysis."""

        parsed_id = _parse_incident_id(incident_id)

        analysis = get_log_analysis(db, parsed_id)

        return _to_json(analysis)

    def get_rule_based_investigation(
        incident_id: str,
    ) -> dict:
        """Retrieve the complete rule-based investigation report."""

        parsed_id = _parse_incident_id(incident_id)

        report = investigate_incident(db, parsed_id)

        return _to_json(report)

    registry.register(
        name="get_incident_details",
        description=(
            "Retrieve incident metadata including its title, "
            "description, severity, status and creation time."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident."
                }
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_incident_details,
        read_only=True,
        requires_approval=False,
        timeout_seconds=10,
    )

    registry.register(
        name="get_incident_logs",
        description=(
            "Retrieve log entries for an incident. "
            "Returns log messages, levels, timestamps, source files "
            "and line numbers. Maximum 200 entries per call."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident."
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of log entries to return.",
                    "minimum": 1,
                    "maximum": MAX_LOG_LIMIT,
                    "default": 100,
                },
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_incident_logs,
        read_only=True,
        requires_approval=False,
        timeout_seconds=15,
    )

    registry.register(
        name="get_log_analysis",
        description=(
            "Retrieve deterministic log pattern findings, "
            "including detected database failures, timeouts, "
            "memory problems, service outages and authentication failures."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident."
                }
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_incident_log_analysis,
        read_only=True,
        requires_approval=False,
        timeout_seconds=15,
    )

    registry.register(
        name="get_rule_based_investigation",
        description=(
            "Retrieve the complete deterministic investigation report, "
            "including log summary, pattern analysis, correlations "
            "and anomalies."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident."
                }
            },
            "required": ["incident_id"],
            "additionalProperties": False,
        },
        function=get_rule_based_investigation,
        read_only=True,
        requires_approval=False,
        timeout_seconds=20,
    )

    return registry
