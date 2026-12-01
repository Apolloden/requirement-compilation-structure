Task: audit the generated Playwright scenario test file {{path}} against the exact requirement scenarios it covers ({{scenario_ids}}). The hidden grader runs its own tests written directly from these requirements; any mismatch here makes our local check disagree with the grader.

Check ONLY for genuine defects against the requirement text:
1. Coverage & Behavioral Adequacy: every scenario ID in {{scenario_ids}} has a test(...) block, and every concrete outcome in Then is asserted (do NOT leave weak or assertion-free tests).
2. Exact Role & Name: every stated (role=x) uses the matching helper (or role(surface, "x", name)), and every accessible name matches the requirement wording verbatim.
3. Exact Scoping: scope lookups to a named region/form/navigation/dialog ONLY when the step says "in X", "within X", "from X", or "inside that form"; otherwise look up on `page`.
4. Persistence & Reload: if a scenario mentions reload/refresh or persisting across reload, await a visible save confirmation BEFORE `await page.reload()`, then assert again after reload.
5. Format-Safe Identifiers: never pass `uniqueName(...)` (which contains spaces and `[...]`) into fields that require emails/usernames (`uniqueId`) or slugs/repo names/branch names/sheet titles/file paths (`uniqueSlug`).
6. No Forbidden Patterns: zero `waitForTimeout`, zero `test.skip`/`test.only`, zero CSS/XPath `.locator(...)`, zero duplicate `const`/`let` in the same scope.

Static audit findings (fix all of these if any):
{{static_issues}}

Current test file:
{{file}}

If the file has NO defects, output ONLY:
OK

Otherwise output ONLY SEARCH/REPLACE edits (=== EDIT: {{path}} === ... === END EDIT ===) fixing the defects while keeping all valid tests intact.
