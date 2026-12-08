
from datetime import datetime, timezone
from typing import Any, Callable
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.graph.state import InvestigationState
from app.services.investigation_service import investigate_incident


InvestigationRunner = Callable[
    [Session, UUID],
    dict[str, Any]
]


def validate_input(
    state: InvestigationState
) -> dict[str, Any]:
    """
    Validate the incident ID before investigation starts.
    """

    incident_id = state.get("incident_id")

    if incident_id is None:
        raise ValueError("incident_id is required")

    if not isinstance(incident_id, UUID):
        try:
            incident_id = UUID(str(incident_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid incident_id") from exc

    return {
        "incident_id": incident_id
    }


def create_rule_based_analysis_node(
    db: Session,
    investigation_runner: InvestigationRunner = investigate_incident
):
    """
    Create a node that runs the existing rule-based analysis.

    The database session is captured by this node factory.
    It is deliberately not stored in graph state.
    """

    def run_rule_based_analysis(
        state: InvestigationState
    ) -> dict[str, Any]:

        incident_id = state["incident_id"]

        report = investigation_runner(
            db,
            incident_id
        )

        return {
            "investigation_report": report
        }

    return run_rule_based_analysis


def finalize_investigation(
    state: InvestigationState
) -> dict[str, Any]:
    """
    Package the deterministic investigation result.
    """

    report = state.get("investigation_report")

    if report is None:
        raise ValueError(
            "Investigation report is missing"
        )

    return {
        "status": "completed",
        "result": {
            "incident_id": str(state["incident_id"]),
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "investigation": report
        }
    }
