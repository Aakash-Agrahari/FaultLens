from typing import Any, TypedDict
from uuid import UUID


class InvestigationState(TypedDict, total=False):
    """
    State shared between LangGraph investigation nodes.
    """

    incident_id: UUID

    investigation_report: dict[str, Any]

    ai_investigation_result: dict[str, Any]

    result: dict[str, Any]

    status: str
