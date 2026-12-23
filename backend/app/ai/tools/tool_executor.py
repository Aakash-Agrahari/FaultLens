import asyncio
import inspect
from dataclasses import dataclass
from typing import Any

from jsonschema import Draft202012Validator, SchemaError, ValidationError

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
    approval_required: bool = False


class ToolExecutor:
    """
    Executes only tools explicitly registered in FaultLens.

    Security features:
    - JSON Schema argument validation.
    - Python function signature validation.
    - Execution timeouts.
    - Approval enforcement for sensitive tools.
    - Support for synchronous and asynchronous functions.
    """

    def __init__(self, registry: ToolRegistry):
        if not isinstance(registry, ToolRegistry):
            raise TypeError(
                "registry must be a ToolRegistry instance."
            )

        self.registry = registry

    async def execute(
        self,
        tool_call: ToolCall,
        approved: bool = False,
    ) -> ToolExecutionResult:
        """Validate and execute one requested tool."""

        if not isinstance(approved, bool):
            return self._failure(
                tool_call,
                "Approval flag must be a boolean.",
            )

        call_id = getattr(tool_call, "id", None)
        tool_name = getattr(tool_call, "name", None)
        arguments = getattr(tool_call, "arguments", None)

        if not isinstance(call_id, str) or not call_id.strip():
            return self._failure(
                tool_call,
                "Tool call ID must be a non-empty string.",
            )

        if not isinstance(tool_name, str) or not tool_name.strip():
            return self._failure(
                tool_call,
                "Tool name must be a non-empty string.",
            )

        if not isinstance(arguments, dict):
            return self._failure(
                tool_call,
                "Tool arguments must be a dictionary.",
            )

        try:
            tool = self.registry.get_tool(tool_name)

        except KeyError:
            return self._failure(
                tool_call,
                f"Tool '{tool_name}' is not registered.",
            )

        try:
            validator = Draft202012Validator(tool.parameters)
            validator.validate(arguments)

        except ValidationError as exc:
            return self._failure(
                tool_call,
                f"Invalid tool arguments: {exc.message}",
            )

        except SchemaError as exc:
            return self._failure(
                tool_call,
                f"Invalid schema registered for tool: {exc.message}",
            )

        try:
            inspect.signature(tool.function).bind(
                **arguments
            )

        except (TypeError, ValueError) as exc:
            return self._failure(
                tool_call,
                f"Invalid tool arguments: {exc}",
            )

        requires_approval = (
            tool.requires_approval or not tool.read_only
        )

        if requires_approval and not approved:
            return self._failure(
                tool_call,
                "Human approval is required before this tool can execute.",
                approval_required=True,
            )

        try:
            timeout = tool.timeout_seconds

            if inspect.iscoroutinefunction(tool.function):
                execution = tool.function(**arguments)

                execution_result = await asyncio.wait_for(
                    execution,
                    timeout=timeout,
                )

            else:
                execution_result = await asyncio.wait_for(
                    asyncio.to_thread(
                        tool.function,
                        **arguments,
                    ),
                    timeout=timeout,
                )

                if inspect.isawaitable(execution_result):
                    execution_result = await asyncio.wait_for(
                        execution_result,
                        timeout=timeout,
                    )

            return ToolExecutionResult(
                tool_call_id=call_id,
                tool_name=tool_name,
                success=True,
                result=execution_result,
            )

        except asyncio.TimeoutError:
            return self._failure(
                tool_call,
                (
                    "Tool execution exceeded the "
                    f"{tool.timeout_seconds}-second timeout."
                ),
            )

        except Exception as exc:
            return self._failure(
                tool_call,
                (
                    f"Tool execution failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

    @staticmethod
    def _failure(
        tool_call: Any,
        error: str,
        approval_required: bool = False,
    ) -> ToolExecutionResult:
        """Create a consistent failed execution result."""

        call_id = getattr(tool_call, "id", None)
        tool_name = getattr(tool_call, "name", None)

        return ToolExecutionResult(
            tool_call_id=(
                call_id if isinstance(call_id, str) else "unknown"
            ),
            tool_name=(
                tool_name if isinstance(tool_name, str) else "unknown"
            ),
            success=False,
            error=error,
            approval_required=approval_required,
        )
