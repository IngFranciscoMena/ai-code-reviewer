import pytest
from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.schemas import (
    CodeReviewRequest,
    DocumentationResponse,
    QualityReviewResponse,
    RefactoringResponse,
    VulnerabilityReviewResponse,
)


def test_code_review_request_accepts_python_and_optional_context() -> None:
    request = CodeReviewRequest(
        language="python",
        code="print('hello')",
    )

    assert request.language.value == "python"
    assert request.context is None


def test_code_review_request_example_validates() -> None:
    example = CodeReviewRequest.model_json_schema()["examples"][0]

    CodeReviewRequest.model_validate(example)


@pytest.mark.parametrize("code", ["", "  \n\t"])
def test_code_review_request_rejects_empty_code(code: str) -> None:
    with pytest.raises(ValidationError):
        CodeReviewRequest(language="python", code=code)


def test_code_review_request_rejects_unsupported_language() -> None:
    with pytest.raises(ValidationError):
        CodeReviewRequest(language="javascript", code="console.log('hello')")


def test_code_review_request_enforces_configured_maximum_length() -> None:
    with pytest.raises(ValidationError):
        CodeReviewRequest(
            language="python",
            code="x" * (settings.max_code_length + 1),
        )


@pytest.mark.parametrize(
    "response_model",
    [
        QualityReviewResponse,
        VulnerabilityReviewResponse,
        RefactoringResponse,
        DocumentationResponse,
    ],
)
def test_response_examples_validate(response_model: type[BaseModel]) -> None:
    example = response_model.model_json_schema()["examples"][0]

    response_model.model_validate(example)
