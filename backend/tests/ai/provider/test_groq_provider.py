from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.ai.providers.base import AuthenticationError
from app.ai.providers.groq_provider import GroqProvider


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_groq_models_have_verified_tool_calling():
    provider = GroqProvider()

    mock_models = [
        SimpleNamespace(
            id="model-one",
            context_window=131072,
            owned_by="Provider A",
            active=True,
            object="model",
        ),
        SimpleNamespace(
            id="model-two",
            context_window=8192,
            owned_by="Provider B",
            active=True,
            object="model",
        ),
    ]

    provider._client = SimpleNamespace(
        models=SimpleNamespace(
            list=AsyncMock(
                return_value=SimpleNamespace(data=mock_models)
            )
        )
    )

    models = await provider.list_models()

    assert len(models) == 2

    for model in models:
        assert "tool_calling" in model.capabilities
        assert model.capability_status["tool_calling"] is True
        assert (
            model.metadata["capability_sources"]["tool_calling"]
            == "Groq official Tool Use documentation"
        )


@pytest.mark.anyio
async def test_groq_model_without_id_is_skipped():
    provider = GroqProvider()

    mock_models = [
        SimpleNamespace(
            id=None,
            context_window=8192,
            owned_by="Unknown",
            active=True,
            object="model",
        ),
        SimpleNamespace(
            id="valid-model",
            context_window=8192,
            owned_by="Provider",
            active=True,
            object="model",
        ),
    ]

    provider._client = SimpleNamespace(
        models=SimpleNamespace(
            list=AsyncMock(
                return_value=SimpleNamespace(data=mock_models)
            )
        )
    )

    models = await provider.list_models()

    assert len(models) == 1
    assert models[0].id == "valid-model"


@pytest.mark.anyio
async def test_groq_model_discovery_requires_configuration():
    provider = GroqProvider()
    provider._client = None

    with pytest.raises(AuthenticationError):
        await provider.list_models()
