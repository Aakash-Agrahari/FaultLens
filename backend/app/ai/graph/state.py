from typing import Any, TypedDict
from uuid import UUID


class InvestigationState(TypedDict, total=False):
    incident_id: UUID

    # Investigation results
    investigation_report: dict[str, Any]
    ai_investigation_result: dict[str, Any]

    # Tool-calling prompts
    tool_system_prompt: str
    tool_user_prompt: str

    # Tool-calling output
    tool_response: dict[str, Any] | None
    tool_results: list[dict[str, Any]]
    tool_messages: list[dict[str, Any]]
    tool_iterations: int
    tool_stop_reason: str
    tool_error: str | None

    # Human approval / continuation data
    pending_approval_tool_calls: list[str]
    pending_tool_calls: list[dict[str, Any]]
    approval_request_ids: list[str]
    tool_provider_context: Any

    # Final output
    result: dict[str, Any]
    status: str
