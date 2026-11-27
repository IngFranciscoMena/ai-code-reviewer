from fastapi import APIRouter, Depends

from app.schemas.code_analysis import (
    CodeReviewRequest,
    DocumentationResponse,
    QualityReviewResponse,
    RefactoringResponse,
    VulnerabilityReviewResponse,
)
from app.services.code_analysis import CodeAnalysisService
from app.services.dependencies import get_code_analysis_service

router = APIRouter(prefix="/code", tags=["code"])


@router.post(
    "/review",
    response_model=QualityReviewResponse,
    summary="Review code quality",
    description=(
        "Returns a simulated review of code quality and maintainability. "
        "The source code is not executed."
    ),
    responses={500: {"description": "Internal analysis service error."}},
)
def review_code(
    request: CodeReviewRequest,
    service: CodeAnalysisService = Depends(get_code_analysis_service),
) -> QualityReviewResponse:
    return service.review_quality(request)


@router.post(
    "/security",
    response_model=VulnerabilityReviewResponse,
    summary="Review code security",
    description=(
        "Returns a simulated assessment for potential vulnerabilities. "
        "The source code is not executed."
    ),
    responses={500: {"description": "Internal analysis service error."}},
)
def review_security(
    request: CodeReviewRequest,
    service: CodeAnalysisService = Depends(get_code_analysis_service),
) -> VulnerabilityReviewResponse:
    return service.review_security(request)


@router.post(
    "/refactor",
    response_model=RefactoringResponse,
    summary="Suggest code refactoring",
    description=(
        "Returns a simulated refactoring response. "
        "The source code is not executed."
    ),
    responses={500: {"description": "Internal analysis service error."}},
)
def refactor_code(
    request: CodeReviewRequest,
    service: CodeAnalysisService = Depends(get_code_analysis_service),
) -> RefactoringResponse:
    return service.suggest_refactoring(request)


@router.post(
    "/document",
    response_model=DocumentationResponse,
    summary="Generate technical documentation",
    description=(
        "Returns a simulated documentation response. "
        "The source code is not executed."
    ),
    responses={500: {"description": "Internal analysis service error."}},
)
def document_code(
    request: CodeReviewRequest,
    service: CodeAnalysisService = Depends(get_code_analysis_service),
) -> DocumentationResponse:
    return service.generate_documentation(request)
