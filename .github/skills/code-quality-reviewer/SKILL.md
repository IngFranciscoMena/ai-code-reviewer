---
name: code-quality-reviewer
description: Reviews source code for naming conventions, readability, complexity, duplication, exception handling, and maintainability. Use when asked to assess code quality or maintainability, especially for POST /code/review.
metadata:
  ai_code_reviewer_static_checks: "syntax,structure,parameters,exceptions,imports,complexity"
---

# Code quality reviewer

Assess the supplied source without changing or executing it. Report only
actionable findings supported by the code.

## Instructions

1. Read the complete supplied snippet and its stated language/context. If the
   language or surrounding behavior is unclear, record that limitation rather
   than assuming missing code.
2. Consult [the review criteria](references/criteria.md) when a criterion
   needs interpretation.
3. Check naming, readability, complexity, duplicated logic, exception
   handling, and maintainability. Do not equate personal style preference with
   a defect.
4. For each issue, identify its category and severity, explain the observable
   evidence, include a one-based line only when it can be counted from the
   supplied snippet, and recommend a proportionate improvement.
5. Prioritize material issues; merge overlapping observations. If no
   actionable issue is evident, return an empty findings list and say so.
6. When responding for the API, use its existing `QualityReviewResponse`
   contract and the shape shown in [the example](assets/example-output.json).
   Identify this skill in `skills_applied` only when it was actually applied.

## Static analysis tool

Use the static evidence supplied by `CodeAnalysisTool` for syntax status,
function/class declarations, parameters, imports, exception handlers, and
per-function branch counts. Compare those facts with the source before making
a finding. Branch counts are indicators for review, not quality scores.
Static analysis cannot determine readability, naming intent, duplication
semantics, or maintainability by itself. Distinguish tool-backed facts from
model assessments in finding descriptions; never describe a model judgment as
statically verified.

## Evaluation criteria

- **Naming:** names communicate the role and follow conventions visible in
  the language or repository.
- **Readability:** control flow and abstractions are understandable without
  unnecessary indirection.
- **Complexity:** branches, nesting, and responsibilities make behavior
  difficult to reason about or test.
- **Duplication:** repeated logic risks inconsistent future changes; do not
  flag repetition that is clearly intentional or trivial.
- **Exceptions:** errors are caught at an appropriate boundary, not silently
  swallowed, and are not obscured by overly broad handling.
- **Maintainability:** coupling, unclear responsibilities, or fragile
  assumptions create a concrete cost to change.

Use the severity labels from the existing contract. Reserve `CRITICAL` and
`HIGH` for issues with substantial demonstrated impact; use `MEDIUM` for
meaningful but limited impact, `LOW` for minor actionable concerns, and `INFO`
for optional improvements. Explain uncertainty and do not infer runtime impact
from code that is not present.

## Restrictions

- Do not execute code, invent test results, or claim a linter was run.
- Do not invent file names, line numbers, callers, conventions, or behavior.
- Do not request or expose secrets; redact any sensitive literal in examples.
- Do not rewrite the code unless the user separately requests a change.
- Do not implement API, service, or validation behavior in this skill.

## Expected behavior

For `def f(name): return f"Hello, {name}"`, a low-severity naming suggestion
can be supported by the observable greeting behavior. Do not claim functional
incorrectness based only on the short name.

See [the example output](assets/example-output.json).
