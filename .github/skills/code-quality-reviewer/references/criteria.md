# Code quality review criteria

Use these checks as prompts, not as a requirement to produce a finding in
every category.

## Evidence checks

- **Naming:** compare names to their actual use and local naming patterns.
  Avoid subjective renaming when a name is already understandable.
- **Readability:** look for dense expressions, misleading control flow, and
  abstractions that hide rather than clarify behavior.
- **Complexity:** cite the actual branching, nesting, or mixed responsibilities
  that make reasoning difficult. Do not apply a numeric complexity cutoff
  unless the user or repository provides one.
- **Duplication:** identify repeated non-trivial behavior and the maintenance
  inconsistency it could cause. Similar-looking code may have different
  semantics; verify before proposing consolidation.
- **Exception handling:** distinguish useful recovery/translation from
  swallowed exceptions, overly broad catches, or loss of diagnostic context.
- **Maintainability:** describe the affected change, testing, or debugging
  cost. Avoid predicting future problems without a code-based reason.

## Severity calibration

Base severity on impact visible from the snippet and confidence in the
observation. Missing call sites, configuration, or runtime context lowers
confidence; state the limitation instead of guessing. Use `INFO` for a
non-blocking suggestion, `LOW` for a small local issue, `MEDIUM` for a
meaningful maintainability risk, and reserve `HIGH`/`CRITICAL` for substantial
demonstrated impact.

## Finding checklist

Before reporting, confirm that a finding:

1. points to source evidence in the supplied code;
2. describes a concrete consequence, not only a preference;
3. offers a specific, proportionate recommendation; and
4. uses a line number only when the submitted text makes it determinable.

## Static-analysis evidence

The tool can verify parse status, declarations, parameter names, imports,
exception-handler locations, and a simple per-function branch count. Treat
these as source facts. It does not assess readability, naming intent,
duplication semantics, or actual maintenance cost. Prefix a finding description
with `Static evidence:` only when the claim is directly established by those
facts; use `Model assessment:` for judgment or inferred impact.
