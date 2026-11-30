from app.ai.tools.search_logs import search_incident_logs


# Step 1: Collect tools that would be provided to a model.
tools = [
    search_incident_logs
]


# Step 2: Inspect the tools.
for tool in tools:

    print("=" * 50)
    print("Tool name:", tool.name)
    print("Tool description:", tool.description)

    print("\nTool argument schema:")
    print(tool.args)

    print("\nTool call schema:")
    print(tool.tool_call_schema)


# Step 3: Explain the binding concept.
print("\nThese tool definitions are what we would")
print("provide to a chat model using bind_tools().")

print("\nExample:")
print("model_with_tools = model.bind_tools(tools)")