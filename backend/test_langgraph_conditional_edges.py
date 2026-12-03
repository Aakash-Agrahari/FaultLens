from typing import TypedDict
from langgraph.graph import StateGraph, START, END


#Define shared state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    analysis: str
    extra_checks: list[str]
    report: str


#First node: Analyze logs
def analyze_logs(state: InvestigationState):
    print("\nAnalyzing logs...")

    analysis = " | ".join(state["logs"])

    return {
        "analysis": analysis
    }


#Routing function: Decide the next node
def route_after_analysis(state: InvestigationState):
    print("\nChecking whether additional investigation is needed...")

    if "timeout" in state["analysis"].lower():
        print("Timeout detected. Additional checks required.")
        return "extra_checks"

    print("No timeout detected. Proceeding to report.")
    return "generate_report"


#Second node: Perform additional checks
def extra_checks(state: InvestigationState):
    print("\nRunning additional checks...")

    findings = [
        "Database connection timeout detected",
        "Connection pool exhaustion suspected"
    ]

    return {
        "extra_checks": findings
    }


#Third node: Generate report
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


#Create graph
builder = StateGraph(InvestigationState)


#Register nodes
builder.add_node("analyze_logs", analyze_logs)
builder.add_node("extra_checks", extra_checks)
builder.add_node("generate_report", generate_report)


#Add normal edge
builder.add_edge(START, "analyze_logs")


#Add conditional edge
builder.add_conditional_edges(
    "analyze_logs",
    route_after_analysis,
    {
        "extra_checks": "extra_checks",
        "generate_report": "generate_report"
    }
)


#Connect additional checks to report
builder.add_edge("extra_checks", "generate_report")


#End workflow
builder.add_edge("generate_report", END)


#Compile graph
graph = builder.compile()


#Execute workflow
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


#Display report
print("\n========== FINAL REPORT ==========")
print(result["report"])
