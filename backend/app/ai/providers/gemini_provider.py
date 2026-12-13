import json
from copy import deepcopy
from typing import Any

from google import genai

from app.core.config import settings

from app.ai.providers.base import (
    BaseProvider,
    ModelInfo,
    ToolCall,
    GenerationRequest,
    GenerationResult,
    ProviderError,
    RateLimitError,
    AuthenticationError,
    ModelUnavailableError,
    TemporaryProviderError,
)


class GeminiProvider(BaseProvider):
    """Gemini provider using the Interactions API."""

    def __init__(self):
        self._api_key = settings.GEMINI_API_KEY

        self._client = (
            genai.Client(api_key=self._api_key)
            if self._api_key
            else None
        )

    @property
    def name(self):
        return "gemini"

    @property
    def is_configured(self):
        return bool(self._api_key)

    async def list_models(self) -> list[ModelInfo]:
        if not self._client:
            raise AuthenticationError(
                "Gemini API key is not configured."
            )

        try:
            models = []
            pager = await self._client.aio.models.list()

            async for model in pager:
                supported_actions = (
                    getattr(model, "supported_actions", None) or []
                )

                if "generateContent" not in supported_actions:
                    continue

                model_id = getattr(model, "name", "")

                if not model_id:
                    continue

                model_id = model_id.split("/", 1)[-1]

                capabilities = {"content_generation"}

                if "embedContent" in supported_actions:
                    capabilities.add("embeddings")

                models.append(
                    ModelInfo(
                        id=model_id,
                        display_name=(
                            getattr(model, "display_name", None)
                            or model_id
                        ),
                        capabilities=capabilities,
                        context_window=getattr(
                            model,
                            "input_token_limit",
                            None,
                        ),
                        supports_structured_output=None,
                        metadata={
                            "provider": "gemini",
                            "supported_actions": list(
                                supported_actions
                            ),
                            "output_token_limit": getattr(
                                model,
                                "output_token_limit",
                                None,
                            ),
                        },
                    )
                )

            return models

        except Exception as exc:
            self._raise_provider_error(exc)

    @staticmethod
    def _serialize_step(step: Any) -> dict[str, Any]:
        """
        Serialize a Gemini response step without rebuilding it.

        Keeping the original step data is important because Gemini
        may include metadata required for subsequent tool turns.
        """

        if isinstance(step, dict):
            return deepcopy(step)

        if hasattr(step, "model_dump"):
            return step.model_dump(
                mode="json",
                exclude_none=True,
                by_alias=True,
            )

        raise ProviderError(
            "Gemini returned a response step that could not be serialized."
        )

    @staticmethod
    def _convert_tools(
        tools: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]] | None:
        """Convert provider-neutral tools to Gemini function tools."""

        if not tools:
            return None

        converted = []

        for tool in tools:
            function = tool.get("function", tool)

            name = function.get("name")
            if not name:
                raise ProviderError(
                    "A Gemini tool definition is missing its name."
                )

            converted.append(
                {
                    "type": "function",
                    "name": name,
                    "description": function.get("description", ""),
                    "parameters": function.get(
                        "parameters",
                        {"type": "object", "properties": {}},
                    ),
                }
            )

        return converted

    @staticmethod
    def _extract_tool_calls(
        steps: list[dict[str, Any]],
    ) -> list[ToolCall]:
        """Extract function calls from native Gemini response steps."""

        tool_calls = []

        for step in steps:
            if step.get("type") != "function_call":
                continue

            call_id = step.get("id") or step.get("call_id")
            name = step.get("name")
            arguments = step.get("arguments", {})

            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError as exc:
                    raise ProviderError(
                        f"Gemini returned invalid JSON arguments "
                        f"for tool '{name}'."
                    ) from exc

            if not isinstance(arguments, dict):
                raise ProviderError(
                    f"Gemini returned invalid arguments for tool '{name}'."
                )

            if not call_id or not name:
                raise ProviderError(
                    "Gemini returned a function call without an ID or name."
                )

            tool_calls.append(
                ToolCall(
                    id=str(call_id),
                    name=name,
                    arguments=arguments,
                )
            )

        return tool_calls

        @staticmethod
        def _build_portable_history(
            messages: list[dict[str, Any]] | None,
        ) -> list[dict[str, Any]]:
            """Build valid Gemini input steps from portable messages."""

            history = []

            for message in messages or []:
                role = message.get("role")

                if role == "user":
                    history.append(
                        {
                            "type": "user_input",
                            "content": [
                                {
                                    "type": "text",
                                    "text": str(message.get("content") or ""),
                                }
                            ],
                        }
                    )

                elif role == "assistant":
                    for call in message.get("tool_calls", []):
                        function = call.get("function", {})
                        arguments = function.get("arguments", {})

                        if isinstance(arguments, str):
                            try:
                                arguments = json.loads(arguments)
                            except json.JSONDecodeError as exc:
                                raise ProviderError(
                                    "Conversation history contains invalid "
                                    "tool-call arguments."
                                ) from exc

                        history.append(
                            {
                                "type": "function_call",
                                "id": call.get("id"),
                                "name": function.get("name"),
                                "arguments": arguments,
                            }
                        )

                    content = message.get("content")
                    if content:
                        history.append(
                            {
                                "type": "model_output",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": str(content),
                                    }
                                ],
                            }
                        )

                elif role == "tool":
                    tool_call_id = message.get("tool_call_id")

                    if not tool_call_id:
                        raise ProviderError(
                            "A tool result is missing its tool_call_id."
                        )

                    history.append(
                        {
                            "type": "function_result",
                            "call_id": tool_call_id,
                            "result": [
                                {
                                    "type": "text",
                                    "text": str(message.get("content", "")),
                                }
                            ],
                        }
                    )

            return history

        @staticmethod
        def _append_new_tool_results(
            history: list[dict[str, Any]],
            messages: list[dict[str, Any]],
            processed_message_count: int,
            tool_names_by_id: dict[str, str],
        ) -> None:
            """Append only tool results created after the previous Gemini turn."""

            new_messages = messages[processed_message_count:]

            for message in new_messages:
                if message.get("role") != "tool":
                    continue

                call_id = message.get("tool_call_id")

                if not call_id:
                    raise ProviderError(
                        "A tool result is missing its tool_call_id."
                    )

                tool_name = tool_names_by_id.get(call_id)

                if not tool_name:
                    raise ProviderError(
                        f"Could not match tool result '{call_id}' "
                        "to its original Gemini function call."
                    )

                raw_result = message.get("content", "")

                history.append(
                    {
                        "type": "function_result",
                        "name": tool_name,
                        "call_id": call_id,
                        "result": [
                            {
                                "type": "text",
                                "text": str(raw_result),
                            }
                        ],
                    }
                )

    @staticmethod
    def _get_tool_names_by_id(
        steps: list[dict[str, Any]],
    ) -> dict[str, str]:
        """Collect Gemini function-call IDs and their tool names."""

        names = {}

        for step in steps:
            if step.get("type") != "function_call":
                continue

            call_id = step.get("id") or step.get("call_id")
            name = step.get("name")

            if call_id and name:
                names[str(call_id)] = name

        return names

    def _prepare_input(
        self,
        request: GenerationRequest,
    ) -> tuple[
        str | list[dict[str, Any]],
        dict[str, Any],
    ]:
        """
        Prepare Gemini's stateless input and provider context.

        When continuing a Gemini conversation, preserve the original
        response steps and append only the new function results.
        """

        messages = request.messages or []
        context = request.provider_context or {}

        if context.get("provider") == self.name:
            history = deepcopy(context.get("history", []))
            processed_count = context.get(
                "processed_message_count",
                0,
            )
            tool_names_by_id = dict(
                context.get("tool_names_by_id", {})
            )

            if not isinstance(history, list):
                raise ProviderError(
                    "Gemini provider context contains invalid history."
                )

            if (
                not isinstance(processed_count, int)
                or processed_count < 0
                or processed_count > len(messages)
            ):
                raise ProviderError(
                    "Gemini provider context contains an invalid "
                    "processed-message count."
                )

            self._append_new_tool_results(
                history=history,
                messages=messages,
                processed_message_count=processed_count,
                tool_names_by_id=tool_names_by_id,
            )

            return history, {
                "provider": self.name,
                "history": history,
                "processed_message_count": len(messages),
                "tool_names_by_id": tool_names_by_id,
            }

        # No native Gemini context: this may be the first turn
        # or a conversation transferred from another provider.
        history = self._build_portable_history(messages)

        if not history:
            history = [
                {
                    "type": "text",
                    "text": request.user_prompt,
                }
            ]

        return history, {
            "provider": self.name,
            "history": history,
            "processed_message_count": len(messages),
            "tool_names_by_id": {},
        }

    async def generate(
        self,
        model_id: str,
        request: GenerationRequest,
    ) -> GenerationResult:

        if not self._client:
            raise AuthenticationError(
                "Gemini API key is not configured."
            )

        try:
            generation_config = {
                "temperature": request.temperature,
            }

            if request.max_output_tokens is not None:
                generation_config["max_output_tokens"] = (
                    request.max_output_tokens
                )

            gemini_input, provider_context = self._prepare_input(
                request
            )

            interaction_args = {
                "model": model_id,
                "system_instruction": request.system_prompt,
                "input": gemini_input,
                "generation_config": generation_config,
                "store": False,
            }

            gemini_tools = self._convert_tools(request.tools)

            if gemini_tools:
                interaction_args["tools"] = gemini_tools

            if request.response_schema:
                interaction_args["response_format"] = {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": request.response_schema,
                }

            response = await self._client.aio.interactions.create(
                **interaction_args
            )

            raw_steps = getattr(response, "steps", None) or []

            response_steps = [
                self._serialize_step(step)
                for step in raw_steps
            ]

            content = getattr(response, "output_text", None) or ""

            tool_calls = self._extract_tool_calls(response_steps)

            if not content and not tool_calls:
                raise ProviderError(
                    "Gemini returned neither text nor tool calls."
                )

            # Preserve the original Gemini steps exactly as serialized.
            provider_context["history"].extend(response_steps)

            # Remember IDs so corresponding tool results can be
            # appended correctly in the next stateless request.
            provider_context["tool_names_by_id"].update(
                self._get_tool_names_by_id(response_steps)
            )

            usage = {}
            interaction_usage = getattr(response, "usage", None)

            if interaction_usage:
                usage = {
                    "prompt_tokens": getattr(
                        interaction_usage,
                        "total_input_tokens",
                        0,
                    ) or 0,
                    "completion_tokens": getattr(
                        interaction_usage,
                        "total_output_tokens",
                        0,
                    ) or 0,
                    "total_tokens": getattr(
                        interaction_usage,
                        "total_tokens",
                        0,
                    ) or 0,
                }

            return GenerationResult(
                content=content,
                provider=self.name,
                model=model_id,
                usage=usage,
                finish_reason=None,
                tool_calls=tool_calls,
                provider_context=provider_context,
            )

        except ProviderError:
            raise

        except Exception as exc:
            self._raise_provider_error(exc)

    @staticmethod
    def _raise_provider_error(exc):
        status_code = (
            getattr(exc, "status_code", None)
            or getattr(exc, "code", None)
        )

        if status_code == 429:
            raise RateLimitError(str(exc)) from exc

        if status_code in (401, 403):
            raise AuthenticationError(str(exc)) from exc

        if status_code == 404:
            raise ModelUnavailableError(str(exc)) from exc

        if isinstance(status_code, int) and status_code >= 500:
            raise TemporaryProviderError(str(exc)) from exc

        raise ProviderError(str(exc)) from exc