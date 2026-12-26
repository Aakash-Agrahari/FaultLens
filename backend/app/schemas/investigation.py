from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    get_owned_incident,
)
from app.db.database import get_db
from app.models.user import User
from app.models.incident import Incident
from app.models.ai_investigation import IncidentInvestigation

from app.schemas.investigation import IncidentInvestigationResponse
from app.schemas.ai_investigation import (
    AIInvestigationHistoryResponse,
    AIInvestigationResponse,
)

from app.services.investigation_service import investigate_incident
from app.services.ai_investigation_service import prepare_ai_investigation

from app.ai.graph.workflow import run_investigation
from app.ai.tools.investigation_tool_loop import (
    create_investigation_tool_loop,
)


router = APIRouter(
    prefix="/api/v1/incidents",
    tags=["Incident Investigation"],
)


@router.get(
    "/{incident_id}/investigation",
    response_model=IncidentInvestigationResponse,
)
def run_incident_investigation(
    incident_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    incident: Incident = Depends(get_owned_incident),
):
    return investigate_incident(
        db,
        incident_id,
        current_user.id,
    )


@router.post(
    "/{incident_id}/ai-investigation",
    response_model=AIInvestigationResponse,
)
async def run_ai_incident_investigation(
    incident_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    incident: Incident = Depends(get_owned_incident),
):
    investigation_report = investigate_incident(
        db=db,
        incident_id=incident_id,
        user_id=current_user.id,
    )

    prompts = prepare_ai_investigation(
        db=db,
        incident_id=incident_id,
        user_id=current_user.id,
        investigation_report=investigation_report,
    )

    tool_loop = await create_investigation_tool_loop(
        user_id=current_user.id,
    )

    graph_result = await run_investigation(
        db=db,
        incident_id=incident_id,
        tool_loop=tool_loop,
        tool_system_prompt=prompts["system_prompt"],
        tool_user_prompt=prompts["user_prompt"],
        investigation_report=investigation_report,
    )

    ai_result = graph_result.get("ai_investigation_result")

    if ai_result is None:
        raise HTTPException(
            status_code=500,
            detail="AI investigation did not produce a result.",
        )

    return {
        **ai_result,
        "workflow_status": graph_result.get("status"),
        "workflow_result": graph_result.get("result"),
    }


@router.get(
    "/{incident_id}/ai-investigations",
    response_model=AIInvestigationHistoryResponse,
)
def get_ai_investigation_history(
    incident_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    incident: Incident = Depends(get_owned_incident),
):
    investigations = (
        db.query(IncidentInvestigation)
        .filter(
            IncidentInvestigation.incident_id == incident_id
        )
        .order_by(
            IncidentInvestigation.created_at.desc()
        )
        .all()
    )

    return {
        "incident_id": str(incident_id),
        "total": len(investigations),
        "investigations": [
            {
                "investigation_id": str(item.id),
                "status": item.status,
                "analysis": item.analysis,
                "provider": item.provider,
                "model": item.model,
                "usage": item.usage,
                "error_message": item.error_message,
                "created_at": item.created_at,
                "completed_at": item.completed_at,
            }
            for item in investigations
        ],
    }
