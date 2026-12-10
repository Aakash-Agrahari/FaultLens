from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class RegisteredTool:
    """Represents a registered FaultLens tool."""

    name: str
    description: str
    parameters: dict[str, Any]
    function: Callable

    # Execution safety metadata.
    read_only: bool = True
    requires_approval: bool = False
    timeout_seconds: float = 10.0


class ToolRegistry:
    """
    Central registry for tools available to FaultLens AI agents.

    Stores provider-neutral tool definitions, executable functions,
    and execution-safety metadata.
    """

    def __init__(self):
        self._tools: dict[str, RegisteredTool] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        function: Callable,
        read_only: bool = True,
        requires_approval: bool = False,
        timeout_seconds: float = 10.0,
    ) -> None:
        """Register a new tool."""

        if not isinstance(name, str) or not name.strip():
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

        if not isinstance(read_only, bool):
            raise ValueError("read_only must be a boolean.")

        if not isinstance(requires_approval, bool):
            raise ValueError(
                "requires_approval must be a boolean."
            )

        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or timeout_seconds <= 0
        ):
            raise ValueError(
                "timeout_seconds must be a positive number."
            )

        if not isinstance(description, str):
            raise ValueError("Tool description must be a string.")

        self._tools[name] = RegisteredTool(
            name=name,
            description=description,
            parameters=deepcopy(parameters),
            function=function,
            read_only=read_only,
            requires_approval=requires_approval,
            timeout_seconds=float(timeout_seconds),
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
        Return provider-neutral definitions.

        Execution-safety metadata is deliberately excluded
        from definitions sent to the LLM.
        """

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": deepcopy(tool.parameters),
            }
            for tool in self._tools.values()
        ]

    def get_tool_names(self) -> list[str]:
        """Return registered tool names."""

        return list(self._tools.keys())

    def has_tool(self, name: str) -> bool:
        """Check whether a tool exists."""

        return name in self._tools

    def count(self) -> int:
        """Return the number of registered tools."""

        return len(self._tools)
