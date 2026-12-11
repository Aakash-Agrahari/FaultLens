import pytest
from unittest.mock import AsyncMock, MagicMock
from types import SimpleNamespace

from app.ai.providers.base import GenerationRequest, GenerationResult
from app.ai.router.fallback_executor import (
    FallbackExecutor,
    FallbackExecutionError,
)
from app.ai.router.model_eligibility import ModelRequirements


@pytest.fixture
def anyio_backend():
    return "asyncio"


def create_fallback_executor():
    selector = MagicMock()
    executor = AsyncMock()

    fallback = FallbackExecutor(selector=selector)
    fallback.executor = executor

    return fallback, selector, executor


@pytest.mark.anyio
async def test_tool_request_requires_verified_tool_calling():
    fallback, selector, executor = create_fallback_executor()

    request = GenerationRequest(
        system_prompt="Test system",
        user_prompt="Test user",
        tools=[{"type": "function"}],
    )

    selector.select_candidates.return_value = []

    with pytest.raises(FallbackExecutionError):
        await fallback.generate(request)

    requirements = selector.select_candidates.call_args.kwargs["requirements"]

    assert "tool_calling" in requirements.require_verified_capabilities
    executor.generate.assert_not_called()


@pytest.mark.anyio
async def test_normal_request_does_not_require_tool_calling():
    fallback, selector, executor = create_fallback_executor()

    request = GenerationRequest(
        system_prompt="Test system",
        user_prompt="Test user",
    )

    selector.select_candidates.return_value = []

    with pytest.raises(FallbackExecutionError):
        await fallback.generate(request)

    requirements = selector.select_candidates.call_args.kwargs["requirements"]

    assert "tool_calling" not in requirements.require_verified_capabilities
    executor.generate.assert_not_called()


@pytest.mark.anyio
async def test_existing_requirements_are_preserved():
    fallback, selector, executor = create_fallback_executor()

    original_requirements = ModelRequirements(
        required_capabilities={"content_generation"},
        require_verified_capabilities={"structured_output"},
        minimum_context_window=8000,
        require_structured_output=True,
    )

    request = GenerationRequest(
        system_prompt="Test system",
        user_prompt="Test user",
        tools=[{"type": "function"}],
    )

    selector.select_candidates.return_value = []

    with pytest.raises(FallbackExecutionError):
        await fallback.generate(
            request,
            requirements=original_requirements,
        )

    updated_requirements = selector.select_candidates.call_args.kwargs[
        "requirements"
    ]

    assert "content_generation" in updated_requirements.required_capabilities
    assert "structured_output" in updated_requirements.require_verified_capabilities
    assert "tool_calling" in updated_requirements.require_verified_capabilities
    assert updated_requirements.minimum_context_window == 8000
    assert updated_requirements.require_structured_output is True

    # The original requirements object must remain unchanged.
    assert "tool_calling" not in original_requirements.require_verified_capabilities


@pytest.mark.anyio
async def test_no_eligible_models_prevents_api_execution():
    fallback, selector, executor = create_fallback_executor()

    request = GenerationRequest(
        system_prompt="Test system",
        user_prompt="Test user",
        tools=[{"type": "function"}],
    )

    selector.select_candidates.return_value = []

    with pytest.raises(FallbackExecutionError):
        await fallback.generate(request)

    executor.generate.assert_not_called()


@pytest.mark.anyio
async def test_normal_request_keeps_existing_selection_behavior():
    fallback, selector, executor = create_fallback_executor()

    request = GenerationRequest(
        system_prompt="Test system",
        user_prompt="Test user",
    )

    candidate = SimpleNamespace(
        provider="groq",
        model_id="test-model",
    )

    result = MagicMock(spec=GenerationResult)
    result.content = "Test response"

    selector.select_candidates.return_value = [candidate]
    executor.generate.return_value = result

    response = await fallback.generate(request)

    assert response.content == "Test response"

    executor.generate.assert_awaited_once_with(
        provider_name="groq",
        model_id="test-model",
        request=request,
    )
