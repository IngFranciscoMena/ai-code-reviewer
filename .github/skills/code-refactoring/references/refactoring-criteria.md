# Behavior-preserving refactoring criteria

## Establish the baseline

Before proposing a change, identify what the code observably does: inputs,
outputs, exceptions, side effects, ordering, and relevant public interfaces.
If the snippet does not show one of these, state that it requires verification.

## Choose the smallest principle that fits

- **Single responsibility:** separate responsibilities only when they have
  distinct reasons to change or can be understood/tested independently.
- **Open/closed and dependency inversion:** introduce extension points or
  abstractions only where a real variation or dependency boundary exists.
- **DRY:** share stable knowledge, not merely similar syntax. Avoid helpers
  that combine behavior with different semantics.
- **KISS:** prefer the least complex change that meets the stated goal.
- **Separation of concerns:** keep policy, I/O, and transformation distinct
  when the current coupling obstructs a concrete change or test.

## Recommendation checklist

For each suggestion:

1. point to the source pattern that motivates it;
2. state the intended structural change;
3. explain the expected maintainability benefit;
4. state which externally observable behavior must remain unchanged; and
5. flag missing tests or context needed to verify equivalence.

Do not claim measured performance or test success without measurement.

Static analysis may verify syntax, declared structure, parameter names,
imports, exception handlers, and branch counts. Use these as navigation facts,
not as proof of poor design or behavior equivalence. Clearly separate such
facts (`Static evidence:`) from proposed improvements (`Model assessment:`).
