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


class ToolCallingLoop:
    """
    Coordinates LLM generation, tool execution,
    and conversation history.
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

        tool_results = []
        iterations = 0

        while iterations < self.max_iterations:

            request = GenerationRequest(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.2,
                messages=messages,
                tools=self.registry.get_tool_definitions(),
                tool_choice="auto",
            )

            # Ask the LLM to respond or request tools.
            response = await self.generate(request)

            # No tool calls means the LLM has finished.
            if not response.tool_calls:
                return ToolCallingResult(
                    response=response,
                    iterations=iterations,
                    tool_results=tool_results,
                    messages=messages,
                    stop_reason="completed",
                )

            iterations += 1

            # Reconstruct the assistant tool-call message.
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

            messages.append(
                {
                    "role": "assistant",
                    "content": response.content or None,
                    "tool_calls": assistant_tool_calls,
                }
            )

            # Execute every requested tool.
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

        return ToolCallingResult(
            response=None,
            iterations=iterations,
            tool_results=tool_results,
            messages=messages,
            stop_reason="max_iterations",
        )
