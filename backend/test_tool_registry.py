
from app.ai.tools.tool_registry import ToolRegistry


def search_logs(keyword: str):
    return {
        "keyword": keyword,
        "matches": ["Database timeout detected"]
    }


def test_tool_registry():

    registry = ToolRegistry()

    parameters = {
        "type": "object",
        "properties": {
            "keyword": {
                "type": "string"
            }
        },
        "required": ["keyword"]
    }

    # Test 1: Register a tool
    registry.register(
        name="search_logs",
        description="Search incident logs.",
        parameters=parameters,
        function=search_logs,
    )

    assert registry.count() == 1
    print("TEST 1 PASSED: Tool registered.")

    # Test 2: Retrieve the tool
    tool = registry.get_tool("search_logs")

    assert tool.name == "search_logs"
    assert tool.function is search_logs
    print("TEST 2 PASSED: Tool retrieved.")

    # Test 3: Check tool existence
    assert registry.has_tool("search_logs")
    assert not registry.has_tool("unknown_tool")

    print("TEST 3 PASSED: Tool existence checked.")

    # Test 4: Get provider-neutral definitions
    definitions = registry.get_tool_definitions()

    assert len(definitions) == 1
    assert definitions[0]["name"] == "search_logs"
    assert definitions[0]["description"] == "Search incident logs."

    print("TEST 4 PASSED: Tool definitions generated.")

    # Test 5: Retrieve tool names
    names = registry.get_tool_names()

    assert names == ["search_logs"]

    print("TEST 5 PASSED: Tool names retrieved.")

    # Test 6: Prevent duplicate registration
    try:
        registry.register(
            name="search_logs",
            description="Duplicate tool",
            parameters=parameters,
            function=search_logs,
        )
        raise AssertionError("Duplicate registration was allowed.")

    except ValueError:
        print("TEST 6 PASSED: Duplicate registration prevented.")

    # Test 7: Handle unknown tools
    try:
        registry.get_tool("unknown_tool")
        raise AssertionError("Unknown tool was retrieved.")

    except KeyError:
        print("TEST 7 PASSED: Unknown tool rejected.")

    print("\nAll Tool Registry tests passed!")


if __name__ == "__main__":
    test_tool_registry()
