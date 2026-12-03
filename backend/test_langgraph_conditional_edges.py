
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# 1. Define shared state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    analysis: str
    extra_checks: list[str]
    report: str


# 2. First node: Analyze logs
def analyze_logs(state: InvestigationState):
    print("\nAnalyzing logs...")

    analysis = " | ".join(state["logs"])

    return {
        "analysis": analysis
    }


# 3. Routing function: Decide the next node
def route_after_analysis(state: InvestigationState):
    print("\nChecking whether additional investigation is needed...")

    if "timeout" in state["analysis"].lower():
        print("Timeout detected. Additional checks required.")
        return "extra_checks"

    print("No timeout detected. Proceeding to report.")
    return "generate_report"


# 4. Second node: Perform additional checks
def extra_checks(state: InvestigationState):
    print("\nRunning additional checks...")

    findings = [
        "Database connection timeout detected",
        "Connection pool exhaustion suspected"
    ]

    return {
        "extra_checks": findings
    }


# 5. Third node: Generate report
def generate_report(state: InvestigationState):
    print("\nGenerating investigation report...")

    report = (
        f"Incident ID: {state['incident_id']}\n"
        f"Log Analysis: {state['analysis']}\n"
        f"Additional Findings: {state['extra_checks']}"
    )

    return {
        "report": report
    }


# 6. Create graph
builder = StateGraph(InvestigationState)


# 7. Register nodes
builder.add_node("analyze_logs", analyze_logs)
builder.add_node("extra_checks", extra_checks)
builder.add_node("generate_report", generate_report)


# 8. Add normal edge
builder.add_edge(START, "analyze_logs")


# 9. Add conditional edge
builder.add_conditional_edges(
    "analyze_logs",
    route_after_analysis,
    {
        "extra_checks": "extra_checks",
        "generate_report": "generate_report"
    }
)


# 10. Connect additional checks to report
builder.add_edge("extra_checks", "generate_report")


# 11. End workflow
builder.add_edge("generate_report", END)


# 12. Compile graph
graph = builder.compile()


# 13. Execute workflow
initial_state: InvestigationState = {
    "incident_id": "INC-102",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted",
        "Request failed"
    ],
    "analysis": "",
    "extra_checks": [],
    "report": ""
}

result = graph.invoke(initial_state)


# 14. Display report
print("\n========== FINAL REPORT ==========")
print(result["report"])
