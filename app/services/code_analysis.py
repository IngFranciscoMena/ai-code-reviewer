from app.agents.code_review_agent import CodeReviewAgent
from app.schemas.code_analysis import (
    CodeReviewRequest,
    DocumentationResponse,
    QualityReviewResponse,
    RefactoringResponse,
    VulnerabilityReviewResponse,
)


class AnalysisServiceError(Exception):
    """Raised when the analysis service cannot complete an operation."""


class CodeAnalysisService:
    def __init__(self, agent: CodeReviewAgent) -> None:
        self._agent = agent

    def review_quality(self, request: CodeReviewRequest) -> QualityReviewResponse:
        return self._agent.review_quality(request)

    def review_security(
        self, request: CodeReviewRequest
    ) -> VulnerabilityReviewResponse:
        return self._agent.review_security(request)

    def suggest_refactoring(self, request: CodeReviewRequest) -> RefactoringResponse:
        return self._agent.suggest_refactoring(request)

    def generate_documentation(
        self, request: CodeReviewRequest
    ) -> DocumentationResponse:
        return self._agent.generate_documentation(request)
