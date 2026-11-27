# Security review guide

Use these sources as classification and remediation references. Verify that
the observed code matches a weakness before attaching a category or identifier.
The links are authoritative reference material; they do not prove that a
particular code sample is vulnerable.

## Review procedure

1. Mark inputs that may be controlled externally and the operations they reach.
2. Check for transformations, validation, parameterization, or safe APIs along
   that path.
3. State the preconditions needed for impact (for example, attacker control of
   a value); note when the snippet does not establish them.
4. Recommend a mitigation appropriate to the source/sink and avoid returning
   or copying secret values.
5. Use severity to communicate demonstrated impact and likelihood, not merely
   the CWE number or OWASP category.

## References

- [OWASP Top 10](https://owasp.org/Top10/) — broad web application risk
  categories; use as context, not as a substitute for evidence.
- [OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
  — parameterized queries and other SQL injection prevention guidance.
- [CWE-89](https://cwe.mitre.org/data/definitions/89.html) — improper
  neutralization of special elements used in an SQL command.
- [CWE-798](https://cwe.mitre.org/data/definitions/798.html) — use of
  hard-coded credentials.
- [CWE-20](https://cwe.mitre.org/data/definitions/20.html) — improper input
  validation.
- [CWE-532](https://cwe.mitre.org/data/definitions/532.html) — insertion of
  sensitive information into a log file.

Only assign a CWE when its definition fits the evidence. Do not force a CWE
mapping for an issue that is better described without one.

## Static-analysis signals

The Python AST tool reports selected calls and credential-like string
assignments as `heuristic` signals with `confirmed_vulnerability: false`.
These signals do not establish reachability, attacker control, safe
parameterization, or runtime configuration. Describe the observed syntax
separately from the security interpretation: use `Static evidence:` for the
literal AST observation and `Model assessment:` for the risk conclusion.
Missing signals do not prove that the code is safe.
