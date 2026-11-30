import json
from typing import Any

from app.ai.providers.base import ToolCall


def convert_tools_to_groq_format(
    tools: list[dict[str, Any]] | None,
) -> list[dict[str, Any]] | None:
    """Convert FaultLens tool definitions to Groq/OpenAI format."""

    if not tools:
        return None

    converted_tools = []

    for tool in tools:
        converted_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get(
                        "parameters",
                        {
                            "type": "object",
                            "properties": {},
                        },
                    ),
                },
            }
        )

    return converted_tools


def parse_groq_tool_calls(
    raw_tool_calls: list[Any] | None,
) -> list[ToolCall]:
    """Convert Groq tool-call responses into FaultLens ToolCall objects."""

    if not raw_tool_calls:
        return []

    parsed_tool_calls = []

    for raw_call in raw_tool_calls:
        function = raw_call.function

        raw_arguments = function.arguments

        if isinstance(raw_arguments, str):
            arguments = json.loads(raw_arguments)
        elif isinstance(raw_arguments, dict):
            arguments = raw_arguments
        else:
            arguments = {}

        parsed_tool_calls.append(
            ToolCall(
                id=raw_call.id,
                name=function.name,
                arguments=arguments,
            )
        )

    return parsed_tool_calls
