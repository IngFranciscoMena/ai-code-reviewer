import ast
import re
from enum import Enum
from typing import ClassVar, Literal

from pydantic import BaseModel, Field

from app.agents.providers import AnalysisOperation
from app.core.config import settings


class CodeAnalysisToolError(Exception):
    """Raised when a skill requests an unsupported static-analysis check."""


class StaticAnalysisStatus(str, Enum):
    COMPLETE = "complete"
    SYNTAX_ERROR = "syntax_error"
    LIMIT_EXCEEDED = "limit_exceeded"


class StaticCheck(str, Enum):
    SYNTAX = "syntax"
    STRUCTURE = "structure"
    PARAMETERS = "parameters"
    EXCEPTIONS = "exceptions"
    IMPORTS = "imports"
    COMPLEXITY = "complexity"
    SUSPICIOUS_PATTERNS = "suspicious_patterns"


class SyntaxIssue(BaseModel):
    message: str
    line: int | None = None
    column: int | None = None


class FunctionInfo(BaseModel):
    name: str
    line: int
    parameters: list[str] = Field(default_factory=list)
    branch_count: int | None = None


class ClassInfo(BaseModel):
    name: str
    line: int


class ImportInfo(BaseModel):
    module: str | None
    names: list[str]
    line: int


class ExceptionHandlerInfo(BaseModel):
    exception_types: list[str]
    line: int


class SuspiciousPattern(BaseModel):
    rule_id: str
    line: int
    evidence: str
    recommendation: str
    classification: Literal["heuristic"] = "heuristic"
    confirmed_vulnerability: Literal[False] = False


class CodeAnalysisResult(BaseModel):
    status: StaticAnalysisStatus
    syntax_valid: bool | None
    syntax_issue: SyntaxIssue | None = None
    limit_reason: str | None = None
    checks_performed: list[StaticCheck] = Field(default_factory=list)
    functions: list[FunctionInfo] = Field(default_factory=list)
    classes: list[ClassInfo] = Field(default_factory=list)
    imports: list[ImportInfo] = Field(default_factory=list)
    exception_handlers: list[ExceptionHandlerInfo] = Field(default_factory=list)
    suspicious_patterns: list[SuspiciousPattern] = Field(default_factory=list)


