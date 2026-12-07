from typing import TypedDict

from langgraph.graph import StateGraph, START, END


#Define the parent graph state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    log_findings: str
    database_findings: str
    final_report: str


#Define the log subgraph
class LogState(TypedDict):
    logs: list[str]
    log_findings: str


def analyze_logs(state: LogState):

    print("\n[Log Subgraph] Analyzing application logs...")

    findings = []

    for log in state["logs"]:

        if "timeout" in log.lower():
            findings.append("Database connection timeout detected")

        if "error" in log.lower():
            findings.append("Application error detected")

    if not findings:
        findings.append("No known log patterns detected")

    return {
        "log_findings": ", ".join(findings)
    }


log_builder = StateGraph(LogState)

log_builder.add_node("analyze_logs", analyze_logs)

log_builder.add_edge(START, "analyze_logs")
log_builder.add_edge("analyze_logs", END)

log_subgraph = log_builder.compile()


#Define the database subgraph
class DatabaseState(TypedDict):
    logs: list[str]
    database_findings: str


def check_database(state: DatabaseState):

    print("\n[Database Subgraph] Checking database evidence...")

    if any(
        "connection pool exhausted" in log.lower()
        for log in state["logs"]
    ):
        findings = "Database connection pool exhausted"

    else:
        findings = "No connection pool exhaustion detected"

    return {
        "database_findings": findings
    }


database_builder = StateGraph(DatabaseState)

database_builder.add_node("check_database", check_database)

database_builder.add_edge(START, "check_database")
database_builder.add_edge("check_database", END)

database_subgraph = database_builder.compile()


#Define parent graph nodes
def run_log_subgraph(state: InvestigationState):

    result = log_subgraph.invoke({
        "logs": state["logs"],
        "log_findings": ""
    })

    return {
        "log_findings": result["log_findings"]
    }


def run_database_subgraph(state: InvestigationState):

    result = database_subgraph.invoke({
        "logs": state["logs"],
        "database_findings": ""
    })

    return {
        "database_findings": result["database_findings"]
    }


def generate_report(state: InvestigationState):

    print("\n[Parent Graph] Generating final report...")

    report = (
        f"Incident ID: {state['incident_id']}\n"
        f"Log Findings: {state['log_findings']}\n"
        f"Database Findings: {state['database_findings']}"
    )

    return {
        "final_report": report
    }


#Build the parent graph
builder = StateGraph(InvestigationState)

builder.add_node("log_analysis", run_log_subgraph)
builder.add_node("database_analysis", run_database_subgraph)
builder.add_node("generate_report", generate_report)

builder.add_edge(START, "log_analysis")
builder.add_edge("log_analysis", "database_analysis")
builder.add_edge("database_analysis", "generate_report")
builder.add_edge("generate_report", END)

graph = builder.compile()


#Execute the parent graph
initial_state = {
    "incident_id": "INC-112",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted",
        "Application error"
    ],
    "log_findings": "",
    "database_findings": "",
    "final_report": ""
}

result = graph.invoke(initial_state)


#Display final result
print("\n========== FINAL INVESTIGATION ==========")

print(result["final_report"])
