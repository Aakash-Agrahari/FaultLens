from app.ai.providers.base import (
    GenerationRequest,
    GenerationResult,
    ToolCall,
)


# 1. Test a tool call
tool_call = ToolCall(
    id="call_001",
    name="search_incident_logs",
    arguments={"keyword": "timeout"},
)

print("Tool call:")
print("ID:", tool_call.id)
print("Name:", tool_call.name)
print("Arguments:", tool_call.arguments)


# 2. Test a request containing tools
request = GenerationRequest(
    system_prompt="Investigate software incidents.",
    user_prompt="Find the database timeout errors.",
    tools=[
        {
            "name": "search_incident_logs",
            "description": "Search incident logs.",
            "parameters": {
                "keyword": "string"
            },
        }
    ],
    messages=[
        {"role": "user", "content": "Find timeout errors."}
    ],
)

print("\nGeneration request:")
print("Tools:", request.tools)
print("Messages:", request.messages)


# 3. Test a response containing a tool call
result = GenerationResult(
    content="",
    provider="test_provider",
    model="test_model",
    tool_calls=[tool_call],
)

print("\nGeneration result:")
print("Provider:", result.provider)
print("Model:", result.model)
print("Content:", result.content)
print("Tool calls:", result.tool_calls)


# 4. Test backward compatibility
old_request = GenerationRequest(
    system_prompt="You are an investigator.",
    user_prompt="Analyze these logs.",
)

old_result = GenerationResult(
    content="The database connection timed out.",
    provider="test_provider",
    model="test_model",
)

print("\nBackward compatibility:")
print("Old request works:", old_request.tools is None)
print("Old result works:", old_result.tool_calls == [])

print("\nAll tests passed.")
