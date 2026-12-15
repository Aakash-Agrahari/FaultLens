from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.schemas.incident import IncidentCreate, IncidentUpdate


def create_incident(
    db: Session,
    incident_data: IncidentCreate,
):
    incident = Incident(
        title=incident_data.title,
        description=incident_data.description,
        severity=incident_data.severity,
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return incident


def get_all_incidents(db: Session):
    statement = select(Incident).order_by(
        Incident.created_at.desc()
    )

    return db.scalars(statement).all()


def get_incident_by_id(
    db: Session,
    incident_id: UUID,
):
    return db.get(Incident, incident_id)


def update_incident(
    db: Session,
    incident: Incident,
    incident_data: IncidentUpdate,
):
    update_data = incident_data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        if value is not None:
            setattr(incident, field, value)

    if update_data:
        db.commit()
        db.refresh(incident)

    return incident


def delete_incident(
    db: Session,
    incident: Incident,
):
    db.delete(incident)
    db.commit()


def search_historical_incidents(
    db: Session,
    query: str,
    severity: str | None = None,
    status: str | None = None,
    exclude_incident_id: UUID | None = None,
    limit: int = 5,
) -> list[Incident]:
    """
    Search historical incidents by title and description.

    Results are ordered newest first. Optional filters can narrow
    the search by severity and status.
    """

    # Escape SQL LIKE wildcard characters so user input is treated
    # as literal text rather than a wildcard expression.
    escaped_query = (
        query.strip()
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )

    search_pattern = f"%{escaped_query}%"

    statement = select(Incident).where(
        or_(
            Incident.title.ilike(
                search_pattern,
                escape="\\",
            ),
            Incident.description.ilike(
                search_pattern,
                escape="\\",
            ),
        )
    )

    if severity is not None:
        statement = statement.where(
            Incident.severity == severity
        )

    if status is not None:
        statement = statement.where(
            Incident.status == status
        )

    if exclude_incident_id is not None:
        statement = statement.where(
            Incident.id != exclude_incident_id
        )

    statement = (
        statement
        .order_by(Incident.created_at.desc())
        .limit(limit)
    )

    return db.scalars(statement).all()