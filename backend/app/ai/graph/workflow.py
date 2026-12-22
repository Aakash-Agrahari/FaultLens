from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from app.ai.graph.state import InvestigationState
from app.ai.graph.nodes import (
    validate_input,
    create_rule_based_analysis_node,
    create_ai_investigation_node,
    create_tool_calling_node,
    finalize_investigation,
)

from app.services.investigation_service import investigate_incident
from app.services.ai_investigation_service import run_ai_investigation


def build_investigation_graph(
    db: Session,
    investigation_runner=investigate_incident,
    ai_runner=run_ai_investigation,
    tool_loop=None,
):
    builder = StateGraph(InvestigationState)

    builder.add_node("validate_input", validate_input)

    builder.add_node(
        "rule_based_analysis",
        create_rule_based_analysis_node(
            db=db,
            investigation_runner=investigation_runner,
        ),
    )

    builder.add_node(
        "ai_investigation",
        create_ai_investigation_node(
            db=db,
            ai_runner=ai_runner,
        ),
    )

    if tool_loop is not None:
        builder.add_node(
            "tool_calling",
            create_tool_calling_node(
                tool_loop=tool_loop,
                db=db,
            ),
        )

    builder.add_node("finalize", finalize_investigation)

    builder.add_edge(START, "validate_input")
    builder.add_edge("validate_input", "rule_based_analysis")
    builder.add_edge("rule_based_analysis", "ai_investigation")

    if tool_loop is not None:
        builder.add_edge("ai_investigation", "tool_calling")
        builder.add_edge("tool_calling", "finalize")
    else:
        builder.add_edge("ai_investigation", "finalize")

    builder.add_edge("finalize", END)

    return builder.compile()


async def run_investigation(
    db: Session,
    incident_id,
    tool_loop=None,
    tool_system_prompt: str | None = None,
    tool_user_prompt: str | None = None,
    investigation_runner=investigate_incident,
    ai_runner=run_ai_investigation,
    investigation_report: dict | None = None,
):
    graph = build_investigation_graph(
        db=db,
        investigation_runner=investigation_runner,
        ai_runner=ai_runner,
        tool_loop=tool_loop,
    )

    initial_state = {
        "incident_id": incident_id,
    }

    if investigation_report is not None:
        initial_state["investigation_report"] = investigation_report

    if tool_loop is not None:
        if (
            not isinstance(tool_system_prompt, str)
            or not tool_system_prompt.strip()
        ):
            raise ValueError(
                "tool_system_prompt is required when tool_loop is provided"
            )

        if (
            not isinstance(tool_user_prompt, str)
            or not tool_user_prompt.strip()
        ):
            raise ValueError(
                "tool_user_prompt is required when tool_loop is provided"
            )

        initial_state.update({
            "tool_system_prompt": tool_system_prompt,
            "tool_user_prompt": tool_user_prompt,
        })

    return await graph.ainvoke(initial_state)


async def run_rule_based_investigation(db: Session, incident_id):
    return await run_investigation(
        db=db,
        incident_id=incident_id,
    )
