from typing import TypedDict, Annotated
import operator

from langgraph.graph import StateGraph, START, END


#Custom reducer: merge lists without duplicates
def merge_unique(existing: list[str], updates: list[str]):
    return list(dict.fromkeys(existing + updates))


#Define shared state with reducers
class InvestigationState(TypedDict):
    incident_id: str

    # Append new logs instead of replacing old logs
    logs: Annotated[list[str], operator.add]

    attempt_count: int
    needs_more_evidence: bool

    # Merge findings without duplicates
    findings: Annotated[list[str], merge_unique]

    report: str


#Investigation node
def investigate(state: InvestigationState):
    print(f"\nInvestigation attempt: {state['attempt_count'] + 1}")

    logs = state["logs"]
    attempt = state["attempt_count"] + 1

    new_findings = []

    if any("timeout" in log.lower() for log in logs):
        new_findings.append("Database timeout detected")

    health_check_found = any(
        "health check" in log.lower() for log in logs
    )

    needs_more_evidence = (
        not health_check_found and attempt < 3
    )

    print("More evidence required:", needs_more_evidence)

    return {
        "attempt_count": attempt,
        "needs_more_evidence": needs_more_evidence,
        "findings": new_findings
    }


#Collect additional evidence
def collect_evidence(state: InvestigationState):
    print("\nCollecting additional evidence...")

    return {
        "logs": ["Database health check: reachable"]
    }


#Routing function
def route_investigation(state: InvestigationState):
    if (
        state["needs_more_evidence"]
        and state["attempt_count"] < 3
    ):
        return "collect_evidence"

    return "generate_report"


#Generate report
def generate_report(state: InvestigationState):
    print("\nGenerating final report...")

    report = (
        f"Incident ID: {state['incident_id']}\n"
        f"Investigation Attempts: {state['attempt_count']}\n"
        f"Findings: {state['findings']}\n"
        f"Final Logs: {state['logs']}"
    )

    return {
        "report": report
    }


#Build graph
builder = StateGraph(InvestigationState)


#Register nodes
builder.add_node("investigate", investigate)
builder.add_node("collect_evidence", collect_evidence)
builder.add_node("generate_report", generate_report)


#Define workflow
builder.add_edge(START, "investigate")

builder.add_conditional_edges(
    "investigate",
    route_investigation,
    {
        "collect_evidence": "collect_evidence",
        "generate_report": "generate_report"
    }
)

builder.add_edge("collect_evidence", "investigate")
builder.add_edge("generate_report", END)


#Compile graph
graph = builder.compile()


#Initial state
initial_state: InvestigationState = {
    "incident_id": "INC-104",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted"
    ],
    "attempt_count": 0,
    "needs_more_evidence": False,
    "findings": [],
    "report": ""
}


#Execute graph
result = graph.invoke(initial_state)


#Display report
print("\n========== FINAL REPORT ==========")
print(result["report"])
