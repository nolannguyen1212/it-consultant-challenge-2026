---
name: nolan-code-style
description: Apply Nolan Nguyen's preferred coding style when writing, modifying, refactoring, or reviewing source code. Use for implementation work across languages when code should be clean, concise, explicit, easy to follow, easy to maintain, fully typed, free of comments, and free of unnecessary abstractions. Combine with project-specific formatters, linters, tests, and repository conventions.
---

# Nolan Code Style

Optimize first for correctness and readability, then for brevity. Never shorten code at the cost of hiding behavior. A maintainer new to the code must be able to read, change and extend it without asking anyone.

## Write clear code

1. Keep functions focused on one responsibility.
2. Use precise names that reveal intent: name variables after what they hold, functions after what they do, types after what they represent.
3. Prefer straightforward control flow, guard clauses, and early returns over deep nesting.
4. Make inputs, outputs, state changes, errors, and side effects explicit.
5. Keep related logic together and separate unrelated concerns.
6. Reuse an existing abstraction when it fits; create a new one only after a concrete repeated need appears.
7. Prefer pure functions; keep I/O at the edges.

## Keep code concise

1. Remove duplication, dead code, redundant wrappers, unnecessary branches, and needless temporary variables.
2. Prefer the smallest implementation that fully handles the required behavior and relevant edge cases.
3. Avoid speculative extensibility, premature generalization, clever one-liners, and compressed expressions that require rereading.
4. Follow the repository's established patterns unless they create a correctness or maintainability problem.

## No comments

1. Do not write comments in code: no line comments, block comments, doc comments, section banners, or commented-out code.
2. Express every intent through names, types, and structure instead. If code needs a comment to be understood, rename, extract a well-named function or constant, or introduce a type until it does not.
3. Encode units, formats, and constraints in names and types (for example `IsoDateTime`, `leadHours`, `dispatchCutoff`), not in comments.
4. Put reasoning that cannot live in code, such as business rules, assumptions, and design decisions, in project documentation or the commit message, never in the source file.
5. Remove any existing comment touched by a change, after moving its information into names, types, or docs.
6. Only exceptions: directives a tool requires to work (for example a shebang or a license header the repository mandates).

## Type cleanly

1. Never use `any`, implicit `any`, or `as any`. Use `unknown` at untrusted boundaries and narrow it with explicit checks.
2. Avoid type assertions (`as`) and non-null assertions (`!`); prove the type through narrowing instead. Allowed only for `as const`.
3. Give every exported function explicit parameter and return types.
4. Prefer string literal unions over enums, `boolean` flags, or loose `string` for closed sets of values.
5. Model distinct concepts as distinct named types, even when they share a primitive, so a date cannot be passed where a time is expected.
6. Use discriminated unions for values with variants; handle every variant and make the default case unreachable.
7. Keep types small, flat, and readable. Avoid deeply nested generics, conditional types, and type-level tricks when a plain type works.
8. Mark data that must not change as `readonly`.
9. Keep the strictest compiler settings the project allows (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`).

## Preserve quality

1. Handle errors at the appropriate boundary; do not silently swallow failures.
2. Preserve type safety and data invariants.
3. Add or update focused tests for changed behavior.
4. Run the relevant formatter, linter, type checker, and tests defined by the repository.
5. Review the final diff and simplify once more without expanding scope.

## Review checklist

- Can a maintainer understand the main path in one pass?
- Is every abstraction justified by current behavior?
- Is the code free of comments, and still clear without them?
- Is there any `any`, unchecked assertion, or loose type that a precise type could replace?
- Are edge cases and errors visible rather than hidden?
- Could a new maintainer change this safely without reading anything else?
- Is there any shorter implementation that remains equally clear and correct?
