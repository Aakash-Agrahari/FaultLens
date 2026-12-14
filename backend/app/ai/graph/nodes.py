from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from typing import Any, Awaitable, Callable
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.graph.state import InvestigationState
from app.ai.tools.tool_calling_loop import (
    ToolCallingLoop,
    ToolCallingResult,
)
from app.services.investigation_service import investigate_incident
from app.services.ai_investigation_service import run_ai_investigation


InvestigationRunner = Callable[
    [Session, UUID],
    dict[str, Any]
]

AIInvestigationRunner = Callable[
    [Session, UUID, dict[str, Any]],
    Awaitable[dict[str, Any]]
]


def _to_json_safe(value: Any) -> Any:
    """Convert tool and generation results into serializable values."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, (UUID, datetime, date)):
        return str(value) if isinstance(value, UUID) else value.isoformat()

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


def validate_input(state: InvestigationState) -> dict[str, Any]:
    incident_id = state.get("incident_id")

    if incident_id is None:
        raise ValueError("incident_id is required")

    if not isinstance(incident_id, UUID):
        try:
            incident_id = UUID(str(incident_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid incident_id") from exc

    return {"incident_id": incident_id}


def create_rule_based_analysis_node(
    db: Session,
    investigation_runner: InvestigationRunner = investigate_incident
):
    def run_rule_based_analysis(
        state: InvestigationState
    ) -> dict[str, Any]:

        incident_id = state["incident_id"]
        report = investigation_runner(db, incident_id)

        return {"investigation_report": report}

    return run_rule_based_analysis


def create_ai_investigation_node(
    db: Session,
    ai_runner: AIInvestigationRunner = run_ai_investigation
):
    async def run_ai_analysis(
        state: InvestigationState
    ) -> dict[str, Any]:

        incident_id = state.get("incident_id")
        report = state.get("investigation_report")

        if incident_id is None:
            raise ValueError("incident_id is required")

        if not isinstance(incident_id, UUID):
            raise ValueError("incident_id must be a UUID")

        if report is None:
            raise ValueError("investigation_report is required")

        if not isinstance(report, dict):
            raise ValueError("investigation_report must be a dictionary")

        result = await ai_runner(db, incident_id, report)

        if not isinstance(result, dict):
            raise ValueError(
                "AI investigation must return a dictionary"
            )

        return {"ai_investigation_result": result}

    return run_ai_analysis


def create_tool_calling_node(tool_loop: ToolCallingLoop):
    """
    Create an async LangGraph node that runs the tool-calling loop.

    The loop itself owns model generation, tool selection,
    approval checks, and tool execution.
    """

    async def run_tool_calling(
        state: InvestigationState
    ) -> dict[str, Any]:

        system_prompt = state.get("tool_system_prompt")
        user_prompt = state.get("tool_user_prompt")

        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("tool_system_prompt is required")

        if not isinstance(user_prompt, str) or not user_prompt.strip():
            raise ValueError("tool_user_prompt is required")

        result: ToolCallingResult = await tool_loop.run(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

        if not isinstance(result, ToolCallingResult):
            raise TypeError(
                "ToolCallingLoop must return a ToolCallingResult"
            )

        response_data = _to_json_safe(result.response)

        tool_results_data = _to_json_safe(result.tool_results)
        messages_data = _to_json_safe(result.messages)

        return {
            "tool_response": response_data,
            "tool_results": tool_results_data,
            "tool_messages": messages_data,
            "tool_iterations": result.iterations,
            "tool_stop_reason": result.stop_reason,
            "pending_approval_tool_calls": (
                result.pending_approval_tool_calls
            ),
            "tool_error": result.error,
        }

    return run_tool_calling


def finalize_investigation(
    state: InvestigationState
) -> dict[str, Any]:

    report = state.get("investigation_report")

    if report is None:
        raise ValueError("Investigation report is missing")

    return {
        "status": "completed",
        "result": {
            "incident_id": str(state["incident_id"]),
            "generated_at": datetime.now().astimezone().isoformat(),
            "investigation": report,
            "ai_investigation": state.get(
                "ai_investigation_result"
            )
        }
    }
