
from typing import TypedDict

from langgraph.graph import StateGraph, START, END


#Define graph state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    analysis: str
    database_status: str
    final_report: str


#Define graph nodes
def analyze_logs(state: InvestigationState):

    print("Analyzing application logs...")

    analysis = "Database connection timeout detected"

    return {
        "analysis": analysis
    }


def check_database(state: InvestigationState):

    print("Checking database health...")

    database_status = "Connection pool exhausted"

    return {
        "database_status": database_status
    }


def generate_report(state: InvestigationState):

    print("Generating final investigation report...")

    report = (
        f"Incident: {state['incident_id']}\n"
        f"Log Analysis: {state['analysis']}\n"
        f"Database Status: {state['database_status']}"
    )

    return {
        "final_report": report
    }


#Build graph
builder = StateGraph(InvestigationState)

builder.add_node("analyze_logs", analyze_logs)
builder.add_node("check_database", check_database)
builder.add_node("generate_report", generate_report)

builder.add_edge(START, "analyze_logs")
builder.add_edge("analyze_logs", "check_database")
builder.add_edge("check_database", "generate_report")
builder.add_edge("generate_report", END)

graph = builder.compile()


#Initial state
initial_state = {
    "incident_id": "INC-111",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted"
    ],
    "analysis": "",
    "database_status": "",
    "final_report": ""
}


#Stream node updates
print("\n========== STREAMING: UPDATES ==========\n")

for update in graph.stream(initial_state, stream_mode="updates"):

    for node_name, node_output in update.items():

        print(f"Node completed: {node_name}")
        print("Node output:", node_output)
        print("--------------------------------")


#Stream complete state
print("\n========== STREAMING: VALUES ==========\n")

for state in graph.stream(initial_state, stream_mode="values"):

    print("Current State:")
    print(state)
    print("--------------------------------")


#Final result
print("\n========== FINAL RESULT ==========\n")

result = graph.invoke(initial_state)

print(result["final_report"])
