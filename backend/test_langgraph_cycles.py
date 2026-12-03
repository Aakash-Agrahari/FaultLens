from typing import TypedDict
from langgraph.graph import StateGraph, START, END


#Define shared state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    attempt_count: int
    needs_more_evidence: bool
    findings: list[str]
    report: str


#Investigation node
def investigate(state: InvestigationState):
    print(f"\nInvestigation attempt: {state['attempt_count'] + 1}")

    logs = state["logs"]
    attempt = state["attempt_count"] + 1

    findings = list(state["findings"])

    if any("timeout" in log.lower() for log in logs):
        findings.append("Database timeout detected")

    #More evidence is needed until a health check is available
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
        "findings": findings
    }


#Collect additional evidence
def collect_evidence(state: InvestigationState):
    print("\nCollecting additional evidence...")

    new_logs = list(state["logs"])
    new_logs.append("Database health check: reachable")

    return {
        "logs": new_logs
    }


#Routing function
def route_investigation(state: InvestigationState):
    if (
        state["needs_more_evidence"]
        and state["attempt_count"] < 3
    ):
        return "collect_evidence"

    return "generate_report"


#Generate final report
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


#Connect starting node
builder.add_edge(START, "investigate")


#Add conditional routing
builder.add_conditional_edges(
    "investigate",
    route_investigation,
    {
        "collect_evidence": "collect_evidence",
        "generate_report": "generate_report"
    }
)


#Create the cycle
builder.add_edge("collect_evidence", "investigate")


#End workflow
builder.add_edge("generate_report", END)


#Compile
graph = builder.compile()


#Initial state
initial_state: InvestigationState = {
    "incident_id": "INC-103",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted"
    ],
    "attempt_count": 0,
    "needs_more_evidence": False,
    "findings": [],
    "report": ""
}


#Execute
result = graph.invoke(initial_state)


#Display report
print("\n========== FINAL REPORT ==========")
print(result["report"])