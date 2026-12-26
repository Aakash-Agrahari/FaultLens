from uuid import UUID

from app.db.database import SessionLocal

from app.ai.providers.base import GenerationRequest
from app.ai.router.provider_registry import provider_registry
from app.ai.router.provider_setup import initialize_providers
from app.ai.router.model_catalog import ModelCatalog
from app.ai.router.model_selector import ModelSelector
from app.ai.router.model_eligibility import ModelRequirements
from app.ai.router.fallback_executor import FallbackExecutor

from app.ai.tools.tool_registry import ToolRegistry
from app.ai.tools.tool_executor import ToolExecutor
from app.ai.tools.tool_calling_loop import ToolCallingLoop
from app.ai.tools.investigation_tools import register_investigation_tools


async def create_investigation_tool_loop(
    user_id: UUID,
) -> ToolCallingLoop:
    """Create a user-scoped tool-calling loop with dynamic model selection."""

    if user_id is None:
        raise ValueError("An authenticated user ID is required.")

    initialize_providers()

    catalog = ModelCatalog(provider_registry)
    catalog_result = await catalog.refresh_all()

    if not catalog_result["models"]:
        raise RuntimeError(
            "No available models for tool investigation."
        )

    selector = ModelSelector(catalog)
    fallback = FallbackExecutor(selector)

    registry = ToolRegistry()

    register_investigation_tools(
        registry=registry,
        session_factory=SessionLocal,
        user_id=user_id,
    )

    executor = ToolExecutor(registry)

    async def generate(request: GenerationRequest):
        combined_prompt = (
            request.system_prompt or ""
        ) + (request.user_prompt or "")

        estimated_tokens = max(
            1,
            (len(combined_prompt) + 3) // 4,
        )

        return await fallback.generate(
            request=request,
            requirements=ModelRequirements(
                required_capabilities={"content_generation"},
                minimum_context_window=16000,
            ),
            estimated_input_tokens=estimated_tokens,
        )

    return ToolCallingLoop(
        registry=registry,
        executor=executor,
        generate=generate,
        max_iterations=5,
    )
