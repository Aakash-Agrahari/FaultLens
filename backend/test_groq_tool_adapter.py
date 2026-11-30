
from types import SimpleNamespace

from app.ai.providers.tool_adapter import (
    convert_tools_to_groq_format,
    parse_groq_tool_calls,
)


# -----------------------------------
# TEST 1: Tool definition conversion
# -----------------------------------

faultlens_tools = [
    {
        "name": "search_incident_logs",
        "description": "Search incident logs.",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string"
                }
            },
            "required": ["keyword"],
        },
    }
]

groq_tools = convert_tools_to_groq_format(faultlens_tools)

assert groq_tools[0]["type"] == "function"
assert groq_tools[0]["function"]["name"] == "search_incident_logs"
assert groq_tools[0]["function"]["parameters"]["required"] == ["keyword"]

print("TEST 1 PASSED: Tool definitions converted.")


# -----------------------------------
# TEST 2: Empty tools
# -----------------------------------

assert convert_tools_to_groq_format(None) is None
assert convert_tools_to_groq_format([]) is None

print("TEST 2 PASSED: Empty tool handling.")


# -----------------------------------
# TEST 3: Parse simulated Groq tool call
# -----------------------------------

simulated_call = SimpleNamespace(
    id="call_001",
    function=SimpleNamespace(
        name="search_incident_logs",
        arguments='{"keyword": "timeout"}',
    ),
)

parsed_calls = parse_groq_tool_calls([simulated_call])

assert len(parsed_calls) == 1
assert parsed_calls[0].id == "call_001"
assert parsed_calls[0].name == "search_incident_logs"
assert parsed_calls[0].arguments == {"keyword": "timeout"}

print("TEST 3 PASSED: Tool-call response parsed.")


# -----------------------------------
# TEST 4: Empty tool-call response
# -----------------------------------

assert parse_groq_tool_calls(None) == []
assert parse_groq_tool_calls([]) == []

print("TEST 4 PASSED: Empty tool-call response.")


# -----------------------------------
# TEST 5: Multiple tool calls
# -----------------------------------

second_call = SimpleNamespace(
    id="call_002",
    function=SimpleNamespace(
        name="search_incident_logs",
        arguments='{"keyword": "database"}',
    ),
)

multiple_calls = parse_groq_tool_calls(
    [simulated_call, second_call]
)

assert len(multiple_calls) == 2
assert multiple_calls[1].arguments == {"keyword": "database"}

print("TEST 5 PASSED: Multiple tool calls.")


print("\nAll Groq tool adapter tests passed.")
