from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.store.memory import InMemoryStore


#MAIN INVESTIGATION STATE
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]

    rule_findings: str
    log_findings: str
    database_findings: str

    previous_incidents: list[dict]

    root_cause: str
    recommendation: str
    final_report: str


#CREATE LONG-TERM MEMORY
store = InMemoryStore()

namespace = ("faultlens", "incident_history")

store.put(
    namespace,
    "INC-101",
    {
        "root_cause": "Database connection pool exhausted",
        "symptoms": [
            "Database connection timeout",
            "Connection pool exhausted"
        ],
        "resolution": "Increase connection pool capacity"
    }
)

store.put(
    namespace,
    "INC-102",
    {
        "root_cause": "Database connectivity issue",
        "symptoms": [
            "Database connection timeout",
            "Request failed"
        ],
        "resolution": "Check database connectivity"
    }
)


#RULE-BASED CHECKS
def rule_based_checks(state: InvestigationState):

    print("\n[Main Graph] Running rule-based checks...")

    findings = []

    for log in state["logs"]:

        if "timeout" in log.lower():
            findings.append("Timeout pattern detected")

        if "connection pool exhausted" in log.lower():
            findings.append("Connection pool exhaustion detected")

        if "application error" in log.lower():
            findings.append("Application error detected")

    if not findings:
        findings.append("No known patterns detected")

    return {
        "rule_findings": ", ".join(findings)
    }


#LOG ANALYSIS SUBGRAPH
class LogState(TypedDict):
    logs: list[str]
    log_findings: str


def analyze_logs(state: LogState):

    print("\n[Log Subgraph] Analyzing application logs...")

    findings = []

    for log in state["logs"]:

        if "timeout" in log.lower():
            findings.append("Database timeout detected")

        if "error" in log.lower():
            findings.append("Application error detected")

    if not findings:
        findings.append("No log anomalies detected")

    return {
        "log_findings": ", ".join(findings)
    }


log_builder = StateGraph(LogState)

log_builder.add_node("analyze_logs", analyze_logs)

log_builder.add_edge(START, "analyze_logs")
log_builder.add_edge("analyze_logs", END)

log_subgraph = log_builder.compile()


def run_log_subgraph(state: InvestigationState):

    result = log_subgraph.invoke({
        "logs": state["logs"],
        "log_findings": ""
    })

    return {
        "log_findings": result["log_findings"]
    }


#DATABASE ANALYSIS SUBGRAPH
class DatabaseState(TypedDict):
    logs: list[str]
    database_findings: str


def analyze_database(state: DatabaseState):

    print("\n[Database Subgraph] Checking database evidence...")

    logs = [log.lower() for log in state["logs"]]

    if any("connection pool exhausted" in log for log in logs):

        findings = "Database connection pool exhausted"

    elif any("timeout" in log for log in logs):

        findings = "Database connection timeout detected"

    else:

        findings = "No database issue detected"

    return {
        "database_findings": findings
    }


database_builder = StateGraph(DatabaseState)

database_builder.add_node(
    "analyze_database",
    analyze_database
)

database_builder.add_edge(START, "analyze_database")
database_builder.add_edge("analyze_database", END)

database_subgraph = database_builder.compile()


def run_database_subgraph(state: InvestigationState):

    result = database_subgraph.invoke({
        "logs": state["logs"],
        "database_findings": ""
    })

    return {
        "database_findings": result["database_findings"]
    }


#RETRIEVE HISTORICAL INCIDENTS
def retrieve_history(state: InvestigationState):

    print("\n[Main Graph] Retrieving historical incidents...")

    memories = store.search(namespace)

    current_logs = [
        log.lower() for log in state["logs"]
    ]

    matches = []

    for memory in memories:

        symptoms = memory.value.get("symptoms", [])

        if any(
            symptom.lower() in current_logs
            for symptom in symptoms
        ):

            matches.append({
                "incident_id": memory.key,
                "root_cause": memory.value["root_cause"],
                "resolution": memory.value["resolution"]
            })

    print("Historical incidents found:", len(matches))

    return {
        "previous_incidents": matches
    }


#COMBINE INVESTIGATION FINDINGS
def combine_findings(state: InvestigationState):

    print("\n[Main Graph] Combining investigation findings...")

    database_finding = state["database_findings"]

    if "pool exhausted" in database_finding.lower():

        root_cause = "Database connection pool exhausted"

        recommendation = "Review and increase database connection pool capacity"

    elif "timeout" in database_finding.lower():

        root_cause = "Database connection timeout"

        recommendation = "Check database connectivity and response times"

    elif state["previous_incidents"]:

        root_cause = state["previous_incidents"][0]["root_cause"]

        recommendation = state["previous_incidents"][0]["resolution"]

    else:

        root_cause = "Root cause not determined"

        recommendation = "Collect additional evidence"

    return {
        "root_cause": root_cause,
        "recommendation": recommendation
    }


#GENERATE FINAL REPORT
def generate_report(state: InvestigationState):

    print("\n[Main Graph] Generating final report...")

    report = f"""
========== FAULTLENS INVESTIGATION ==========

Incident ID:
{state['incident_id']}

Rule-Based Findings:
{state['rule_findings']}

Log Analysis:
{state['log_findings']}

Database Analysis:
{state['database_findings']}

Historical Incidents Found:
{len(state['previous_incidents'])}

Root Cause:
{state['root_cause']}

Recommendation:
{state['recommendation']}

=============================================
"""

    return {
        "final_report": report
    }


#BUILD MAIN LANGGRAPH
builder = StateGraph(InvestigationState)

builder.add_node("rule_based_checks", rule_based_checks)

builder.add_node("log_analysis", run_log_subgraph)

builder.add_node("database_analysis", run_database_subgraph)

builder.add_node("retrieve_history", retrieve_history)

builder.add_node("combine_findings", combine_findings)

builder.add_node("generate_report", generate_report)


# Workflow edges

builder.add_edge(START, "rule_based_checks")

# Execute both analysis subgraphs after rule checks.
builder.add_edge(
    "rule_based_checks",
    ["log_analysis", "database_analysis"]
)

# Wait for both analysis branches before continuing.
builder.add_edge(
    ["log_analysis", "database_analysis"],
    "retrieve_history"
)

builder.add_edge("retrieve_history", "combine_findings")

builder.add_edge("combine_findings", "generate_report")

builder.add_edge("generate_report", END)


graph = builder.compile()


#EXECUTE INVESTIGATION
initial_state = {
    "incident_id": "INC-114",

    "logs": [
        "Database connection timeout",
        "Connection pool exhausted",
        "Application error"
    ],

    "rule_findings": "",
    "log_findings": "",
    "database_findings": "",

    "previous_incidents": [],

    "root_cause": "",
    "recommendation": "",
    "final_report": ""
}


print("========== STARTING FAULTLENS ==========")

result = graph.invoke(initial_state)


#DISPLAY FINAL RESULT
print(result["final_report"])
