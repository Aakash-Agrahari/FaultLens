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
        self.registry = registry

    async def execute(
        self,
        tool_call: ToolCall,
        approved: bool = False,
    ) -> ToolExecutionResult:
        """Validate and execute one requested tool."""

        # 1. Validate the tool-call structure.
        if not isinstance(tool_call.arguments, dict):
            return self._failure(
                tool_call,
                "Tool arguments must be a dictionary.",
            )

        # 2. Find the registered tool.
        try:
            tool = self.registry.get_tool(tool_call.name)
        except KeyError:
            return self._failure(
                tool_call,
                f"Tool '{tool_call.name}' is not registered.",
            )

        # 3. Validate arguments using the registered JSON Schema.
        try:
            validator = Draft202012Validator(tool.parameters)
            validator.validate(tool_call.arguments)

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

        # 4. Validate arguments against the Python function signature.
        try:
            inspect.signature(tool.function).bind(
                **tool_call.arguments
            )
        except (TypeError, ValueError) as exc:
            return self._failure(
                tool_call,
                f"Invalid tool arguments: {exc}",
            )

        # 5. Enforce approval requirements.
        requires_approval = (
            tool.requires_approval or not tool.read_only
        )

        if requires_approval and not approved:
            return self._failure(
                tool_call,
                "Human approval is required before this tool can execute.",
                approval_required=True,
            )

        # 6. Execute with timeout protection.
        try:
            timeout = tool.timeout_seconds

            if inspect.iscoroutinefunction(tool.function):
                execution = tool.function(
                    **tool_call.arguments
                )

                execution_result = await asyncio.wait_for(
                    execution,
                    timeout=timeout,
                )

            else:
                execution_result = await asyncio.wait_for(
                    asyncio.to_thread(
                        tool.function,
                        **tool_call.arguments,
                    ),
                    timeout=timeout,
                )

                # Support synchronous functions that return awaitables.
                if inspect.isawaitable(execution_result):
                    execution_result = await asyncio.wait_for(
                        execution_result,
                        timeout=timeout,
                    )

            return ToolExecutionResult(
                tool_call_id=tool_call.id,
                tool_name=tool_call.name,
                success=True,
                result=execution_result,
            )

        except asyncio.TimeoutError:
            return self._failure(
                tool_call,
                f"Tool execution exceeded the {tool.timeout_seconds}-second timeout.",
            )

        except Exception as exc:
            return self._failure(
                tool_call,
                f"Tool execution failed: {type(exc).__name__}: {exc}",
            )

    @staticmethod
    def _failure(
        tool_call: ToolCall,
        error: str,
        approval_required: bool = False,
    ) -> ToolExecutionResult:
        """Create a consistent failed execution result."""

        return ToolExecutionResult(
            tool_call_id=tool_call.id,
            tool_name=tool_call.name,
            success=False,
            error=error,
            approval_required=approval_required,
        )
