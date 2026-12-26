from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.incident import Incident

from app.services.log_service import (
    get_log_summary,
    get_log_analysis,
    get_log_correlations,
    get_log_anomalies,
)


def investigate_incident(
    db: Session,
    incident_id: UUID,
    user_id: UUID,
):
    statement = select(Incident).where(
        Incident.id == incident_id,
        Incident.user_id == user_id,
    )

    incident = db.scalar(statement)

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    summary = get_log_summary(db, incident_id)
    pattern_analysis = get_log_analysis(db, incident_id)
    correlations = get_log_correlations(db, incident_id)
    anomalies = get_log_anomalies(db, incident_id)

    return {
        "incident_id": incident_id,
        "generated_at": datetime.now(timezone.utc),
        "summary": summary,
        "pattern_analysis": pattern_analysis,
        "correlations": correlations,
        "anomalies": anomalies,
    }
