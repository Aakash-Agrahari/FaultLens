from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelInfo:
    """Information about a model discovered from a provider."""

    id: str
    display_name: str
    capabilities: set[str] = field(default_factory=set)
    context_window: int | None = None
    supports_structured_output: bool | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    # True = verified supported
    # False = verified unsupported
    # None = unknown or not verified
    capability_status: dict[str, bool | None] = field(
        default_factory=dict
    )


@dataclass
class ToolCall:
    """A tool call requested by an LLM."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class GenerationRequest:
    """Standard request sent to any LLM provider."""

    system_prompt: str
    user_prompt: str
    temperature: float = 0.2
    max_output_tokens: int | None = None
    response_schema: dict[str, Any] | None = None

    # Optional conversation history for tool-calling workflows.
    messages: list[dict[str, Any]] | None = None

    # Optional tool definitions in provider-compatible format.
    tools: list[dict[str, Any]] | None = None

    # Optional tool-selection setting.
    tool_choice: str | dict[str, Any] | None = None

    # Provider-specific state for multi-turn conversations.
    # Providers that do not need it can ignore this field.
    provider_context: dict[str, Any] | None = None


@dataclass
class GenerationResult:
    """Standard response returned by any LLM provider."""

    content: str
    provider: str
    model: str
    usage: dict[str, int] = field(default_factory=dict)
    finish_reason: str | None = None
    rate_limits: dict[str, Any] = field(default_factory=dict)

    # Tool calls requested by the model.
    tool_calls: list[ToolCall] = field(default_factory=list)

    # Provider-specific state to continue a conversation.
    provider_context: dict[str, Any] | None = None


class ProviderError(Exception):
    """Base exception for provider-related failures."""


class RateLimitError(ProviderError):

    def __init__(
        self,
        message: str,
        retry_after_seconds: float | None = None,
        rate_limit_headers: dict[str, str] | None = None,
    ):
        super().__init__(message)

        self.retry_after_seconds = retry_after_seconds
        self.rate_limit_headers = rate_limit_headers or {}


class AuthenticationError(ProviderError):
    """Raised when provider authentication fails."""


class ModelUnavailableError(ProviderError):
    """Raised when a requested model is unavailable."""


class TemporaryProviderError(ProviderError):
    """Raised when a provider has a temporary failure."""


class BaseProvider(ABC):
    """Common interface that every LLM provider must implement."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider's unique identifier."""
        pass

    @property
    @abstractmethod
    def is_configured(self) -> bool:
        """Check whether the provider has the required credentials."""
        pass

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """Discover models available through this provider."""
        pass

    @abstractmethod
    async def generate(
        self,
        model_id: str,
        request: GenerationRequest,
    ) -> GenerationResult:
        """Generate a response using the selected model."""
        pass