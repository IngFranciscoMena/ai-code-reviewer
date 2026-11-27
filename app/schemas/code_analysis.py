from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import settings


class SupportedLanguage(str, Enum):
    PYTHON = "python"


class FindingSeverity(str, Enum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class CodeReviewRequest(BaseModel):
    language: SupportedLanguage = Field(
        description="Programming language of the submitted source code.",
        examples=["python"],
    )
    code: str = Field(
        min_length=1,
        max_length=settings.max_code_length,
        description="Non-empty source code to analyze.",
        examples=["def greet(name):\n    return f'Hello, {name}'"],
    )
    context: str | None = Field(
        default=None,
        description="Optional functional context for the code.",
        examples=["Formats a greeting for a user."],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "language": "python",
                    "code": "def greet(name):\n    return f'Hello, {name}'",
                    "context": "Formats a greeting for a user.",
                }
            ]
        }
    )

    @field_validator("code")
    @classmethod
    def reject_blank_code(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("code must not be empty or whitespace")
        return value


class CodeFinding(BaseModel):
    category: str = Field(
        min_length=1,
        description="Finding category, such as security or maintainability.",
        examples=["maintainability"],
    )
    severity: FindingSeverity = Field(
        description="Severity assigned to the finding.",
        examples=["MEDIUM"],
    )
    description: str = Field(
        min_length=1,
        description="Explanation of the issue or suggested improvement.",
        examples=["The function name does not describe its behavior clearly."],
    )
    line: int | None = Field(
        default=None,
        ge=1,
        description="One-based source line, when it can be determined.",
        examples=[3],
    )
    recommendation: str = Field(
        min_length=1,
        description="Recommended action for addressing the finding.",
        examples=["Rename the function to reflect the value it returns."],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "category": "maintainability",
                    "severity": "MEDIUM",
                    "description": "The function name does not describe its behavior clearly.",
                    "line": 3,
                    "recommendation": "Rename the function to reflect the value it returns.",
                }
            ]
        }
    )


class AppliedSkill(BaseModel):
    name: str = Field(
        min_length=1,
        description="Identifier or name of the skill applied during analysis.",
        examples=["python-quality-review"],
    )
    description: str | None = Field(
        default=None,
        description="Optional description of the skill's contribution.",
        examples=["Checks Python code quality and maintainability."],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "python-quality-review",
                    "description": "Checks Python code quality and maintainability.",
                }
            ]
        }
    )


class AnalysisResponse(BaseModel):
    skills_applied: list[AppliedSkill] = Field(default_factory=list)
    simulated: bool = Field(
        description="Whether this response was produced by the simulated provider.",
        examples=[True],
    )


class QualityReviewResponse(AnalysisResponse):
    summary: str = Field(
        description="Summary of the code quality review.",
        examples=["The code is clear overall, with one maintainability concern."],
    )
    findings: list[CodeFinding] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "summary": "The code is clear overall, with one maintainability concern.",
                    "findings": [
                        {
                            "category": "maintainability",
                            "severity": "MEDIUM",
                            "description": "The function name does not describe its behavior clearly.",
                            "line": 3,
                            "recommendation": "Rename the function to reflect the value it returns.",
                        }
                    ],
                    "skills_applied": [
                        {
                            "name": "python-quality-review",
                            "description": "Checks Python code quality and maintainability.",
                        }
                    ],
                    "simulated": True,
                }
            ]
        }
    )


class VulnerabilityReviewResponse(AnalysisResponse):
    summary: str = Field(
        description="Summary of the security review.",
        examples=["One potential input-validation issue was identified."],
    )
    findings: list[CodeFinding] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "summary": "One potential input-validation issue was identified.",
                    "findings": [
                        {
                            "category": "security",
                            "severity": "HIGH",
                            "description": "User input is incorporated into a query without validation.",
                            "line": 8,
                            "recommendation": "Validate input and use parameterized query APIs.",
                        }
                    ],
                    "skills_applied": [
                        {
                            "name": "python-security-review",
                            "description": "Checks Python code for security risks.",
                        }
                    ],
                    "simulated": True,
                }
            ]
        }
    )


class RefactoringResponse(AnalysisResponse):
    summary: str = Field(
        description="Summary of the proposed refactoring.",
        examples=["A small naming change would make the intent clearer."],
    )
    suggestions: list[CodeFinding] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "summary": "A small naming change would make the intent clearer.",
                    "suggestions": [
                        {
                            "category": "refactoring",
                            "severity": "INFO",
                            "description": "The function name is too generic.",
                            "line": 1,
                            "recommendation": "Rename it to describe the operation it performs.",
                        }
                    ],
                    "skills_applied": [
                        {
                            "name": "python-refactoring",
                            "description": "Suggests focused refactoring improvements.",
                        }
                    ],
                    "simulated": True,
                }
            ]
        }
    )


class DocumentationResponse(AnalysisResponse):
    documentation: str = Field(
        description="Generated technical documentation for the submitted code.",
        examples=["## greet\n\nFormats a greeting for the supplied name."],
    )
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "documentation": "## greet\n\nFormats a greeting for the supplied name.",
                    "skills_applied": [
                        {
                            "name": "python-documentation",
                            "description": "Produces technical documentation for Python code.",
                        }
                    ],
                    "simulated": True,
                }
            ]
        }
    )
