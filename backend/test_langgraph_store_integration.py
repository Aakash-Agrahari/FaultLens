from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.store.memory import InMemoryStore



#Define the graph state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    previous_incidents: list[dict]
    investigation_result: str


#Create and populate long-term memory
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


#Node: Retrieve previous incidents

def retrieve_previous_incidents(state: InvestigationState):

    print("\nRetrieving previous incident history...")

    memories = store.search(namespace)

    current_logs = [
        log.lower() for log in state["logs"]
    ]

    matched_incidents = []

    for memory in memories:

        symptoms = memory.value.get("symptoms", [])

        matched = any(
            symptom.lower() in current_logs
            for symptom in symptoms
        )

        if matched:
            matched_incidents.append({
                "incident_id": memory.key,
                "root_cause": memory.value["root_cause"],
                "resolution": memory.value["resolution"]
            })

    print("Historical incidents found:", len(matched_incidents))

    return {
        "previous_incidents": matched_incidents
    }


#Node: Analyze current incident
def analyze_current_incident(state: InvestigationState):

    print("\nAnalyzing current incident...")

    if state["previous_incidents"]:

        print("Using historical investigation findings...")

        result = (
            "Historical incidents with matching symptoms were found.\n"
        )

        for incident in state["previous_incidents"]:
            result += (
                f"\nPrevious Incident: {incident['incident_id']}"
                f"\nRoot Cause: {incident['root_cause']}"
                f"\nPrevious Resolution: {incident['resolution']}\n"
            )

    else:

        result = "No matching historical incidents found."

    result += "\nCurrent logs: " + ", ".join(state["logs"])

    return {
        "investigation_result": result
    }


#Build the LangGraph workflow
builder = StateGraph(InvestigationState)

builder.add_node(
    "retrieve_previous_incidents",
    retrieve_previous_incidents
)

builder.add_node(
    "analyze_current_incident",
    analyze_current_incident
)

builder.add_edge(START, "retrieve_previous_incidents")

builder.add_edge(
    "retrieve_previous_incidents",
    "analyze_current_incident"
)

builder.add_edge("analyze_current_incident", END)

graph = builder.compile()


#Run the investigation
initial_state = {
    "incident_id": "INC-103",
    "logs": [
        "Database connection timeout",
        "Request failed"
    ],
    "previous_incidents": [],
    "investigation_result": ""
}

result = graph.invoke(initial_state)


#Display the result
print("\n========== INVESTIGATION RESULT ==========")

print("Incident ID:", result["incident_id"])

print("\nHistorical Findings:")

for incident in result["previous_incidents"]:
    print("\nPrevious Incident:", incident["incident_id"])
    print("Root Cause:", incident["root_cause"])
    print("Resolution:", incident["resolution"])

print("\nFinal Investigation:")
print(result["investigation_result"])
