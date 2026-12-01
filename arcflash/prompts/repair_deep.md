Task: the local check of the application found persistent problems that earlier repair attempts did not solve. Diagnose the true root cause carefully before editing.

- First read the EXACT REQUIREMENT SCENARIOS below, the RUNTIME EVIDENCE (Page JS errors, Console errors, Failed API calls, ARIA snapshot, failing test lines), and the REPAIR JOURNAL showing what previous rounds already tried and why they failed.
- Do NOT repeat a failed approach from the Repair Journal. Trace the full data/control flow (UI event → API request → backend/logic/SQLite → API response → React state/render → ARIA role/name) to find the underlying bug.
- The requirement text is the authority. Fix the application. Only edit a test (tests/scenarios-*.spec.ts) if it directly contradicts a quoted sentence of the requirement text, include that quote in a comment right above the change, and NEVER delete tests, skip tests, weaken locators, or drop assertions (the harness rejects weakened test edits).
- Keep everything that works, the file structure and every export.
- Write each SEARCH/REPLACE pair once. Stop when the focused failure groups are fixed.
{{previous_note}}{{journal}}{{target_spec}}
Edit with SEARCH/REPLACE blocks. SEARCH copies lines exactly from the current file, is as short as possible and matches one place only. One EDIT block may hold several pairs:
=== EDIT: frontend/src/pages/m1.jsx ===
<<<<<<< SEARCH
(exact current lines)
=======
(new lines)
>>>>>>> REPLACE
=== END EDIT ===
To rewrite a whole file, send a file block instead (=== FILE: path === ... === END FILE ===). Output only blocks.

Current files (only those these problems involve; the others exist and stay as they are):
{{files}}

Problems:
{{problems}}
