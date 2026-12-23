import asyncio
from dataclasses import dataclass, replace
from typing import Callable

from app.ai.providers.base import (
    AuthenticationError,
    GenerationRequest,
    GenerationResult,
    RateLimitError,
    TemporaryProviderError,
)

from app.ai.router.model_selector import ModelSelector
from app.ai.router.model_eligibility import ModelRequirements
from app.ai.router.model_executor import model_executor


@dataclass
class FallbackAttempt:
    provider: str
    model_id: str
    success: bool
    error: str | None = None


class FallbackExecutionError(Exception):

    def __init__(self, attempts: list[FallbackAttempt]):
        self.attempts = attempts

        if not attempts:
            message = (
                "No eligible model candidates were found "
                "for the requested capabilities."
            )
        else:
            message = (
                "All available model candidates failed. "
                f"Total attempts: {len(attempts)}."
            )

        super().__init__(message)


class FallbackExecutor:

    def __init__(
        self,
        selector: ModelSelector,
        retry_attempts: int = 2,
        base_delay_seconds: float = 1.0,
        max_delay_seconds: float = 8.0,
    ):
        if (
            isinstance(retry_attempts, bool)
            or not isinstance(retry_attempts, int)
            or retry_attempts < 0
        ):
            raise ValueError(
                "retry_attempts must be a non-negative integer."
            )

        if (
            base_delay_seconds <= 0
            or max_delay_seconds <= 0
            or base_delay_seconds > max_delay_seconds
        ):
            raise ValueError(
                "Retry delays must be positive and base delay "
                "cannot exceed maximum delay."
            )

        self.selector = selector
        self.executor = model_executor
        self.retry_attempts = retry_attempts
        self.base_delay_seconds = base_delay_seconds
        self.max_delay_seconds = max_delay_seconds

    @staticmethod
    def _resolve_requirements(
        request: GenerationRequest,
        requirements: ModelRequirements | None,
    ) -> ModelRequirements:
        """
        Resolve model requirements for this generation request.

        Tool-calling requests require verified tool_calling
        capability. Existing caller requirements are preserved.
        """

        if requirements is None:
            requirements = ModelRequirements()

        if not request.tools:
            return requirements

        verified_capabilities = set(
            requirements.require_verified_capabilities
        )

        verified_capabilities.add("tool_calling")

        return replace(
            requirements,
            require_verified_capabilities=verified_capabilities,
        )

    def _get_retry_delay(
        self,
        error: Exception,
        retry_index: int,
    ) -> float | None:
        """Calculate a bounded retry delay."""

        if isinstance(error, RateLimitError):
            retry_after = error.retry_after_seconds

            if retry_after is not None:
                if retry_after < 0:
                    return None

                if retry_after > self.max_delay_seconds:
                    return None

                return retry_after

        delay = (
            self.base_delay_seconds * (2 ** retry_index)
        )

        if delay > self.max_delay_seconds:
            return None

        return delay

    async def _generate_with_retries(
        self,
        provider_name: str,
        model_id: str,
        request: GenerationRequest,
    ) -> GenerationResult:
        """Retry transient provider failures with bounded backoff."""

        for retry_index in range(self.retry_attempts + 1):
            try:
                return await self.executor.generate(
                    provider_name=provider_name,
                    model_id=model_id,
                    request=request,
                )

            except (
                RateLimitError,
                TemporaryProviderError,
            ) as exc:

                if retry_index >= self.retry_attempts:
                    raise

                delay = self._get_retry_delay(
                    error=exc,
                    retry_index=retry_index,
                )

                if delay is None:
                    raise

                await asyncio.sleep(delay)

        raise RuntimeError(
            "Provider retry loop exited unexpectedly."
        )

    async def generate(
        self,
        request: GenerationRequest,
        requirements: ModelRequirements | None = None,
        estimated_input_tokens: int | None = None,
        max_attempts: int | None = None,
        result_validator: Callable[
            [GenerationResult], None
        ] | None = None,
    ) -> GenerationResult:

        requirements = self._resolve_requirements(
            request=request,
            requirements=requirements,
        )

        reserved_output_tokens = request.max_output_tokens or 0

        candidates = self.selector.select_candidates(
            requirements=requirements,
            estimated_input_tokens=estimated_input_tokens,
            reserved_output_tokens=reserved_output_tokens,
        )

        if not candidates:
            raise FallbackExecutionError([])

        attempts = []
        unavailable_providers = set()

        attempt_limit = (
            len(candidates)
            if max_attempts is None
            else max(0, min(max_attempts, len(candidates)))
        )

        for candidate in candidates:

            if len(attempts) >= attempt_limit:
                break

            provider = candidate.provider
            model_id = candidate.model_id

            if provider in unavailable_providers:
                continue

            try:
                result = await self._generate_with_retries(
                    provider_name=provider,
                    model_id=model_id,
                    request=request,
                )

                if result_validator is not None:
                    result_validator(result)

                attempts.append(
                    FallbackAttempt(
                        provider=provider,
                        model_id=model_id,
                        success=True,
                    )
                )

                return result

            except AuthenticationError as exc:

                unavailable_providers.add(provider)

                attempts.append(
                    FallbackAttempt(
                        provider=provider,
                        model_id=model_id,
                        success=False,
                        error=str(exc),
                    )
                )

            except Exception as exc:

                attempts.append(
                    FallbackAttempt(
                        provider=provider,
                        model_id=model_id,
                        success=False,
                        error=str(exc),
                    )
                )

        raise FallbackExecutionError(attempts)
