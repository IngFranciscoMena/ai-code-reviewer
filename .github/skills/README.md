# Repository Agent Skills

These skills use the Agent Skills `SKILL.md` format and can be used
independently of any model provider. Each skill links to its own review
criteria and example output.

| Skill | Purpose | Resources | Related endpoint |
|---|---|---|---|
| [code-quality-reviewer](code-quality-reviewer/SKILL.md) | Evaluate readability, naming, complexity, duplication, exception handling, and maintainability. | [criteria](code-quality-reviewer/references/criteria.md), [example](code-quality-reviewer/assets/example-output.json) | `POST /code/review` |
| [secure-code-reviewer](secure-code-reviewer/SKILL.md) | Identify evidence-based security risks and recommend mitigations using relevant OWASP/CWE references. | [criteria and references](secure-code-reviewer/references/security-review-guide.md), [example](secure-code-reviewer/assets/example-output.json) | `POST /code/security` |
| [code-refactoring](code-refactoring/SKILL.md) | Propose behavior-preserving improvements using SOLID, DRY, KISS, and separation of concerns where relevant. | [criteria](code-refactoring/references/refactoring-criteria.md), [example](code-refactoring/assets/example-output.json) | `POST /code/refactor` |
| [technical-documentation](technical-documentation/SKILL.md) | Document purpose, parameters, return values, exceptions, and practical usage from available evidence. | [guide](technical-documentation/references/documentation-guide.md), [example](technical-documentation/assets/example-output.json) | `POST /code/document` |

Skills provide analysis instructions only. They do not implement endpoint,
service, or API validation logic.
