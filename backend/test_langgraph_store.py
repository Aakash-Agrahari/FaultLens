from langgraph.store.memory import InMemoryStore


#Create an in-memory store
store = InMemoryStore()


#Define a namespace
namespace = ("faultlens", "incident_history")


#Save information about a previous incident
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
        "root_cause": "Database connection timeout",
        "symptoms": [
            "Database connection timeout",
            "Request failed"
        ],
        "resolution": "Check database connectivity"
    }
)


#Retrieve one incident
incident = store.get(namespace, "INC-101")

print("========== RETRIEVED INCIDENT ==========")

if incident:
    print("Root Cause:", incident.value["root_cause"])
    print("Symptoms:", incident.value["symptoms"])
    print("Resolution:", incident.value["resolution"])


#Search memories in the namespace
memories = store.search(namespace)

print("\n========== ALL SAVED MEMORIES ==========")

for memory in memories:
    print("\nMemory ID:", memory.key)
    print("Root Cause:", memory.value["root_cause"])
    print("Resolution:", memory.value["resolution"])


#Check whether a specific incident exists
existing = store.get(namespace, "INC-101")

print("\n========== MEMORY CHECK ==========")

if existing:
    print("Previous investigation found.")
else:
    print("No previous investigation found.")
