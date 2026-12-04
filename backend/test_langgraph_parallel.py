from typing import TypedDict

from langgraph.graph import StateGraph, START, END


#Define shared state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]

    log_findings: str
    database_findings: str
    metrics_findings: str

    final_report: str


#Node: Analyze application logs
def analyze_logs(state: InvestigationState):
    print("\nAnalyzing application logs...")

    logs = state["logs"]

    if any("error" in log.lower() or "timeout" in log.lower()
           for log in logs):
        findings = "Application errors or timeouts detected"
    else:
        findings = "No major application errors detected"

    return {
        "log_findings": findings
    }


#Node: Check database health
def check_database(state: InvestigationState):
    print("\nChecking database health...")

    # Simulated database health check
    findings = "Database connection pool exhausted"

    return {
        "database_findings": findings
    }


#Node: Check application metrics
def check_metrics(state: InvestigationState):
    print("\nChecking application metrics...")

    # Simulated metrics check
    findings = "API response time is 2500ms"

    return {
        "metrics_findings": findings
    }


#Node: Combine all findings
def generate_report(state: InvestigationState):
    print("\nGenerating combined investigation report...")

    report = (
        f"Incident ID: {state['incident_id']}\n"
        f"Log Findings: {state['log_findings']}\n"
        f"Database Findings: {state['database_findings']}\n"
        f"Metrics Findings: {state['metrics_findings']}"
    )

    return {
        "final_report": report
    }


#Create graph
builder = StateGraph(InvestigationState)


#Register nodes
builder.add_node("analyze_logs", analyze_logs)
builder.add_node("check_database", check_database)
builder.add_node("check_metrics", check_metrics)
builder.add_node("generate_report", generate_report)


#Fan-out: Start all three investigation nodes
builder.add_edge(START, "analyze_logs")
builder.add_edge(START, "check_database")
builder.add_edge(START, "check_metrics")


#Fan-in: Wait for all three nodes
builder.add_edge(
    ["analyze_logs", "check_database", "check_metrics"],
    "generate_report"
)


#End workflow
builder.add_edge("generate_report", END)


#Compile graph
graph = builder.compile()


#Initial state
initial_state: InvestigationState = {
    "incident_id": "INC-105",
    "logs": [
        "Database connection timeout",
        "Request failed",
        "Connection pool exhausted"
    ],
    "log_findings": "",
    "database_findings": "",
    "metrics_findings": "",
    "final_report": ""
}


#Execute graph
result = graph.invoke(initial_state)


#Display report
print("\n========== FINAL REPORT ==========")
print(result["final_report"])
