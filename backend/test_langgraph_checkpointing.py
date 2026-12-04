from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


#Define state
class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    analysis: str
    status: str


#First node
def analyze_logs(state: InvestigationState):
    print("\nAnalyzing incident logs...")

    analysis = " | ".join(state["logs"])

    return {
        "analysis": analysis,
        "status": "analysis_completed"
    }


#Second node
def generate_report(state: InvestigationState):
    print("\nGenerating investigation report...")

    report = (
        f"Incident ID: {state['incident_id']}\n"
        f"Analysis: {state['analysis']}"
    )

    return {
        "analysis": report,
        "status": "completed"
    }


#Build graph
builder = StateGraph(InvestigationState)

builder.add_node("analyze_logs", analyze_logs)
builder.add_node("generate_report", generate_report)

builder.add_edge(START, "analyze_logs")
builder.add_edge("analyze_logs", "generate_report")
builder.add_edge("generate_report", END)


#Create in-memory checkpointer
memory = InMemorySaver()


#Compile graph with checkpointing
graph = builder.compile(checkpointer=memory)


#Define thread ID
config = {
    "configurable": {
        "thread_id": "INC-106"
    }
}


#Initial state
initial_state: InvestigationState = {
    "incident_id": "INC-106",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted"
    ],
    "analysis": "",
    "status": "started"
}


#Execute graph
result = graph.invoke(initial_state, config=config)


#Retrieve saved state
saved_state = graph.get_state(config)


#Display results
print("\n========== FINAL REPORT ==========")
print(result["analysis"])

print("\n========== SAVED CHECKPOINT ==========")
print("Thread ID:", config["configurable"]["thread_id"])
print("Saved Status:", saved_state.values["status"])
print("Saved Incident:", saved_state.values["incident_id"])
print("Checkpoint ID:", saved_state.config["configurable"]["checkpoint_id"])
