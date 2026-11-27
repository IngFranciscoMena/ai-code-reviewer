# Technical documentation guide

Use this guide to build reference documentation from observable source
evidence. Not every section applies to every code fragment.

## Suggested structure

1. **Purpose:** concise description of responsibility and relevant scope.
2. **Interface:** parameters, types, defaults, and constraints that are
   explicit in the code.
3. **Returns:** actual return values or shape; distinguish possible branches
   when relevant.
4. **Exceptions and failures:** explicit raises and failures directly visible
   in the implementation. Mark propagated behavior as unknown if its source is
   not available.
5. **Usage:** minimal example derived from the visible interface. Label
   assumptions and avoid invented output.
6. **Side effects:** document I/O, state changes, or network activity only
   when shown by the code or provided context.

## Style and evidence

Use headings and concise language appropriate to the intended audience. Keep
names and types consistent with the source. Separate fact from inference, and
omit unsupported claims rather than filling gaps with conventional behavior.

For Python docstrings, see [PEP 257](https://peps.python.org/pep-0257/).
Python's [AST documentation](https://docs.python.org/3/library/ast.html)
describes syntax structures; parsing syntax alone does not establish runtime
behavior.

The static analysis result can verify parse status, declared function/class
names, parameter names, import statements, and exception-handler locations.
Use it to cross-check those facts. It does not prove runtime return values,
raised exceptions, or side effects.
