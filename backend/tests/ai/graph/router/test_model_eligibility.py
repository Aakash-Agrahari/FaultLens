import pytest

from app.ai.providers.base import ModelInfo
from app.ai.router.model_catalog import CatalogModel
from app.ai.router.model_eligibility import (
    ModelEligibilityEngine,
    ModelRequirements,
)


@pytest.fixture
def engine():
    return ModelEligibilityEngine()


def create_catalog_model(
    capabilities=None,
    capability_status=None,
    context_window=32000,
):
    model = ModelInfo(
        id="test-model",
        display_name="Test Model",
        capabilities=capabilities or set(),
        context_window=context_window,
        supports_structured_output=None,
        capability_status=capability_status or {},
    )

    return CatalogModel(
        provider="test-provider",
        model=model,
    )


def test_unknown_capability_is_warning_for_normal_generation(engine):
    catalog_model = create_catalog_model(
        capabilities={"content_generation"},
        capability_status={
            "content_generation": True,
        },
    )

    requirements = ModelRequirements(
        required_capabilities={"tool_calling"},
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is True
    assert any(
        "tool_calling" in warning
        for warning in result.warnings
    )


def test_unknown_verified_capability_is_ineligible(engine):
    catalog_model = create_catalog_model(
        capabilities={"content_generation"},
        capability_status={
            "content_generation": True,
        },
    )

    requirements = ModelRequirements(
        required_capabilities={"content_generation"},
        require_verified_capabilities={"tool_calling"},
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is False
    assert any(
        "Verified support for tool_calling is required"
        in reason
        for reason in result.reasons
    )


def test_verified_capability_is_eligible(engine):
    catalog_model = create_catalog_model(
        capabilities={"content_generation"},
        capability_status={
            "content_generation": True,
            "tool_calling": True,
        },
    )

    requirements = ModelRequirements(
        required_capabilities={"content_generation"},
        require_verified_capabilities={"tool_calling"},
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is True
    assert result.reasons == []


def test_capability_in_capabilities_set_counts_as_supported(engine):
    catalog_model = create_catalog_model(
        capabilities={
            "content_generation",
            "tool_calling",
        },
        capability_status={
            "content_generation": True,
        },
    )

    requirements = ModelRequirements(
        require_verified_capabilities={"tool_calling"},
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is True


def test_explicitly_unsupported_capability_is_ineligible(engine):
    catalog_model = create_catalog_model(
        capabilities={"content_generation"},
        capability_status={
            "content_generation": True,
            "tool_calling": False,
        },
    )

    requirements = ModelRequirements(
        require_verified_capabilities={"tool_calling"},
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is False
    assert any(
        "not supporting tool_calling" in reason
        for reason in result.reasons
    )


def test_multiple_verified_capabilities_are_checked(engine):
    catalog_model = create_catalog_model(
        capabilities={
            "content_generation",
            "tool_calling",
        },
        capability_status={
            "content_generation": True,
            "tool_calling": True,
        },
    )

    requirements = ModelRequirements(
        require_verified_capabilities={
            "tool_calling",
            "embeddings",
        },
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is False
    assert any(
        "embeddings" in reason
        for reason in result.reasons
    )


def test_context_window_below_preference_is_only_warning(engine):
    catalog_model = create_catalog_model(
        capabilities={"content_generation"},
        capability_status={
            "content_generation": True,
        },
        context_window=8000,
    )

    requirements = ModelRequirements(
        minimum_context_window=16000,
    )

    result = engine.evaluate(catalog_model, requirements)

    assert result.eligible is True
    assert any(
        "below the preferred" in warning
        for warning in result.warnings
    )
