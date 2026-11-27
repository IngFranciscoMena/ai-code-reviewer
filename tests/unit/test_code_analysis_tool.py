import pytest

from app.agents.providers import AnalysisOperation
from app.tools.code_analysis import (
    CodeAnalysisTool,
    CodeAnalysisToolError,
    StaticAnalysisStatus,
    StaticCheck,
)


def test_extracts_python_structure_parameters_imports_and_exceptions() -> None:
    source = (
        "import os\n"
        "from pathlib import Path\n"
        "class Worker:\n"
        "    def run(self, value, *args, **kwargs):\n"
        "        try:\n"
        "            if value:\n"
        "                return value\n"
        "        except (ValueError, TypeError):\n"
        "            return None\n"
    )

    result = CodeAnalysisTool().analyze(source, AnalysisOperation.QUALITY)

    assert result.status is StaticAnalysisStatus.COMPLETE
    assert result.syntax_valid is True
    assert [(item.name, item.line) for item in result.classes] == [("Worker", 3)]
    assert len(result.functions) == 1
    assert result.functions[0].name == "run"
    assert result.functions[0].line == 4
    assert result.functions[0].parameters == ["self", "value", "*args", "**kwargs"]
    assert result.functions[0].branch_count == 2
    assert [(item.module, item.line) for item in result.imports] == [
        (None, 1),
        ("pathlib", 2),
    ]
    assert result.exception_handlers[0].exception_types == [
        "ValueError",
        "TypeError",
    ]
    assert result.exception_handlers[0].line == 8


def test_reports_syntax_error_without_importing_or_executing_code() -> None:
    result = CodeAnalysisTool().analyze(
        "def broken(:\n    import does_not_exist",
        AnalysisOperation.DOCUMENTATION,
    )

    assert result.status is StaticAnalysisStatus.SYNTAX_ERROR
    assert result.syntax_valid is False
    assert result.syntax_issue is not None
    assert result.syntax_issue.line == 1


def test_suspicious_patterns_are_heuristics_and_do_not_disclose_literals() -> None:
    source = (
        "import subprocess\n"
        "import pickle\n"
        "API_TOKEN = 'example-secret-value-not-for-output'\n"
        "def analyze(cursor, query):\n"
        "    value = eval(query)\n"
        "    cursor.execute(f'SELECT {query}')\n"
        "    pickle.loads(value)\n"
        "    subprocess.run(query, shell=True)\n"
    )

    result = CodeAnalysisTool().analyze(source, AnalysisOperation.SECURITY)
    findings = result.suspicious_patterns

    assert {finding.rule_id for finding in findings} == {
        "credential-like-literal",
        "dynamic-code-execution",
        "dynamic-query-construction",
        "unsafe-deserialization",
        "process-invocation",
    }
    assert all(finding.classification == "heuristic" for finding in findings)
    assert all(finding.confirmed_vulnerability is False for finding in findings)
    assert "example-secret-value-not-for-output" not in result.model_dump_json()


def test_security_checks_are_not_enabled_for_unrelated_operations() -> None:
    result = CodeAnalysisTool().analyze(
        "value = eval(source)",
        AnalysisOperation.QUALITY,
    )

    assert StaticCheck.SUSPICIOUS_PATTERNS not in result.checks_performed
    assert result.suspicious_patterns == []


@pytest.mark.parametrize(
    ("source", "limits", "expected_reason"),
    [
        ("x = 1", {"max_code_length": 2}, "maximum_code_length_exceeded"),
        ("x = 1", {"max_ast_nodes": 2}, "maximum_ast_complexity_exceeded"),
        ("x = 1", {"max_ast_depth": 1}, "maximum_ast_complexity_exceeded"),
    ],
)
def test_limits_reject_oversized_or_complex_input(
    source: str, limits: dict[str, int], expected_reason: str
) -> None:
    result = CodeAnalysisTool(**limits).analyze(
        source, AnalysisOperation.QUALITY
    )

    assert result.status is StaticAnalysisStatus.LIMIT_EXCEEDED
    assert result.limit_reason == expected_reason
    assert result.functions == []


def test_skill_checks_are_limited_to_operation_allowlist() -> None:
    tool = CodeAnalysisTool()

    checks = tool.select_checks(
        AnalysisOperation.SECURITY,
        "syntax,structure,suspicious_patterns",
    )

    assert checks == [
        StaticCheck.SYNTAX,
        StaticCheck.STRUCTURE,
        StaticCheck.SUSPICIOUS_PATTERNS,
    ]
    with pytest.raises(CodeAnalysisToolError):
        tool.select_checks(
            AnalysisOperation.QUALITY,
            "syntax,suspicious_patterns",
        )


def test_skill_checks_reject_unknown_check_names() -> None:
    with pytest.raises(CodeAnalysisToolError):
        CodeAnalysisTool().select_checks(
            AnalysisOperation.QUALITY,
            "syntax,run_user_script",
        )
