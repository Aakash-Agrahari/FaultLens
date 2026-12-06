from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command


#Define state
class InvestigationState(TypedDict):
    incident_id: str
    root_cause: str
    recommendation: str
    approved: bool
    execution_status: str


#Investigate incident
def investigate(state: InvestigationState):
    print("\nInvestigating incident...")

    return {
        "root_cause": "Database connection pool exhausted",
        "recommendation": "Restart database service"
    }


#Request human approval
def request_approval(state: InvestigationState):
    print("\nWaiting for human approval...")

    decision = interrupt({
        "incident_id": state["incident_id"],
        "root_cause": state["root_cause"],
        "recommended_action": state["recommendation"],
        "question": "Do you approve this remediation?"
    })

    return {
        "approved": decision["approved"]
    }


#Execute remediation if approved
def execute_remediation(state: InvestigationState):
    if state["approved"]:
        print("\nRemediation approved.")
        print("Simulating database service restart...")

        return {
            "execution_status": "approved_and_simulated"
        }

    print("\nRemediation rejected.")

    return {
        "execution_status": "rejected"
    }


#Build graph
builder = StateGraph(InvestigationState)

builder.add_node("investigate", investigate)
builder.add_node("request_approval", request_approval)
builder.add_node("execute_remediation", execute_remediation)

builder.add_edge(START, "investigate")
builder.add_edge("investigate", "request_approval")
builder.add_edge("request_approval", "execute_remediation")
builder.add_edge("execute_remediation", END)


#Add checkpointer
memory = InMemorySaver()

graph = builder.compile(checkpointer=memory)


#Configure thread
config = {
    "configurable": {
        "thread_id": "INC-107"
    }
}


#Initial state
initial_state: InvestigationState = {
    "incident_id": "INC-107",
    "root_cause": "",
    "recommendation": "",
    "approved": False,
    "execution_status": "pending"
}


#Start workflow
print("Starting investigation...")

result = graph.invoke(initial_state, config=config)


#Inspect interrupt
if graph.get_state(config).interrupts:
    print("\n========== HUMAN APPROVAL REQUIRED ==========")

    interrupt_data = graph.get_state(config).interrupts[0].value

    print("Incident:", interrupt_data["incident_id"])
    print("Root Cause:", interrupt_data["root_cause"])
    print("Recommendation:", interrupt_data["recommended_action"])
    print("Question:", interrupt_data["question"])

    # Offline simulation of a human decision
    human_decision = {
        "approved": False # Change to True to simulate approval
    }

    print("\nHuman decision:", human_decision)


    #Resume workflow
    result = graph.invoke(
        Command(resume=human_decision),
        config=config
    )


#Display final result
print("\n========== FINAL RESULT ==========")
print("Approval:", result["approved"])
print("Execution Status:", result["execution_status"])
