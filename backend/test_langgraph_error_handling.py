from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy


#Define graph state
class InvestigationState(TypedDict):
    incident_id: str
    database_status: str
    investigation_status: str
    error_message: str


#Simulate a temporary failure
attempt_counter = {
    "count": 0
}


def check_database(state: InvestigationState):

    attempt_counter["count"] += 1

    current_attempt = attempt_counter["count"]

    print(f"\nChecking database. Attempt: {current_attempt}")

    # Simulate temporary failures on first two attempts
    if current_attempt < 3:
        print("Temporary database connection failure.")

        raise ConnectionError("Database temporarily unavailable")

    print("Database connection successful.")

    return {
        "database_status": "healthy"
    }


#Handle investigation result
def complete_investigation(state: InvestigationState):

    print("\nInvestigation completed successfully.")

    return {
        "investigation_status": "completed",
        "error_message": ""
    }


#Build graph with retry policy
builder = StateGraph(InvestigationState)

builder.add_node(
    "check_database",
    check_database,
    retry_policy=RetryPolicy(
        max_attempts=3,
        initial_interval=0
    )
)

builder.add_node(
    "complete_investigation",
    complete_investigation
)

builder.add_edge(START, "check_database")

builder.add_edge(
    "check_database",
    "complete_investigation"
)

builder.add_edge("complete_investigation", END)

graph = builder.compile()


#Execute graph safely
initial_state = {
    "incident_id": "INC-113",
    "database_status": "",
    "investigation_status": "started",
    "error_message": ""
}

print("========== STARTING INVESTIGATION ==========")

try:

    result = graph.invoke(initial_state)

    print("\n========== FINAL RESULT ==========")

    print("Incident:", result["incident_id"])
    print("Database Status:", result["database_status"])
    print("Investigation Status:", result["investigation_status"])

except Exception as error:

    print("\n========== INVESTIGATION FAILED ==========")

    print("Error:", str(error))

    print("Total Attempts:", attempt_counter["count"])
