---
name: technical-documentation
description: Generates evidence-based technical documentation for code purpose, parameters, return values, exceptions, and usage examples. Use when asked to document code or explain an API, especially for POST /code/document.
metadata:
  ai_code_reviewer_static_checks: "syntax,structure,parameters,exceptions,imports"
---

# Technical documentation

Describe the supplied code accurately for its intended technical audience.
Document only behavior supported by the code or user-provided context.

## Instructions

1. Read the full supplied code and context. Identify documented modules,
   classes, functions, types, inputs, outputs, and observable side effects.
2. Consult [the documentation guide](references/documentation-guide.md) for
   the fields and evidence requirements.
3. Explain purpose and responsibilities. For callable interfaces, document
   parameters, types/defaults when visible, return values, and exceptions that
   can be established from the implementation.
4. Add a usage example only when it can be derived from the shown interface.
   Mark any assumptions and do not invent external setup or output.
5. Keep the document concise, structured, and consistent with the language
   and conventions of the source.
6. When responding for the API, put the technical document in the existing
   `DocumentationResponse.documentation` field as in
   [the example](assets/example-output.json). Include this skill in
   `skills_applied` only when it was applied.

## Static analysis tool

Use `CodeAnalysisTool` as an objective index of parse status, declared
functions/classes, parameters, import statements, and exception-handler
locations. Use those exact names and line numbers when documenting structure.
AST output does not establish runtime return values, raised exceptions,
side-effects, or successful execution; infer those only from source-level
evidence and label uncertainty. Do not treat suspicious-pattern heuristics as
confirmed behavior or vulnerabilities.

## Evaluation criteria

- **Purpose:** states what the code does and its scope without overclaiming.
- **Parameters:** names and describes inputs; include types and defaults only
  when evident.
- **Returns:** describes the actual return value/shape and important cases.
- **Exceptions:** include explicit raises and relevant propagated failures
  only when supported by the code.
- **Usage:** example is syntactically plausible for the stated language and
  does not imply unshown dependencies or side effects.
- **Clarity:** define domain terms where needed and avoid repeating source
  line-by-line.

## Restrictions

- Do not execute the code, fabricate output, or claim examples were tested.
- Do not invent parameters, defaults, exceptions, dependencies, side effects,
  or behavior absent from the source/context.
- Do not expose credentials, personal data, or sensitive literals in
  documentation; redact or omit them.
- Do not alter API contracts or implement endpoint/business logic.

## Expected behavior

The [example](assets/example-output.json) documents the shown
`format_greeting` implementation and derives its return value from its return
expression. If exception behavior depends on a called function whose
implementation is unavailable, state that limitation.

See [the example output](assets/example-output.json).
