import inspect
from dataclasses import dataclass
from typing import Any

from app.ai.providers.base import ToolCall
from app.ai.tools.tool_registry import ToolRegistry


@dataclass
class ToolExecutionResult:
    """Standard result returned after executing a tool."""

    tool_call_id: str
    tool_name: str
    success: bool
    result: Any = None
    error: str | None = None


class ToolExecutor:
    """
    Executes only tools explicitly registered in FaultLens.

    Supports both synchronous and asynchronous Python functions.
    """

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    async def execute(
        self,
        tool_call: ToolCall,
    ) -> ToolExecutionResult:
        """Validate and execute one requested tool."""

        # 1. Validate the tool-call structure.
        if not isinstance(tool_call.arguments, dict):
            return ToolExecutionResult(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                success=False,
                error="Tool arguments must be a dictionary.",
            )

        # 2. Find the tool in the registry.
        try:
            tool = self.registry.get_tool(tool_call.name)
        except KeyError:
            return ToolExecutionResult(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                success=False,
                error=f"Tool '{tool_call.name}' is not registered.",
            )

        # 3. Validate arguments against the function signature.
        try:
            inspect.signature(tool.function).bind(
                **tool_call.arguments
            )
        except (TypeError, ValueError) as exc:
            return ToolExecutionResult(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                success=False,
                error=f"Invalid tool arguments: {exc}",
            )

        # 4. Execute the registered function.
        try:
            execution_result = tool.function(
                **tool_call.arguments
            )

            # Support asynchronous tools too.
            if inspect.isawaitable(execution_result):
                execution_result = await execution_result

            return ToolExecutionResult(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                success=True,
                result=execution_result,
            )

        except Exception as exc:
            return ToolExecutionResult(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                success=False,
                error=f"Tool execution failed: {exc}",
            )