class CodeAnalysisTool:
    SKILL_CHECKS_KEY: ClassVar[str] = "ai_code_reviewer_static_checks"
    CHECK_ORDER: ClassVar[tuple[StaticCheck, ...]] = tuple(StaticCheck)
    OPERATION_CHECKS: ClassVar[dict[AnalysisOperation, frozenset[StaticCheck]]] = {
        AnalysisOperation.QUALITY: frozenset(
            {
                StaticCheck.SYNTAX,
                StaticCheck.STRUCTURE,
                StaticCheck.PARAMETERS,
                StaticCheck.EXCEPTIONS,
                StaticCheck.IMPORTS,
                StaticCheck.COMPLEXITY,
            }
        ),
        AnalysisOperation.SECURITY: frozenset(
            {
                StaticCheck.SYNTAX,
                StaticCheck.STRUCTURE,
                StaticCheck.PARAMETERS,
                StaticCheck.EXCEPTIONS,
                StaticCheck.IMPORTS,
                StaticCheck.SUSPICIOUS_PATTERNS,
            }
        ),
        AnalysisOperation.REFACTOR: frozenset(
            {
                StaticCheck.SYNTAX,
                StaticCheck.STRUCTURE,
                StaticCheck.PARAMETERS,
                StaticCheck.EXCEPTIONS,
                StaticCheck.IMPORTS,
                StaticCheck.COMPLEXITY,
            }
        ),
        AnalysisOperation.DOCUMENTATION: frozenset(
            {
                StaticCheck.SYNTAX,
                StaticCheck.STRUCTURE,
                StaticCheck.PARAMETERS,
                StaticCheck.EXCEPTIONS,
                StaticCheck.IMPORTS,
            }
        ),
    }
    _CREDENTIAL_NAME = re.compile(
        r"(?i)(?:api[_-]?key|client[_-]?secret|password|passwd|secret|token|access[_-]?key)"
    )
    _PROCESS_CALLS = {
        "subprocess.call",
        "subprocess.check_call",
        "subprocess.check_output",
        "subprocess.Popen",
        "subprocess.run",
        "os.system",
    }
    _UNSAFE_DESERIALIZERS = {
        "pickle.load",
        "pickle.loads",
        "marshal.loads",
    }

    def __init__(
        self,
        max_code_length: int | None = None,
        max_ast_nodes: int | None = None,
        max_ast_depth: int | None = None,
    ) -> None:
        self._max_code_length = (
            settings.max_code_length if max_code_length is None else max_code_length
        )
        self._max_ast_nodes = (
            settings.max_ast_nodes if max_ast_nodes is None else max_ast_nodes
        )
        self._max_ast_depth = (
            settings.max_ast_depth if max_ast_depth is None else max_ast_depth
        )
        if min(
            self._max_code_length,
            self._max_ast_nodes,
            self._max_ast_depth,
        ) < 1:
            raise ValueError("Static analysis limits must be positive.")

    def select_checks(
        self,
        operation: AnalysisOperation,
        skill_checks: str | None = None,
    ) -> list[StaticCheck]:
        permitted_checks = self.OPERATION_CHECKS[operation]
        if skill_checks is None:
            selected = set(permitted_checks)
        else:
            requested_names = [name.strip() for name in skill_checks.split(",")]
            if not requested_names or any(not name for name in requested_names):
                raise CodeAnalysisToolError("Skill static-analysis checks are invalid.")
            try:
                selected = {StaticCheck(name) for name in requested_names}
            except ValueError as exc:
                raise CodeAnalysisToolError(
                    "Skill requests an unknown static-analysis check."
                ) from exc
            unsupported = selected - permitted_checks
            if unsupported:
                raise CodeAnalysisToolError(
                    "Skill requests a check that is not allowed for this operation."
                )
        selected.add(StaticCheck.SYNTAX)
        return [check for check in self.CHECK_ORDER if check in selected]

    def analyze(
        self,
        source_code: str,
        operation: AnalysisOperation,
        skill_checks: str | None = None,
    ) -> CodeAnalysisResult:
        checks = self.select_checks(operation, skill_checks)
        if len(source_code) > self._max_code_length:
            return CodeAnalysisResult(
                status=StaticAnalysisStatus.LIMIT_EXCEEDED,
                syntax_valid=None,
                limit_reason="maximum_code_length_exceeded",
            )

        try:
            tree = ast.parse(source_code, mode="exec", type_comments=True)
        except SyntaxError as exc:
            return CodeAnalysisResult(
                status=StaticAnalysisStatus.SYNTAX_ERROR,
                syntax_valid=False,
                syntax_issue=SyntaxIssue(
                    message=exc.msg,
                    line=exc.lineno,
                    column=exc.offset,
                ),
                checks_performed=[StaticCheck.SYNTAX],
            )
        except (RecursionError, ValueError):
            return CodeAnalysisResult(
                status=StaticAnalysisStatus.LIMIT_EXCEEDED,
                syntax_valid=None,
                limit_reason="parser_complexity_limit_exceeded",
            )

        nodes = self._bounded_nodes(tree)
        if nodes is None:
            return CodeAnalysisResult(
                status=StaticAnalysisStatus.LIMIT_EXCEEDED,
                syntax_valid=True,
                limit_reason="maximum_ast_complexity_exceeded",
                checks_performed=[StaticCheck.SYNTAX],
            )

        functions = self._extract_functions(nodes, checks)
        classes = self._extract_classes(nodes, checks)
        imports = self._extract_imports(nodes, checks)
        exception_handlers = self._extract_exception_handlers(nodes, checks)
        suspicious_patterns = (
            self._find_suspicious_patterns(nodes)
            if StaticCheck.SUSPICIOUS_PATTERNS in checks
            else []
        )
        return CodeAnalysisResult(
            status=StaticAnalysisStatus.COMPLETE,
            syntax_valid=True,
            checks_performed=checks,
            functions=functions,
            classes=classes,
            imports=imports,
            exception_handlers=exception_handlers,
            suspicious_patterns=suspicious_patterns,
        )

    def _bounded_nodes(self, tree: ast.AST) -> list[ast.AST] | None:
        nodes: list[ast.AST] = []
        pending: list[tuple[ast.AST, int]] = [(tree, 1)]
        while pending:
            node, depth = pending.pop()
            nodes.append(node)
            if len(nodes) > self._max_ast_nodes or depth > self._max_ast_depth:
                return None
            children = list(ast.iter_child_nodes(node))
            pending.extend(
                (child, depth + 1) for child in reversed(children)
            )
        return nodes

    @staticmethod
    def _extract_functions(
        nodes: list[ast.AST], checks: list[StaticCheck]
    ) -> list[FunctionInfo]:
        if StaticCheck.STRUCTURE not in checks:
            return []
        include_parameters = StaticCheck.PARAMETERS in checks
        include_complexity = StaticCheck.COMPLEXITY in checks
        functions: list[FunctionInfo] = []
        for node in nodes:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            parameters = (
                CodeAnalysisTool._function_parameters(node.args)
                if include_parameters
                else []
            )
            functions.append(
                FunctionInfo(
                    name=node.name,
                    line=node.lineno,
                    parameters=parameters,
                    branch_count=(
                        CodeAnalysisTool._branch_count(node)
                        if include_complexity
                        else None
                    ),
                )
            )
        return functions

    @staticmethod
    def _function_parameters(arguments: ast.arguments) -> list[str]:
        names = [argument.arg for argument in arguments.posonlyargs]
        names.extend(argument.arg for argument in arguments.args)
        if arguments.vararg is not None:
            names.append(f"*{arguments.vararg.arg}")
        names.extend(argument.arg for argument in arguments.kwonlyargs)
        if arguments.kwarg is not None:
            names.append(f"**{arguments.kwarg.arg}")
        return names

    @staticmethod
    def _branch_count(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
        branch_types = (
            ast.If,
            ast.For,
            ast.AsyncFor,
            ast.While,
            ast.ExceptHandler,
            ast.IfExp,
            ast.Match,
        )
        branches = 0
        pending: list[ast.AST] = list(function.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, branch_types):
                branches += 1
            pending.extend(ast.iter_child_nodes(node))
        return branches

    @staticmethod
    def _extract_classes(
        nodes: list[ast.AST], checks: list[StaticCheck]
    ) -> list[ClassInfo]:
        if StaticCheck.STRUCTURE not in checks:
            return []
        return [
            ClassInfo(name=node.name, line=node.lineno)
            for node in nodes
            if isinstance(node, ast.ClassDef)
        ]

    @staticmethod
    def _extract_imports(
        nodes: list[ast.AST], checks: list[StaticCheck]
    ) -> list[ImportInfo]:
        if StaticCheck.IMPORTS not in checks:
            return []
        imports: list[ImportInfo] = []
        for node in nodes:
            if isinstance(node, ast.Import):
                imports.append(
                    ImportInfo(
                        module=None,
                        names=[
                            alias.name
                            + (f" as {alias.asname}" if alias.asname else "")
                            for alias in node.names
                        ],
                        line=node.lineno,
                    )
                )
            elif isinstance(node, ast.ImportFrom):
                imports.append(
                    ImportInfo(
                        module=("." * node.level) + (node.module or ""),
                        names=[
                            alias.name
                            + (f" as {alias.asname}" if alias.asname else "")
                            for alias in node.names
                        ],
                        line=node.lineno,
                    )
                )
        return imports

    @staticmethod
    def _extract_exception_handlers(
        nodes: list[ast.AST], checks: list[StaticCheck]
    ) -> list[ExceptionHandlerInfo]:
        if StaticCheck.EXCEPTIONS not in checks:
            return []
        handlers: list[ExceptionHandlerInfo] = []
        for node in nodes:
            if not isinstance(node, ast.ExceptHandler):
                continue
            if node.type is None:
                exception_types = ["bare"]
            elif isinstance(node.type, ast.Tuple):
                exception_types = [
                    ast.unparse(exception_type)
                    for exception_type in node.type.elts
                ]
            else:
                exception_types = [ast.unparse(node.type)]
            handlers.append(
                ExceptionHandlerInfo(
                    exception_types=exception_types,
                    line=node.lineno,
                )
            )
        return handlers

    @classmethod
    def _find_suspicious_patterns(
        cls, nodes: list[ast.AST]
    ) -> list[SuspiciousPattern]:
        findings: list[SuspiciousPattern] = []
        for node in nodes:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                value = node.value
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    if any(
                        cls._CREDENTIAL_NAME.search(name)
                        for target in (
                            node.targets if isinstance(node, ast.Assign) else [node.target]
                        )
                        for name in cls._assigned_names(target)
                    ):
                        findings.append(
                            SuspiciousPattern(
                                rule_id="credential-like-literal",
                                line=node.lineno,
                                evidence=(
                                    "A credential-like variable name is assigned a string "
                                    "literal; the value is intentionally omitted."
                                ),
                                recommendation=(
                                    "Verify that the literal is not a real credential; "
                                    "use a secret manager or environment configuration."
                                ),
                            )
                        )
            elif isinstance(node, ast.Call):
                call_name = cls._call_name(node.func)
                pattern = cls._call_pattern(node, call_name)
                if pattern is not None:
                    findings.append(
                        SuspiciousPattern(line=node.lineno, **pattern)
                    )
        return findings

    @staticmethod
    def _assigned_names(target: ast.AST) -> list[str]:
        if isinstance(target, ast.Name):
            return [target.id]
        if isinstance(target, (ast.Tuple, ast.List)):
            return [
                name
                for element in target.elts
                for name in CodeAnalysisTool._assigned_names(element)
            ]
        return []

    @classmethod
    def _call_pattern(
        cls, node: ast.Call, call_name: str | None
    ) -> dict[str, str] | None:
        if call_name is not None and call_name.rsplit(".", 1)[-1] in {
            "eval",
            "exec",
        }:
            return {
                "rule_id": "dynamic-code-execution",
                "evidence": f"Call to {call_name}() detected; this is a review signal only.",
                "recommendation": (
                    "Review whether this dynamic execution is necessary and ensure "
                    "its inputs cannot be controlled by untrusted users."
                ),
            }
        if call_name in cls._UNSAFE_DESERIALIZERS or (
            call_name == "yaml.load" and not cls._uses_safe_yaml_loader(node)
        ):
            return {
                "rule_id": "unsafe-deserialization",
                "evidence": f"Call to {call_name}() detected; safety depends on its input and configuration.",
                "recommendation": (
                    "Review whether input is trusted and use a safe deserialization "
                    "API or loader where appropriate."
                ),
            }
        if call_name in cls._PROCESS_CALLS:
            return {
                "rule_id": "process-invocation",
                "evidence": f"Call to {call_name}() starts or delegates to a process.",
                "recommendation": (
                    "Review how arguments are constructed and whether external "
                    "input can influence the invocation."
                ),
            }
        if (
            call_name is not None
            and call_name.rsplit(".", 1)[-1] in {"execute", "executemany"}
            and node.args
            and cls._contains_dynamic_string(node.args[0])
        ):
            return {
                "rule_id": "dynamic-query-construction",
                "evidence": (
                    "A query execution call receives a formatted or concatenated "
                    "expression; parameter binding is not established by this check."
                ),
                "recommendation": (
                    "Verify the query API and bind data values using parameterized "
                    "queries rather than composing SQL syntax."
                ),
            }
        return None

    @staticmethod
    def _call_name(function: ast.AST) -> str | None:
        if isinstance(function, ast.Name):
            return function.id
        if isinstance(function, ast.Attribute):
            prefix = CodeAnalysisTool._call_name(function.value)
            return f"{prefix}.{function.attr}" if prefix else function.attr
        return None

    @staticmethod
    def _uses_safe_yaml_loader(node: ast.Call) -> bool:
        for keyword in node.keywords:
            if keyword.arg == "Loader" and isinstance(
                keyword.value, (ast.Name, ast.Attribute)
            ):
                if CodeAnalysisTool._call_name(keyword.value).endswith("SafeLoader"):
                    return True
        return False

    @staticmethod
    def _contains_dynamic_string(expression: ast.AST) -> bool:
        return any(
            isinstance(node, (ast.BinOp, ast.JoinedStr))
            for node in ast.walk(expression)
        )
