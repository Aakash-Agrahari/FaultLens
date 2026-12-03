from typing import TypedDict


class InvestigationState(TypedDict):
    incident_id: str
    logs: list[str]
    analysis: str
    status: str


state: InvestigationState = {
    "incident_id": "INC-101",
    "logs": [
        "Database connection timeout",
        "Connection pool exhausted"
    ],
    "analysis": "",
    "status": "started"
}

print("Incident ID:", state["incident_id"])
print("Logs:", state["logs"])
print("Status:", state["status"])
