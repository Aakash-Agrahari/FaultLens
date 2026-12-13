from typing import Any, TypedDict
from uuid import UUID


class InvestigationState(TypedDict, total=False):
    """
    State shared between LangGraph investigation nodes.

    All tool-related values stored here should be
    serializable data rather than Python service objects.
    """

    # Incident information
    incident_id: UUID

    # Existing investigation results
    investigation_report: dict[str, Any]
    ai_investigation_result: dict[str, Any]

    # Tool-calling input
    tool_system_prompt: str
    tool_user_prompt: str

    # Tool-calling output
    tool_response: dict[str, Any] | None
    tool_results: list[dict[str, Any]]
    tool_messages: list[dict[str, Any]]
    tool_iterations: int
    tool_stop_reason: str

    # Approval and error information
    pending_approval_tool_calls: list[str]
    tool_error: str | None

    # Final investigation
    result: dict[str, Any]
    status: str
