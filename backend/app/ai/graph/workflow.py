from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from app.ai.graph.state import InvestigationState
from app.ai.graph.nodes import (
    validate_input,
    create_rule_based_analysis_node,
    finalize_investigation
)
from app.services.investigation_service import investigate_incident


def build_investigation_graph(
    db: Session,
    investigation_runner=investigate_incident
):
    """
    Build the deterministic investigation graph.

    The runner can be replaced with a fake function in offline tests.
    """

    builder = StateGraph(InvestigationState)

    builder.add_node(
        "validate_input",
        validate_input
    )

    builder.add_node(
        "rule_based_analysis",
        create_rule_based_analysis_node(
            db=db,
            investigation_runner=investigation_runner
        )
    )

    builder.add_node(
        "finalize",
        finalize_investigation
    )

    builder.add_edge(
        START,
        "validate_input"
    )

    builder.add_edge(
        "validate_input",
        "rule_based_analysis"
    )

    builder.add_edge(
        "rule_based_analysis",
        "finalize"
    )

    builder.add_edge(
        "finalize",
        END
    )

    return builder.compile()


def run_rule_based_investigation(
    db: Session,
    incident_id
):
    """
    Execute the compiled investigation graph.
    """

    graph = build_investigation_graph(db)

    return graph.invoke({
        "incident_id": incident_id
    })
