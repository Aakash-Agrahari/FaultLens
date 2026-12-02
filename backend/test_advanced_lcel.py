from langchain_core.runnables import (
    RunnableParallel,
    RunnablePassthrough,
    RunnableLambda,
)


# STEP 1: Define the input
incident = "Database connection timeout"

# STEP 2: Create independent operations
parallel_chain = RunnableParallel(
    original=RunnablePassthrough(),

    uppercase=RunnableLambda(
        lambda text: text.upper()
    ),

    character_count=RunnableLambda(
        lambda text: len(text)
    ),
)

# STEP 3: Execute the parallel pipeline
result = parallel_chain.invoke(incident)

assert result["original"] == incident

assert result["uppercase"] == (
    "DATABASE CONNECTION TIMEOUT"
)

assert result["character_count"] == len(incident)

print("TEST 1 PASSED: RunnableParallel executed.")

print("Original:", result["original"])
print("Uppercase:", result["uppercase"])
print("Character count:", result["character_count"])


# STEP 4: Test RunnablePassthrough
passthrough_chain = RunnablePassthrough()

passthrough_result = passthrough_chain.invoke(
    incident
)

assert passthrough_result == incident

print("\nTEST 2 PASSED: RunnablePassthrough preserved input.")


# STEP 5: Test RunnablePassthrough.assign()
assign_chain = RunnablePassthrough.assign(
    character_count=RunnableLambda(
        lambda data: len(data["incident"])
    ),

    uppercase=RunnableLambda(
        lambda data: data["incident"].upper()
    ),
)

input_data = {
    "incident": incident,
    "incident_id": 101,
}

assigned_result = assign_chain.invoke(input_data)

assert assigned_result["incident"] == incident
assert assigned_result["incident_id"] == 101
assert assigned_result["character_count"] == len(incident)
assert assigned_result["uppercase"] == incident.upper()

print("\nTEST 3 PASSED: RunnablePassthrough.assign() added fields.")

print("\nFinal output:")
print(assigned_result)

print("\nAll Advanced LCEL tests passed!")
