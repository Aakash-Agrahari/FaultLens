import json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from app.ai.providers.base import (
    GenerationRequest,
    GenerationResult,
)
from app.ai.tools.tool_executor import (
    ToolExecutionResult,
    ToolExecutor,
)
from app.ai.tools.tool_registry import ToolRegistry


@dataclass
class ToolCallingResult:
    """Final result of a tool-calling workflow."""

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
    error: str | None = None


class ToolCallingLoop:
    """
    Coordinates LLM generation, tool execution,
    and conversation history.

    max_iterations limits the number of tool-execution
    rounds. A final generation call is allowed after
    those rounds so the model can interpret the results.

    Provider-specific context is carried between consecutive
    generations. Providers that do not return context leave
    it unset, so stale context is not passed to another provider.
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
        """
        Validate tool-call structure before processing
        the batch.

        Returns an error message if invalid.
        """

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
        """
        Identify tools that require approval.

        Approval is determined by server-side registry
        metadata, never by the model.
        """

        pending_ids = []

        for tool_call in tool_calls:
            registered_tool = self.registry.get_tool(
                tool_call.name
            )

            # Unknown tools are handled by ToolExecutor.
            if registered_tool is None:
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

    async def run(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> ToolCallingResult:

        messages = [
            {
                "role": "user",
                "content": user_prompt,
            }
        ]

        tool_results: list[ToolExecutionResult] = []
        iterations = 0

        # This is opaque provider-specific state.
        # The tool loop does not interpret its contents.
        provider_context: dict[str, Any] | None = None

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

            response = await self.generate(request)

            # Carry context forward only when the provider
            # explicitly returns it. This prevents stale
            # context from being reused after provider fallback.
            provider_context = response.provider_context

            # No tool calls means the model has finished.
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
                )

            # Validate the complete batch before processing it.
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
                    error=validation_error,
                )

            # Do not execute additional tools after the
            # configured number of tool-execution rounds.
            if iterations >= self.max_iterations:
                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="max_iterations",
                )

            # Check approval for the entire batch before
            # executing any tool in that batch.
            pending_approval_ids = self._requires_approval(
                response.tool_calls
            )

            if pending_approval_ids:
                messages.append(
                    self._build_assistant_tool_message(response)
                )

                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="approval_required",
                    pending_approval_tool_calls=pending_approval_ids,
                )

            # Record the assistant's tool requests.
            messages.append(
                self._build_assistant_tool_message(response)
            )

            # Execute the requested tools.
            for tool_call in response.tool_calls:
                execution_result = await self.executor.execute(
                    tool_call
                )

                tool_results.append(execution_result)

                result_payload = {
                    "success": execution_result.success,
                    "result": execution_result.result,
                    "error": execution_result.error,
                }

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": execution_result.tool_call_id,
                        "content": json.dumps(
                            result_payload,
                            default=str,
                        ),
                    }
                )

            iterations += 1