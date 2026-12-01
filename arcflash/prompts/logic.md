Task: write pure, self-contained domain logic in backend/logic.js and fast unit tests in backend/logic.test.js covering the non-trivial algorithmic responsibilities from the plan:
{{domain_logic}}

Rules:
- backend/logic.js is a pure ES module with zero Express/SQLite dependencies (Node built-ins only if needed). Export clear, well-named functions that backend/app.js will import and call.
- Handle edge cases described in the requirements cleanly (cycles/invalid inputs, empty states, formatting, boundary conditions, determinism).
- backend/logic.test.js uses Node's built-in `import test from "node:test"; import assert from "node:assert/strict";` and imports from `./logic.js`. Test both normal cases and tricky edge cases from the requirements and scenarios. Keep tests fast (<1 s total) and deterministic.

Output exactly two file blocks in this order and nothing else:
=== FILE: backend/logic.js ===
(the code)
=== END FILE ===
=== FILE: backend/logic.test.js ===
(the unit tests)
=== END FILE ===
