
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



def test_tool_safety_metadata_defaults():
    registry = ToolRegistry()

    registry.register(
        name="search_logs",
        description="Search logs.",
        parameters={"type": "object", "properties": {}},
        function=search_logs,
    )

    tool = registry.get_tool("search_logs")

    assert tool.read_only is True
    assert tool.requires_approval is False
    assert tool.timeout_seconds == 10.0


def test_tool_safety_metadata_custom_values():
    registry = ToolRegistry()

    registry.register(
        name="restart_service",
        description="Restart a service.",
        parameters={"type": "object", "properties": {}},
        function=search_logs,
        read_only=False,
        requires_approval=True,
        timeout_seconds=30,
    )

    tool = registry.get_tool("restart_service")

    assert tool.read_only is False
    assert tool.requires_approval is True
    assert tool.timeout_seconds == 30.0


def test_safety_metadata_not_exposed_to_llm():
    registry = ToolRegistry()

    registry.register(
        name="restart_service",
        description="Restart a service.",
        parameters={"type": "object", "properties": {}},
        function=search_logs,
        read_only=False,
        requires_approval=True,
    )

    definition = registry.get_tool_definitions()[0]

    assert "read_only" not in definition
    assert "requires_approval" not in definition
    assert "timeout_seconds" not in definition


def test_invalid_timeout_rejected():
    registry = ToolRegistry()

    try:
        registry.register(
            name="search_logs",
            description="Search logs.",
            parameters={"type": "object", "properties": {}},
            function=search_logs,
            timeout_seconds=0,
        )
        assert False, "Invalid timeout was accepted."
    except ValueError:
        pass



if __name__ == "__main__":
    test_tool_registry()
