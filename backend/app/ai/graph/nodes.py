from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from app.ai.graph.state import InvestigationState
from app.ai.tools.tool_calling_loop import ToolCallingResult
from app.services.ai_investigation_service import run_ai_investigation
from app.services.investigation_service import investigate_incident


def _to_json_safe(value: Any) -> Any:
    """Convert common Python values into JSON-compatible structures."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, (UUID, date, datetime)):
        return str(value)

    if is_dataclass(value) and not isinstance(value, type):
        return _to_json_safe(asdict(value))

    if isinstance(value, dict):
        return {
            str(key): _to_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, set)):
        return [_to_json_safe(item) for item in value]

    return str(value)


def validate_input(state: InvestigationState) -> dict:
    """Validate and normalize the incident ID."""

    incident_id = state.get("incident_id")

    if not incident_id:
        raise ValueError("incident_id is required")

    if isinstance(incident_id, str):
        try:
            incident_id = UUID(incident_id)
        except ValueError as exc:
            raise ValueError("Invalid incident_id") from exc

    if not isinstance(incident_id, UUID):
        raise ValueError("incident_id must be a UUID")

    return {"incident_id": incident_id}


def create_rule_based_analysis_node(
    db,
    investigation_runner=investigate_incident,
):
    """Create the deterministic investigation node."""

    def rule_based_analysis_node(state: InvestigationState) -> dict:
        incident_id = state.get("incident_id")

        if not isinstance(incident_id, UUID):
            raise ValueError("A valid incident_id is required")

        report = investigation_runner(db, incident_id)

        if not isinstance(report, dict):
            raise ValueError("Investigation runner must return a dictionary")

        return {"investigation_report": report}

    return rule_based_analysis_node


def create_ai_investigation_node(
    db,
    ai_runner=run_ai_investigation,
):
    """Create the AI investigation node."""

    async def ai_investigation_node(state: InvestigationState) -> dict:
        incident_id = state.get("incident_id")
        report = state.get("investigation_report")

        if incident_id is None:
            raise ValueError("incident_id is required")

        if not isinstance(incident_id, UUID):
            raise ValueError("incident_id must be a UUID")

        if not isinstance(report, dict):
            raise ValueError("investigation_report is required")

        result = await ai_runner(db, incident_id, report)

        if not isinstance(result, dict):
            raise ValueError("AI investigation must return a dictionary")

        return {"ai_investigation_result": result}

    return ai_investigation_node


def create_tool_calling_node(tool_loop):
    """Create the tool-calling node."""

    async def tool_calling_node(state: InvestigationState) -> dict:
        system_prompt = state.get("tool_system_prompt")
        user_prompt = state.get("tool_user_prompt")

        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("tool_system_prompt is required")

        if not isinstance(user_prompt, str) or not user_prompt.strip():
            raise ValueError("tool_user_prompt is required")

        result = await tool_loop.run(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

        if not isinstance(result, ToolCallingResult):
            raise ValueError(
                "Tool calling loop must return a ToolCallingResult"
            )

        pending_calls = getattr(result, "pending_tool_calls", []) or []

        return {
            "tool_response": _to_json_safe(result.response),
            "tool_results": _to_json_safe(result.tool_results),
            "tool_messages": _to_json_safe(result.messages),
            "tool_iterations": result.iterations,
            "tool_stop_reason": result.stop_reason,
            "pending_approval_tool_calls": list(
                result.pending_approval_tool_calls
            ),
            "pending_tool_calls": _to_json_safe(pending_calls),
            # Keep provider context intact for in-memory continuation.
            # Durable persistence will require a compatible serializer.
            "tool_provider_context": result.provider_context,
            "tool_error": result.error,
        }

    return tool_calling_node


def finalize_investigation(state: InvestigationState) -> dict:
    """Build the final result without hiding incomplete tool execution."""

    report = state.get("investigation_report")

    if not isinstance(report, dict):
        raise ValueError("investigation_report is required")

    tool_stop_reason = state.get("tool_stop_reason")

    # Preserve old behavior when the optional tool node was not used.
    status = "completed"

    if tool_stop_reason == "approval_required":
        status = "awaiting_approval"
    elif tool_stop_reason == "max_iterations":
        status = "incomplete"
    elif tool_stop_reason in {
        "invalid_tool_call",
        "tool_execution_failed",
    }:
        status = "failed"

    result = {
        "incident_id": str(state["incident_id"]),
        "investigation": report,
        "ai_investigation": state.get("ai_investigation_result"),
    }

    # Add tool details only when the tool-calling node ran.
    if tool_stop_reason is not None:
        result["tool_investigation"] = {
            "response": state.get("tool_response"),
            "results": state.get("tool_results", []),
            "iterations": state.get("tool_iterations", 0),
            "stop_reason": tool_stop_reason,
            "pending_approval_tool_calls": state.get(
                "pending_approval_tool_calls", []
            ),
            "pending_tool_calls": state.get("pending_tool_calls", []),
            "error": state.get("tool_error"),
        }

    return {
        "status": status,
        "result": _to_json_safe(result),
    }
