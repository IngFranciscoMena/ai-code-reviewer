---
name: code-refactoring
description: Identifies behavior-preserving refactoring opportunities using SOLID, DRY, KISS, and separation of responsibilities when appropriate. Use when asked to improve structure or maintainability, especially for POST /code/refactor.
metadata:
  ai_code_reviewer_static_checks: "syntax,structure,parameters,exceptions,imports,complexity"
---

# Code refactoring

Recommend small, justified structural improvements while preserving the
observable behavior of the supplied code.

## Instructions

1. Read the complete snippet and any stated requirements, tests, and context.
   If behavior depends on missing callers or side effects, mark that
   uncertainty.
2. Consult [the refactoring criteria](references/refactoring-criteria.md) and
   select only principles that address an evidenced problem.
3. Identify the current responsibility or dependency that makes the code
   harder to change, test, or understand.
4. Propose the smallest coherent refactoring. Explain what stays unchanged and
   list behavior, side effects, error handling, and interfaces that require
   verification.
5. Avoid a redesign when a local change is sufficient. Do not propose
   abstractions without a concrete reuse or separation benefit.
6. When responding for the API, follow the existing `RefactoringResponse`
   contract in [the example](assets/example-output.json). Add this skill to
   `skills_applied` only when it was applied.

## Static analysis tool

Use `CodeAnalysisTool` evidence for syntax, declarations, parameters,
imports, exception handlers, and branch counts. Use branch counts only to
locate code that may merit human review; they do not prove that a function is
hard to maintain. Static evidence describes structure, not behavioral
equivalence. Clearly distinguish tool-backed facts from model assessments,
and list behavior that still requires tests or domain context.

## Evaluation criteria

- **SOLID:** apply a principle only when a specific responsibility,
  dependency, substitution, or interface problem is visible.
- **DRY:** consolidate repeated knowledge or behavior only when the repeated
  parts have the same meaning and are likely to change together.
- **KISS:** prefer a direct solution over unnecessary layers, configurability,
  or abstractions.
- **Separation of responsibilities:** isolate behavior with a clear boundary
  and independent reason to change; do not split cohesive operations just to
  create more files or classes.
- **Behavior preservation:** preserve inputs, outputs, errors, ordering,
  side effects, and externally visible contracts unless a change is
  explicitly requested.

Use `INFO` for optional, low-risk improvements and higher severities only for
demonstrated maintainability impact. A refactoring suggestion is not
automatically a defect.

## Restrictions

- Do not execute code or claim behavior is preserved without verification.
- Do not infer hidden requirements, performance needs, or future reuse.
- Do not invent line numbers; only include one when determinable from the
  supplied source.
- Do not alter API contracts or duplicate endpoint/service implementation
  instructions.
- Do not rewrite code unless implementation is explicitly requested.

## Expected behavior

For the identical greeting expressions on lines 2 and 5 in
[the example input](assets/example-output.json), a shared helper is a
proportionate suggestion. If repeated blocks differ in important ways,
preserve their separation and explain why.

See [the example output](assets/example-output.json).
