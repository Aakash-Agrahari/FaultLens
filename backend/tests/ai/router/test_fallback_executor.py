from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.providers.base import GenerationRequest
from app.ai.router.fallback_executor import (
    FallbackExecutor,
    FallbackExecutionError,
)
from app.ai.router.model_eligibility import ModelRequirements


def make_candidate(provider="groq", model_id="test-model"):
    return SimpleNamespace(
        provider=provider,
        model_id=model_id,
    )


class FakeSelector:

    def __init__(self, candidates=None):
        self.candidates = candidates or []
        self.received_requirements = None

    def select_candidates(
        self,
        requirements,
        estimated_input_tokens=None,
        reserved_output_tokens=0,
    ):
        self.received_requirements = requirements
        return self.candidates


@pytest.mark.asyncio
async def test_tool_request_requires_verified_tool_calling():
    selector = FakeSelector()
    fallback = FallbackExecutor(selector)

    request = GenerationRequest(
        system_prompt="System",
        user_prompt="Investigate",
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "search_logs",
                    "description": "Search logs",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                    },
                },
            }
        ],
    )

    resolved = fallback._resolve_requirements(request, None)

    assert "tool_calling" in resolved.require_verified_capabilities
    assert "content_generation" in resolved.required_capabilities


def test_normal_request_does_not_require_tool_calling():
    request = GenerationRequest(
        system_prompt="System",
        user_prompt="Explain an incident",
    )

    resolved = FallbackExecutor._resolve_requirements(
        request,
        None,
    )

    assert "tool_calling" not in resolved.require_verified_capabilities


def test_existing_requirements_are_preserved():
    request = GenerationRequest(
        system_prompt="System",
        user_prompt="Investigate",
        tools=[{"type": "function"}],
    )

    original = ModelRequirements(
        required_capabilities={"content_generation"},
        require_verified_capabilities={"structured_output"},
        minimum_context_window=8000,
        require_structured_output=True,
    )

    resolved = FallbackExecutor._resolve_requirements(
        request,
        original,
    )

    assert resolved.require_verified_capabilities == {
        "structured_output",
        "tool_calling",
    }

    assert resolved.minimum_context_window == 8000
    assert resolved.require_structured_output is True

    # Original requirements must not be mutated.
    assert original.require_verified_capabilities == {
        "structured_output"
    }


@pytest.mark.asyncio
async def test_no_eligible_models_prevents_api_execution():
    selector = FakeSelector(candidates=[])
    fallback = FallbackExecutor(selector)

    fallback.executor.generate = AsyncMock()

    request = GenerationRequest(
        system_prompt="System",
        user_prompt="Investigate",
        tools=[{"type": "function"}],
    )

    with pytest.raises(FallbackExecutionError):
        await fallback.generate(request)

    fallback.executor.generate.assert_not_called()

    assert (
        "tool_calling"
        in selector.received_requirements.require_verified_capabilities
    )


@pytest.mark.asyncio
async def test_normal_request_keeps_existing_selection_behavior():
    candidate = make_candidate()

    selector = FakeSelector(candidates=[candidate])
    fallback = FallbackExecutor(selector)

    expected_result = SimpleNamespace(
        provider="groq",
        model="test-model",
    )

    fallback.executor.generate = AsyncMock(
        return_value=expected_result
    )

    request = GenerationRequest(
        system_prompt="System",
        user_prompt="Explain an incident",
    )

    result = await fallback.generate(request)

    assert result is expected_result

    assert (
        "tool_calling"
        not in selector.received_requirements.require_verified_capabilities
    )

    fallback.executor.generate.assert_awaited_once()
