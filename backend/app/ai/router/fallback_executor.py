from dataclasses import dataclass, replace
from typing import Callable

from app.ai.providers.base import (
    AuthenticationError,
    GenerationRequest,
    GenerationResult,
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

    def __init__(self, selector: ModelSelector):
        self.selector = selector
        self.executor = model_executor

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

                result = await self.executor.generate(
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
