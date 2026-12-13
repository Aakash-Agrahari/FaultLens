import json
from typing import Any

from google import genai

from app.core.config import settings

from app.ai.providers.base import (
    BaseProvider,
    ModelInfo,
    GenerationRequest,
    GenerationResult,
    ToolCall,
    ProviderError,
    RateLimitError,
    AuthenticationError,
    ModelUnavailableError,
    TemporaryProviderError,
)


class GeminiProvider(BaseProvider):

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

                model_id = getattr(model, "name", "")

                if not model_id:
                    continue

                model_id = model_id.split("/", 1)[-1]

                supported_actions_raw = getattr(
                    model,
                    "supported_actions",
                    None,
                )

                metadata_available = (
                    supported_actions_raw is not None
                )

                supported_actions = list(
                    supported_actions_raw or []
                )

                capabilities = set()
                capability_status = {}

                if metadata_available:

                    supports_generation = (
                        "generateContent" in supported_actions
                    )

                    supports_embeddings = (
                        "embedContent" in supported_actions
                    )

                    capability_status[
                        "content_generation"
                    ] = supports_generation

                    capability_status["embeddings"] = (
                        supports_embeddings
                    )

                    if supports_generation:
                        capabilities.add("content_generation")

                    if supports_embeddings:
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
                        capability_status=capability_status,
                        metadata={
                            "provider": "gemini",
                            "supported_actions": supported_actions,
                            "output_token_limit": getattr(
                                model,
                                "output_token_limit",
                                None,
                            ),
                            "capability_metadata_available": (
                                metadata_available
                            ),
                        },
                    )
                )

            return models

        except Exception as exc:
            self._raise_provider_error(exc)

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

            interaction_args = {
                "model": model_id,
                "system_instruction": request.system_prompt,
                "input": self._build_input(request),
                "generation_config": generation_config,
                "store": False,
            }

            # Structured JSON output.
            if request.response_schema:
                interaction_args["response_format"] = {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": request.response_schema,
                }

            # Convert FaultLens tool definitions to Gemini format.
            gemini_tools = self._convert_tools(request.tools)

            if gemini_tools:
                interaction_args["tools"] = gemini_tools

            # Tool selection belongs to generation_config.
            if request.tool_choice is not None:
                generation_config["tool_choice"] = (
                    self._convert_tool_choice(
                        request.tool_choice
                    )
                )

            response = await (
                self._client.aio.interactions.create(
                    **interaction_args
                )
            )

            content = getattr(response, "output_text", None) or ""

            # Extract function calls from Gemini interaction steps.
            tool_calls = self._extract_tool_calls(response)

            if not content and not tool_calls:
                raise ProviderError(
                    "Gemini returned an empty response."
                )

            # Extract token usage.
            usage = {}

            interaction_usage = getattr(
                response,
                "usage",
                None,
            )

            if interaction_usage:
                usage = {
                    "prompt_tokens": (
                        getattr(
                            interaction_usage,
                            "total_input_tokens",
                            0,
                        ) or 0
                    ),
                    "completion_tokens": (
                        getattr(
                            interaction_usage,
                            "total_output_tokens",
                            0,
                        ) or 0
                    ),
                    "total_tokens": (
                        getattr(
                            interaction_usage,
                            "total_tokens",
                            0,
                        ) or 0
                    ),
                }

            return GenerationResult(
                content=content,
                provider=self.name,
                model=model_id,
                usage=usage,
                finish_reason=getattr(
                    response,
                    "status",
                    None,
                ),
                tool_calls=tool_calls,
            )

        except ProviderError:
            raise

        except Exception as exc:
            self._raise_provider_error(exc)

    @staticmethod
    def _build_input(request: GenerationRequest):
        """
        Convert FaultLens conversation history into
        Gemini Interactions API input steps.

        Stateless mode is used so each request carries
        its own conversation history.
        """

        if request.messages is None:
            return request.user_prompt

        input_steps = []
        tool_names_by_id = {}

        for message in request.messages:

            role = message.get("role")
            content = message.get("content")

            if role == "user":

                input_steps.append({
                    "type": "user_input",
                    "content": [
                        {
                            "type": "text",
                            "text": str(content or ""),
                        }
                    ],
                })

            elif role == "assistant":

                raw_tool_calls = message.get("tool_calls", [])

                if raw_tool_calls:

                    for raw_call in raw_tool_calls:

                        function = raw_call.get("function", {})
                        tool_id = raw_call.get("id", "")
                        tool_name = function.get("name", "")

                        raw_arguments = function.get(
                            "arguments",
                            {},
                        )

                        if isinstance(raw_arguments, str):
                            try:
                                arguments = json.loads(
                                    raw_arguments
                                )
                            except json.JSONDecodeError as exc:
                                raise ProviderError(
                                    "Invalid JSON in assistant "
                                    "tool-call arguments."
                                ) from exc
                        else:
                            arguments = raw_arguments

                        if not isinstance(arguments, dict):
                            raise ProviderError(
                                "Tool-call arguments must be "
                                "a JSON object."
                            )

                        if not tool_id or not tool_name:
                            raise ProviderError(
                                "Assistant tool call is missing "
                                "its ID or function name."
                            )

                        tool_names_by_id[tool_id] = tool_name

                        input_steps.append({
                            "type": "function_call",
                            "id": tool_id,
                            "name": tool_name,
                            "arguments": arguments,
                        })

                elif content:
                    input_steps.append({
                        "type": "model_output",
                        "content": [
                            {
                                "type": "text",
                                "text": str(content),
                            }
                        ],
                    })

            elif role == "tool":

                tool_call_id = message.get("tool_call_id")
                tool_name = tool_names_by_id.get(tool_call_id)

                if not tool_call_id or not tool_name:
                    raise ProviderError(
                        "Tool result does not match a previous "
                        "assistant tool call."
                    )

                input_steps.append({
                    "type": "function_result",
                    "name": tool_name,
                    "call_id": tool_call_id,
                    "result": [
                        {
                            "type": "text",
                            "text": str(content or ""),
                        }
                    ],
                })

        return input_steps

    @staticmethod
    def _convert_tools(
        tools: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]] | None:
        """Convert FaultLens tool definitions to Gemini format."""

        if not tools:
            return None

        converted = []

        for tool in tools:

            converted.append({
                "type": "function",
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": tool.get(
                    "parameters",
                    {
                        "type": "object",
                        "properties": {},
                    },
                ),
            })

        return converted

    @staticmethod
    def _convert_tool_choice(tool_choice):
        """
        Convert common provider-neutral tool-choice values
        into Gemini Interactions API values.
        """

        if isinstance(tool_choice, dict):
            return tool_choice

        mapping = {
            "auto": "auto",
            "none": "none",
            "required": "any",
            "any": "any",
        }

        return mapping.get(tool_choice, tool_choice)

    @staticmethod
    def _extract_tool_calls(response) -> list[ToolCall]:
        """Extract Gemini function_call steps."""

        tool_calls = []

        for step in getattr(response, "steps", []) or []:

            if getattr(step, "type", None) != "function_call":
                continue

            raw_arguments = getattr(
                step,
                "arguments",
                {},
            )

            if isinstance(raw_arguments, str):
                try:
                    arguments = json.loads(raw_arguments)
                except json.JSONDecodeError as exc:
                    raise ProviderError(
                        "Gemini returned invalid JSON "
                        "for function-call arguments."
                    ) from exc
            else:
                arguments = raw_arguments

            if not isinstance(arguments, dict):
                raise ProviderError(
                    "Gemini function-call arguments "
                    "must be a JSON object."
                )

            tool_id = getattr(step, "id", None)
            tool_name = getattr(step, "name", None)

            if not tool_id or not tool_name:
                raise ProviderError(
                    "Gemini returned a function call "
                    "without an ID or function name."
                )

            tool_calls.append(
                ToolCall(
                    id=tool_id,
                    name=tool_name,
                    arguments=arguments,
                )
            )

        return tool_calls

    @staticmethod
    def _raise_provider_error(exc):

        status_code = (
            getattr(exc, "status_code", None)
            or getattr(exc, "code", None)
        )

        try:
            status_code = int(status_code)
        except (TypeError, ValueError):
            status_code = None

        if status_code == 429:
            raise RateLimitError(str(exc)) from exc

        if status_code in (401, 403):
            raise AuthenticationError(str(exc)) from exc

        if status_code == 404:
            raise ModelUnavailableError(str(exc)) from exc

        if isinstance(status_code, int) and status_code >= 500:
            raise TemporaryProviderError(str(exc)) from exc

        raise ProviderError(str(exc)) from exc
