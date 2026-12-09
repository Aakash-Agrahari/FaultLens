
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.graph.state import InvestigationState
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

        return {
            "investigation_report": report
        }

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

        result = await ai_runner(
            db,
            incident_id,
            report
        )

        if not isinstance(result, dict):
            raise ValueError(
                "AI investigation must return a dictionary"
            )

        return {
            "ai_investigation_result": result
        }

    return run_ai_analysis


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
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "investigation": report,
            "ai_investigation": state.get(
                "ai_investigation_result"
            )
        }
    }
