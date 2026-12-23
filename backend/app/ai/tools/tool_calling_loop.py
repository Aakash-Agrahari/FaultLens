import json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from app.ai.providers.base import (
    GenerationRequest,
    GenerationResult,
    ToolCall,
)
from app.ai.tools.tool_executor import (
    ToolExecutionResult,
    ToolExecutor,
)
from app.ai.tools.tool_registry import ToolRegistry


@dataclass
class ToolCallingResult:
    """Final or paused result of a tool-calling workflow."""

    response: GenerationResult | None
    iterations: int

    tool_results: list[ToolExecutionResult] = field(
        default_factory=list
    )

    messages: list[dict[str, Any]] = field(
        default_factory=list
    )

    stop_reason: str = "completed"

    pending_approval_tool_calls: list[str] = field(
        default_factory=list
    )

    pending_tool_calls: list[ToolCall] = field(
        default_factory=list
    )

    provider_context: dict[str, Any] | None = None

    error: str | None = None


class ToolCallingLoop:
    """
    Coordinates LLM generation, tool execution,
    approval handling, and conversation history.

    max_iterations limits tool-execution rounds.

    Approval decisions must come from the application,
    never from the language model.
    """

    def __init__(
        self,
        registry: ToolRegistry,
        executor: ToolExecutor,
        generate: Callable[
            [GenerationRequest],
            Awaitable[GenerationResult]
        ],
        max_iterations: int = 5,
    ):
        if max_iterations < 1:
            raise ValueError(
                "max_iterations must be at least 1."
            )

        self.registry = registry
        self.executor = executor
        self.generate = generate
        self.max_iterations = max_iterations

    def _validate_tool_calls(
        self,
        tool_calls: list[Any],
    ) -> str | None:
        """Validate the complete tool-call batch."""

        seen_ids = set()

        for tool_call in tool_calls:
            call_id = getattr(tool_call, "id", None)
            name = getattr(tool_call, "name", None)
            arguments = getattr(tool_call, "arguments", None)

            if not isinstance(call_id, str) or not call_id.strip():
                return "Tool call is missing a valid ID."

            if call_id in seen_ids:
                return f"Duplicate tool call ID: {call_id}"

            seen_ids.add(call_id)

            if not isinstance(name, str) or not name.strip():
                return f"Tool call {call_id} has an invalid name."

            if not isinstance(arguments, dict):
                return (
                    f"Tool call {call_id} has invalid arguments. "
                    "Expected a dictionary."
                )

        return None

    def _requires_approval(
        self,
        tool_calls: list[Any],
    ) -> list[str]:
        """Determine approval requirements from registry metadata."""

        pending_ids = []

        for tool_call in tool_calls:
            try:
                registered_tool = self.registry.get_tool(
                    tool_call.name
                )
            except KeyError:
                continue

            if (
                registered_tool.requires_approval
                or not registered_tool.read_only
            ):
                pending_ids.append(tool_call.id)

        return pending_ids

    def _build_assistant_tool_message(
        self,
        response: GenerationResult,
    ) -> dict[str, Any]:
        """Convert provider-neutral tool calls into message format."""

        assistant_tool_calls = []

        for tool_call in response.tool_calls:
            assistant_tool_calls.append(
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.name,
                        "arguments": json.dumps(
                            tool_call.arguments
                        ),
                    },
                }
            )

        return {
            "role": "assistant",
            "content": response.content or None,
            "tool_calls": assistant_tool_calls,
        }

    @staticmethod
    def _build_tool_result_message(
        execution_result: ToolExecutionResult,
    ) -> dict[str, Any]:
        """Convert an execution result into conversation history."""

        result_payload = {
            "success": execution_result.success,
            "result": execution_result.result,
            "error": execution_result.error,
        }

        return {
            "role": "tool",
            "tool_call_id": execution_result.tool_call_id,
            "content": json.dumps(
                result_payload,
                default=str,
            ),
        }

    def _is_approval_required(
        self,
        tool_call: ToolCall,
    ) -> bool:
        """Check approval using trusted server-side metadata."""

        try:
            registered_tool = self.registry.get_tool(
                tool_call.name
            )
        except KeyError:
            return False

        return (
            registered_tool.requires_approval
            or not registered_tool.read_only
        )

    async def _execute_tool_batch(
        self,
        tool_calls: list[ToolCall],
        approval_decisions: dict[str, bool] | None = None,
    ) -> tuple[
        list[ToolExecutionResult],
        list[ToolCall],
    ]:
        """
        Execute a batch using explicit approval decisions.

        Read-only tools execute normally.

        Sensitive tools execute only when their call ID
        has an explicit True approval decision.

        Explicit False decisions reject the tool call.
        Missing decisions leave it pending.
        """

        approval_decisions = approval_decisions or {}

        execution_results = []
        pending_calls = []

        for tool_call in tool_calls:
            try:
                if self._is_approval_required(tool_call):
                    if tool_call.id not in approval_decisions:
                        pending_calls.append(tool_call)
                        continue

                    approved = approval_decisions[tool_call.id]

                    if not isinstance(approved, bool):
                        pending_calls.append(tool_call)
                        continue

                    if not approved:
                        execution_results.append(
                            ToolExecutionResult(
                                tool_call_id=tool_call.id,
                                tool_name=tool_call.name,
                                success=False,
                                error=(
                                    "Tool execution was rejected "
                                    "by the user."
                                ),
                            )
                        )
                        continue

                    execution_result = await self.executor.execute(
                        tool_call,
                        approved=True,
                    )
                else:
                    execution_result = await self.executor.execute(
                        tool_call,
                    )

            except Exception as exc:
                execution_result = ToolExecutionResult(
                    tool_call_id=tool_call.id,
                    tool_name=tool_call.name,
                    success=False,
                    error=(
                        "Unexpected tool executor error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

            execution_results.append(execution_result)

        return execution_results, pending_calls

    @staticmethod
    def _get_unexpected_execution_error(
        tool_results: list[ToolExecutionResult],
    ) -> str | None:
        """Return unexpected executor exceptions, if any."""

        errors = [
            result.error
            for result in tool_results
            if result.error
            and result.error.startswith(
                "Unexpected tool executor error:"
            )
        ]

        if not errors:
            return None

        return "; ".join(errors)

    async def _continue_generation(
        self,
        system_prompt: str,
        user_prompt: str,
        messages: list[dict[str, Any]],
        iterations: int,
        tool_results: list[ToolExecutionResult],
        provider_context: dict[str, Any] | None,
    ) -> ToolCallingResult:
        """Continue generation using existing conversation history."""

        while True:
            request = GenerationRequest(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.2,
                messages=messages,
                tools=self.registry.get_tool_definitions(),
                tool_choice="auto",
                provider_context=provider_context,
            )

            try:
                response = await self.generate(request)
            except Exception as exc:
                return ToolCallingResult(
                    response=None,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="provider_error",
                    provider_context=provider_context,
                    error=f"LLM provider generation failed: {exc}",
                )

            provider_context = response.provider_context

            if not response.tool_calls:
                messages.append(
                    {
                        "role": "assistant",
                        "content": response.content,
                    }
                )

                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="completed",
                    provider_context=provider_context,
                )

            validation_error = self._validate_tool_calls(
                response.tool_calls
            )

            if validation_error:
                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="invalid_tool_call",
                    provider_context=provider_context,
                    error=validation_error,
                )

            if iterations >= self.max_iterations:
                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="max_iterations",
                    provider_context=provider_context,
                )

            pending_ids = self._requires_approval(
                response.tool_calls
            )

            if pending_ids:
                messages.append(
                    self._build_assistant_tool_message(response)
                )

                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="approval_required",
                    pending_approval_tool_calls=pending_ids,
                    pending_tool_calls=list(response.tool_calls),
                    provider_context=provider_context,
                )

            messages.append(
                self._build_assistant_tool_message(response)
            )

            execution_results, pending_calls = (
                await self._execute_tool_batch(
                    response.tool_calls
                )
            )

            tool_results.extend(execution_results)

            for execution_result in execution_results:
                messages.append(
                    self._build_tool_result_message(
                        execution_result
                    )
                )

            execution_error = self._get_unexpected_execution_error(
                tool_results
            )

            if execution_error:
                return ToolCallingResult(
                    response=response,
                    iterations=iterations + 1,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="tool_execution_failed",
                    provider_context=provider_context,
                    error=execution_error,
                )

            if pending_calls:
                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="approval_required",
                    pending_approval_tool_calls=[
                        call.id for call in pending_calls
                    ],
                    pending_tool_calls=pending_calls,
                    provider_context=provider_context,
                )

            iterations += 1

    async def run(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> ToolCallingResult:
        """Start a new tool-calling investigation."""

        messages = [
            {
                "role": "user",
                "content": user_prompt,
            }
        ]

        return await self._continue_generation(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            messages=messages,
            iterations=0,
            tool_results=[],
            provider_context=None,
        )

    async def resume(
        self,
        system_prompt: str,
        user_prompt: str,
        previous_result: ToolCallingResult,
        approval_decisions: dict[str, bool],
    ) -> ToolCallingResult:
        """
        Resume a paused investigation after approval decisions.

        approval_decisions maps tool-call IDs to:
            True  -> approved
            False -> rejected

        Any sensitive tool without a decision remains pending.
        """

        if previous_result.stop_reason != "approval_required":
            raise ValueError(
                "Only investigations awaiting approval can be resumed."
            )

        if not previous_result.pending_tool_calls:
            raise ValueError(
                "No pending tool calls are available to resume."
            )

        if not isinstance(approval_decisions, dict):
            raise ValueError(
                "Approval decisions must be a dictionary."
            )

        pending_ids = {
            call.id
            for call in previous_result.pending_tool_calls
            if self._is_approval_required(call)
        }

        unknown_ids = (
            set(approval_decisions.keys()) - pending_ids
        )

        if unknown_ids:
            raise ValueError(
                "Approval decisions contain unknown or "
                "non-pending tool-call IDs."
            )

        if any(
            not isinstance(value, bool)
            for value in approval_decisions.values()
        ):
            raise ValueError(
                "Approval decisions must contain boolean values."
            )

        execution_results, still_pending = (
            await self._execute_tool_batch(
                previous_result.pending_tool_calls,
                approval_decisions=approval_decisions,
            )
        )

        messages = list(previous_result.messages)
        tool_results = list(previous_result.tool_results)

        tool_results.extend(execution_results)

        for execution_result in execution_results:
            messages.append(
                self._build_tool_result_message(
                    execution_result
                )
            )

        if still_pending:
            return ToolCallingResult(
                response=previous_result.response,
                iterations=previous_result.iterations,
                tool_results=tool_results,
                messages=messages,
                stop_reason="approval_required",
                pending_approval_tool_calls=[
                    call.id for call in still_pending
                ],
                pending_tool_calls=still_pending,
                provider_context=previous_result.provider_context,
            )

        execution_error = self._get_unexpected_execution_error(
            tool_results
        )

        if execution_error:
            return ToolCallingResult(
                response=previous_result.response,
                iterations=previous_result.iterations + 1,
                tool_results=tool_results,
                messages=messages,
                stop_reason="tool_execution_failed",
                provider_context=previous_result.provider_context,
                error=execution_error,
            )

        # The original batch has now been resolved.
        next_iterations = previous_result.iterations + 1

        if next_iterations > self.max_iterations:
            return ToolCallingResult(
                response=previous_result.response,
                iterations=previous_result.iterations,
                tool_results=tool_results,
                messages=messages,
                stop_reason="max_iterations",
                provider_context=previous_result.provider_context,
            )

        return await self._continue_generation(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            messages=messages,
            iterations=next_iterations,
            tool_results=tool_results,
            provider_context=previous_result.provider_context,
        )
