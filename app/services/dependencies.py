from functools import lru_cache

from fastapi import Depends

from app.agents.code_review_agent import CodeReviewAgent
from app.agents.providers import (
    AIProvider,
    AIProviderConfigurationError,
    OpenAICompatibleProvider,
    SimulatedAIProvider,
)
from app.agents.skill_manager import SkillManager
from app.core.config import AIProviderName, settings
from app.services.code_analysis import CodeAnalysisService
from app.tools.code_analysis import CodeAnalysisTool


def get_ai_provider() -> AIProvider:
    if settings.ai_provider is AIProviderName.SIMULATED:
        return SimulatedAIProvider()

    api_key = settings.ai_api_key.get_secret_value()
    if not api_key:
        raise AIProviderConfigurationError
    return OpenAICompatibleProvider(
        api_key=api_key,
        base_url=settings.ai_base_url,
        timeout=settings.ai_timeout,
    )


@lru_cache(maxsize=1)
def get_skill_manager() -> SkillManager:
    return SkillManager(enabled=settings.skills_enabled)


def get_code_analysis_tool() -> CodeAnalysisTool:
    return CodeAnalysisTool()


def get_code_review_agent(
    provider: AIProvider = Depends(get_ai_provider),
    skill_manager: SkillManager = Depends(get_skill_manager),
    analysis_tool: CodeAnalysisTool = Depends(get_code_analysis_tool),
) -> CodeReviewAgent:
    return CodeReviewAgent(
        provider=provider,
        model=settings.ai_model,
        skill_manager=skill_manager,
        analysis_tool=analysis_tool,
    )


def get_code_analysis_service(
    agent: CodeReviewAgent = Depends(get_code_review_agent),
) -> CodeAnalysisService:
    return CodeAnalysisService(agent=agent)
