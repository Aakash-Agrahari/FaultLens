from dataclasses import dataclass
from typing import Any, Callable
import copy


@dataclass
class RegisteredTool:
    """Represents a tool registered with FaultLens."""

    name: str
    description: str
    parameters: dict[str, Any]
    function: Callable


class ToolRegistry:
    """
    Central registry for tools available to FaultLens AI agents.

    Stores tool definitions and their executable Python functions.
    """

    def __init__(self):
        self._tools: dict[str, RegisteredTool] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        function: Callable,
    ) -> None:
        """Register a new tool."""

        if not name or not name.strip():
            raise ValueError("Tool name cannot be empty.")

        if name in self._tools:
            raise ValueError(
                f"Tool '{name}' is already registered."
            )

        if not callable(function):
            raise ValueError(
                f"Tool '{name}' must have a callable function."
            )

        if not isinstance(parameters, dict):
            raise ValueError(
                "Tool parameters must be a dictionary."
            )

        self._tools[name] = RegisteredTool(
            name=name,
            description=description,
            parameters=copy.deepcopy(parameters),
            function=function,
        )

    def get_tool(self, name: str) -> RegisteredTool:
        """Retrieve a registered tool by name."""

        tool = self._tools.get(name)

        if tool is None:
            raise KeyError(
                f"Tool '{name}' is not registered."
            )

        return tool

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        """
        Return tool definitions in a provider-neutral format.

        These definitions can be converted into Groq or Gemini
        formats by their respective provider adapters.
        """

        definitions = []

        for tool in self._tools.values():
            definitions.append(
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": copy.deepcopy(tool.parameters),
                }
            )

        return definitions

    def get_tool_names(self) -> list[str]:
        """Return the names of all registered tools."""

        return list(self._tools.keys())

    def has_tool(self, name: str) -> bool:
        """Check whether a tool is registered."""

        return name in self._tools

    def count(self) -> int:
        """Return the number of registered tools."""

        return len(self._tools)
