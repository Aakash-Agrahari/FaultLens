from typing import TypedDict
from langgraph.graph import StateGraph, START, END


#Define shared state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    analysis: str
    root_cause: str
    report: str


#Define nodes
def analyze_logs(state: InvestigationState):
    print("\nAnalyzing logs...")

    logs = state["logs"]

    analysis = " | ".join(logs)

    return {
        "analysis": analysis
    }


def identify_root_cause(state: InvestigationState):
    print("\nIdentifying root cause...")

    analysis = state["analysis"]

    if "timeout" in analysis.lower():
        root_cause = "Database connection timeout"
    else:
        root_cause = "Unknown root cause"

    return {
        "root_cause": root_cause
    }


def generate_report(state: InvestigationState):
    print("\nGenerating report...")

    report = (
        f"Incident ID: {state['incident_id']}\n"
        f"Root Cause: {state['root_cause']}\n"
        f"Log Analysis: {state['analysis']}"
    )

    return {
        "report": report
    }


#Create StateGraph
builder = StateGraph(InvestigationState)


#Register nodes
builder.add_node("analyze_logs", analyze_logs)
builder.add_node("identify_root_cause", identify_root_cause)
builder.add_node("generate_report", generate_report)


#Connect nodes using edges
builder.add_edge(START, "analyze_logs")
builder.add_edge("analyze_logs", "identify_root_cause")
builder.add_edge("identify_root_cause", "generate_report")
builder.add_edge("generate_report", END)


#Compile graph
graph = builder.compile()


#Provide initial state
initial_state: InvestigationState = {
    "incident_id": "INC-101",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted",
        "Request failed"
    ],
    "analysis": "",
    "root_cause": "",
    "report": ""
}


#Execute graph
result = graph.invoke(initial_state)


#Display result
print("\n========== FINAL REPORT ==========")
print(result["report"])
