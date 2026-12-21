from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.tools.tool_registry import ToolRegistry
from app.schemas.incident import IncidentUpdate
from app.services.incident_service import (
    get_incident_by_id,
    search_historical_incidents,
    update_incident,
)
from app.services.log_service import (
    get_incident_logs,
    get_log_analysis,
)
from app.services.investigation_service import investigate_incident


MAX_LOG_LIMIT = 200
MAX_HISTORICAL_LIMIT = 20

ALLOWED_INCIDENT_STATUSES = {
    "open",
    "investigating",
    "resolved",
    "closed",
}


@contextmanager
def _tool_db_session(
    db: Session | None,
    session_factory: Callable[[], Session] | None,
) -> Iterator[Session]:
    if session_factory is not None:
        with session_factory() as tool_db:
            yield tool_db
        return

    if db is not None:
        yield db
        return

    raise RuntimeError(
        "No database session or session factory configured."
    )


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
    db: Session | None = None,
    session_factory: Callable[[], Session] | None = None,
) -> ToolRegistry:

    def get_incident_details(
        incident_id: str,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        with _tool_db_session(db, session_factory) as tool_db:
            incident = get_incident_by_id(tool_db, parsed_id)

            if incident is None:
                raise ValueError("Incident not found.")

            return _to_json(incident)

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

        with _tool_db_session(db, session_factory) as tool_db:
            logs = get_incident_logs(tool_db, parsed_id)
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

        with _tool_db_session(db, session_factory) as tool_db:
            result = get_log_analysis(tool_db, parsed_id)
            return _to_json(result)

    def get_rule_based_investigation(
        incident_id: str,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        with _tool_db_session(db, session_factory) as tool_db:
            result = investigate_incident(tool_db, parsed_id)
            return _to_json(result)

    def search_historical_incidents_tool(
        query: str,
        severity: str | None = None,
        status: str | None = None,
        exclude_incident_id: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                "Search query must be a non-empty string."
            )

        if len(query.strip()) > 200:
            raise ValueError(
                "Search query cannot exceed 200 characters."
            )

        if severity is not None:
            if not isinstance(severity, str) or not severity.strip():
                raise ValueError(
                    "Severity must be a non-empty string."
                )

        if status is not None:
            if not isinstance(status, str) or not status.strip():
                raise ValueError(
                    "Status must be a non-empty string."
                )

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Limit must be an integer.")

        if limit < 1 or limit > MAX_HISTORICAL_LIMIT:
            raise ValueError(
                f"Limit must be between 1 and {MAX_HISTORICAL_LIMIT}."
            )

        excluded_id = None

        if exclude_incident_id is not None:
            excluded_id = _parse_incident_id(
                exclude_incident_id
            )

        with _tool_db_session(db, session_factory) as tool_db:
            incidents = search_historical_incidents(
                db=tool_db,
                query=query.strip(),
                severity=severity.strip() if severity else None,
                status=status.strip() if status else None,
                exclude_incident_id=excluded_id,
                limit=limit,
            )

            serialized_incidents = _to_json(incidents)

            return {
                "query": query.strip(),
                "filters": {
                    "severity": severity,
                    "status": status,
                    "excluded_incident_id": (
                        str(excluded_id)
                        if excluded_id is not None
                        else None
                    ),
                },
                "total_returned": len(serialized_incidents),
                "incidents": serialized_incidents,
            }

    
    def update_incident_status_tool(
        incident_id: str,
        status: str,
    ) -> dict[str, Any]:
        parsed_id = _parse_incident_id(incident_id)

        if not isinstance(status, str):
            raise ValueError("Status must be a string.")

        if status not in ALLOWED_INCIDENT_STATUSES:
            raise ValueError(
                "Invalid status. Allowed values: "
                f"{', '.join(sorted(ALLOWED_INCIDENT_STATUSES))}."
            )

        with _tool_db_session(db, session_factory) as tool_db:
            incident = get_incident_by_id(tool_db, parsed_id)

            if incident is None:
                raise ValueError("Incident not found.")

            previous_status = incident.status

            if previous_status != status:
                update_incident(
                    db=tool_db,
                    incident=incident,
                    incident_data=IncidentUpdate(status=status),
                )

            # Force a fresh database read instead of relying on
            # SQLAlchemy's existing identity-map object.
            tool_db.expire_all()
            verified_incident = get_incident_by_id(
                tool_db,
                parsed_id,
            )

            if verified_incident is None:
                return {
                    "success": True,
                    "incident_id": str(parsed_id),
                    "previous_status": previous_status,
                    "new_status": status,
                    "verification": {
                        "verified": False,
                        "expected_status": status,
                        "actual_status": None,
                        "message": "Incident could not be retrieved after remediation.",
                    },
                }

            actual_status = verified_incident.status
            verified = actual_status == status

            return {
                "success": True,
                "incident_id": str(parsed_id),
                "previous_status": previous_status,
                "new_status": actual_status,
                "verification": {
                    "verified": verified,
                    "expected_status": status,
                    "actual_status": actual_status,
                    "message": (
                        "Remediation verified successfully."
                        if verified
                        else "Remediation verification failed. "
                        "The actual status does not match the requested status."
                    ),
                },
                "message": (
                    f"Incident status is now '{actual_status}'."
                    if verified
                    else "Incident status update could not be verified."
                ),
            }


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

    registry.register(
        name="search_historical_incidents",
        description=(
            "Search previous incidents by matching text in their "
            "titles and descriptions. Optionally filter by severity "
            "and status, exclude the incident currently being "
            "investigated, and limit the number of results. "
            "Use historical incidents as supporting context, not "
            "as proof that the current incident has the same cause."
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Text to search for in incident titles "
                        "and descriptions."
                    ),
                },
                "severity": {
                    "type": "string",
                    "description": "Optional severity filter.",
                },
                "status": {
                    "type": "string",
                    "description": "Optional status filter.",
                },
                "exclude_incident_id": {
                    "type": "string",
                    "description": (
                        "Optional UUID of the current incident "
                        "to exclude from historical results."
                    ),
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (1-20).",
                    "default": 5,
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        function=search_historical_incidents_tool,
        read_only=True,
        requires_approval=False,
        timeout_seconds=10.0,
    )

    registry.register(
        name="update_incident_status",
        description=(
            "Update the status of an existing incident. "
            "This operation changes database state and requires "
            "user approval."
        ),
        parameters={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "UUID of the incident.",
                },
                "status": {
                    "type": "string",
                    "enum": [
                        "open",
                        "investigating",
                        "resolved",
                        "closed",
                    ],
                    "description": "New incident status.",
                },
            },
            "required": [
                "incident_id",
                "status",
            ],
            "additionalProperties": False,
        },
        function=update_incident_status_tool,
        read_only=False,
        requires_approval=True,
        timeout_seconds=10.0,
    )

    return registry
