# ArcFlash v4: why v3 scored lower, and the fix

## 1. What happened (ARC-Bench, 2026-11-13 19:50, ZIP `arcflash-2026-11-13-v3.zip`)

| Site | v2 (09:15) | v3 (19:50) | v3 agent time |
|---|---|---|---|
| 12306 | 108/142 | 49/142 (34.5%) | 84 min |
| BookStack | 29/35 | **35/35** | 56 min |
| Ctrip | 81/152 | **0/152** | 74 min |
| Keep | 22/33 | 23/33 | 57 min |
| PrestaShop | 0/86 | **20/86** | 77 min |
| Stack Overflow | 50/67 | **0/67** | 72 min |
| Total | 290/515, ¥16.49, score 68.44 | 127/515, ¥5.65, score 30.72 | 420 min |

Builds read: `4-arcflash-update/builds-2026-11-13/build1` = Ctrip, `build2` = PrestaShop. The 12306, Keep and Stack Overflow builds were not downloaded.

## 2. Root causes (evidence from `.arc/run.json` and `.arc/calls/`)

**R1. The endpoint was about 30 times slower, and the agent was built for a fast one.** The same test-writer call (68k input, ~4k output) took 14 to 17 s in v2 and 500 to 600 s in v3 (about 7 output tokens/s against about 220). Screenshot notes of 200 tokens took 60 to 100 s. Our v3 code changed nothing in the client, the limits or the flow (diff `8e7bdf0..ab7a57f`), so the slowness came from the endpoint, not from us. It is still slow: a probe on 2026-11-14 13:05 gave 18 tokens/s. BookStack went from 3.8 to 56 min for the same reason, with the same tokens.

**R2. The 50-minute time limit then cancelled every repair round and every restart.** All sites reached their first check after 50 minutes (Ctrip 74, PrestaShop 77), so `Budget.allows("repair")` was false at once: `no restart: time: 74.3 of 50 minutes used`. In v2 the repair rounds were where the points came from (Ctrip local 32 → 68, PrestaShop 9 → 19). v3 shipped every site's unrepaired first version. ARC-Bench has no known run-time limit (ArcFable ran 370 min) and runtime is not part of the score.

**R3. An answer cut off by the connection was treated as finished.** The Ctrip plan call (1,200 s) and both `frontend:main` calls (1,100 s and 714 s) ended with no finish reason and no usage record: the stream was closed in the middle. `llm._stream` labels that "stop", so the half answer was used as if complete:
- the Ctrip plan JSON broke off at character 37,429, which cost a full plan-fix call;
- `frontend:main` had complete `shared.jsx` and `App.jsx` but a cut `main.jsx`.

**R4. Two generations were mixed into one app.** `generate._ask` then asked again for the missing `main.jsx` only and combined it with the first answer's `shared.jsx`. The new `main.jsx` imports `isValidId` from its own `shared.jsx`, which was thrown away: `"isValidId" is not exported by "src/shared.jsx"`. Ctrip did not build; with no repair allowed (R2) the agent shipped the empty template: 0/152.

**R5. The test writer blocked the critical path.** The 8 Ctrip test calls were started first and took all 4 call slots for 10 minutes; the screenshot notes, which the plan waits for, got no slot until then. The plan started 27.7 min after the run started (PrestaShop 18.5 min).

**R6. The plan's two lists of module membership disagreed.** Ctrip's final plan had 21 pages saying `"module": "main"` while the module list put them in other modules (v2 Ctrip: 10). Code can settle this; asking the model costs a full plan-fix call (20k output tokens).

What v3 got right stays: BookStack 35/35 and PrestaShop 0 → 20 without any repair, matching the local suites.

## 3. Fixes (general: none of them looks at a site)

| # | Fix | File | Evidence |
|---|---|---|---|
| F1 | A stream that ends with no finish reason and no usage record is **cut**: continue it like a "length" answer (same continuation prompt). One that ends with no text is retried. | `llm.py` | R3 |
| F2 | When the missing files are asked for again and the new answer has **all** expected files, use that whole answer; mix only when it does not. | `generate.py` | R4 |
| F3 | Time limit for starting repairs 50 → 120 min. A **rescue round** always runs (up to 180 min) when the best version does not start: a non-starting app scores 0. A restart needs as much time as the first attempt took. | `config.py`, `pipeline.py`, `repair.py` | R2 |
| F4 | The test writer gets its own 2 call slots; screenshot notes, plan, code and repairs keep the 4 they had. | `llm.py`, `generate.py` | R5 |
| F5 | Code settles module membership: the module list wins, a page in no list joins the module it names. | `plan.py` | R6 |

Not changed: prompts, checks, repair format, plan-fix rounds (they cut PrestaShop's plan problems from about 100 to about 10), the cost cap.

## 4. Verification

1. Unit tests for F1 to F5 first (they fail on v3), then the whole suite.
2. Local paid runs on the three calibrated sites with their grader-style suites (`docs/test-inputs/README.md`); bars: BookStack ≥ 34/35, PrestaShop ≥ 15/21, Ctrip ≥ 8/18 (the v3 local results), and every run ships an app that starts. The endpoint is slow now, so these runs also test the slow case.
3. Package, unpack into an empty folder, start once.

## 5. Review (2026-11-14) and answers

Code: fixes F1 to F5 in `603027a`; review fixes in `4d1a696` (branch `arcflash-v4`).

| # | Point | Answer | Evidence or test |
|---|---|---|---|
| 1 | 12306 and Stack Overflow drops unexplained | **Open: needs downloads.** None of the four runs (v2 and v3 of both sites) is on disk. Where v2 and v3 can be compared, v3's first check was not worse: PrestaShop r0 9/86 (v2) vs 20/86 (v3). But v2 BookStack was already 34/35 at r0, so "no repairs" does not explain every drop by itself. | `.arc/run.json` rounds of the five downloaded runs |
| 2 | Errors mid-stream discard the text | **Fixed.** Text that arrived is kept and continued ("cut"); only an error before any text is retried. Each retry is now logged. | PrestaShop v3 plan phase: 2,350 s wall, 1,507 s in records → one attempt of about 828 s thrown away plus a 15 s wait. Ctrip: phases match records exactly. Tests `test_error_after_text_keeps_the_text_and_continues`, `test_error_before_any_text_is_retried` |
| 3 | The re-ask mixes answers again | **Fixed (both parts kept).** Both recorded re-asks (Ctrip, PrestaShop) returned all three files, because the task text asks for all three; so F2 would have fired 2 of 2 times. The re-ask now also shows the files already kept ("import only names they export"), so a re-ask that sends only the missing file fits them. The whole-answer rule stays: when the model resends everything, files written together fit by construction, without relying on the model to obey. Replay: the new `_ask` takes the re-ask's `shared.jsx`, which exports `isValidId`; the build error is gone. | `test_the_re_ask_shows_the_files_already_kept`, `test_a_complete_second_answer_replaces_the_first`; the remaining replay error (`formatMaskedId` in `orders_personal.jsx`) comes from recorded modules written against answer 1's `shared.jsx`. In v4, modules are written after `_ask` and see the chosen `shared.jsx`. |
| 4 | White pages get no rescue | **Fixed.** A rescue round also runs when the server starts but no smoke test passes (no page rendered). | `test_a_white_page_gets_a_rescue_round_too` |
| 5 | Calls without usage cost 0 | **Fixed (as a brake).** Tokens are estimated from characters (3.6 per token, measured 3.56 to 3.69), input counted as uncached; the record says `"estimated": true`. ARC-Bench's charged cost equals our usage-based estimate to four decimals (Ctrip ¥1.3391, PrestaShop ¥0.9153), so the platform did not charge these calls; the estimate makes the cap err high by at most ¥0.58 (Ctrip). | 2 of 63 (Ctrip) and 2 of 36 (PrestaShop) calls had no usage. Test `test_a_call_without_usage_is_estimated_from_characters` |
| 6 | Worst-case run time | **Your decision.** See below. | |
| 7 | Continuing a complete answer | **Fixed.** A cut answer that is already whole (plan JSON parses; every expected file block is closed) is not continued. Repair edits have no such check: text outside edit blocks is ignored. | `test_a_cut_answer_that_is_already_whole_is_not_continued`, `test_a_cut_plan_that_parses_is_not_continued`, `test_a_cut_plan_that_does_not_parse_is_continued` |
| 8 | Two continuations enough? | **Verified, no change.** Observed cut segments held 8.7k to 16k tokens (Ctrip plan 37,444 characters in 1,200 s; Ctrip frontend 58,377 characters in 1,100 s; PrestaShop frontend 30,931 characters in 714 s). Three segments carry at least 26k tokens; the longest v3 answers were 21,050 (Ctrip plan) and 16,095 (Ctrip frontend). A third cut falls back to a plan-fix call (plan) or a re-ask that shows the kept files (code), which is acceptable. | `.arc/calls/*.response.txt` sizes |
| 9 | Did F4 move the wait to the tests line? | **Measured below**; the wait is logged from `4d1a696` on (`waited N s for the test writer`, `test_wait_seconds`). | lane results |
| 10 | `settle_modules` | **Fixed and verified.** Code generation reads the lists; the export check (`check_static.py:302`), the layout check (`:348`) and the repair file choice (`repair.py:32`) read `page["module"]`. Before v4 they disagreed: v3 Ctrip's 21 static issues "main.jsx does not export PageOrderDetails…" were false. After settling, both sources agree. An orphan joins its module only if that stays at 8 pages or fewer. Replay of the v3 Ctrip plan: 28 problems → 7 (all 21 module mismatches gone; the 7 left are real). | `test_module_membership_is_settled_by_code`, `test_an_orphan_does_not_overfill_its_module` |
| 11 | Do the lanes test the slow path? | Counted per call below. | lane results |

### Point 6: worst-case end time for one site

There is **no documented limit**. `project_en.pdf` and the instructions name none; `key-insights.md` section 1 says "No run-time limit is known" (inferred from runs of 55 to 86 min that were not stopped). The longest single site that finished on ARC-Bench was ArcFable BookStack, 370 min. v3's 420 min is the sum of six sites that ran in parallel (about 77 min of wall time).

At 7 output tokens/s (the slowest observed), one repair round is at most: repair call 3 × 12k tokens = 86 min, edit-fix call up to 86 min, check up to 26 min (build 300 s, start 30 s, browser 1,200 s). Retries add up to about 4 min of waits per segment.

- A normal round that starts at 119 min ends by about **317 min**. No further round starts: past 120 min only a rescue may.
- A rescue round that starts at 179 min ends by about **377 min** (6.3 h).
- Typical slow case (10 to 20 tokens/s, repair answers of 12k to 36k tokens): a round takes 25 to 70 min.

If ARC-Bench has a hidden limit below about 6 h, the safe option is a hard stop: after a fixed time, every new model request fails at once and the best version ships. That is about 5 lines in `llm.py`. Not built; your call.

## 6. Downloaded 12306 and Stack Overflow runs (second review, 2026-11-14)

Folder mapping (evidence folders keep their names):

| Folder | Run |
|---|---|
| `3-arcflash/benchmark-runs/arcflashv2-build1` | v2 12306 |
| `3-arcflash/benchmark-runs/arcflashv2-build2` | v2 Stack Overflow |
| `4-arcflash-update/builds-2026-11-13/build1` | v3 Ctrip |
| `4-arcflash-update/builds-2026-11-13/build2` | v3 PrestaShop |
| `4-arcflash-update/builds-2026-11-13/build3` | v3 Stack Overflow |
| `4-arcflash-update/builds-2026-11-13/build4` | v3 12306 |

Rounds (our own tests; v2's Stack Overflow tests turned out far too strict, see `test-inputs/README.md`):

| Site | v2 r0 | v2 best (shipped) | v3 r0 = shipped | v3 plan modules |
|---|---|---|---|---|
| 12306 | 49/142 | 69/142 (graded 108) | 28/142, started and rendered (smoke 16/17) | one `main` with 19 pages (v2: 7/1/2/7) |
| Stack Overflow | 0/66 | 10/66 (graded 50) | did not build; the template shipped | one `main` with 13 pages (v2: 6/3/2/2) |

**Point 1, Stack Overflow 0/67: the same failure as Ctrip (R3 + R4).** `frontend:main` was cut at 804.6 s (no usage); the re-ask (025) held all three files; the old `_ask` kept only the re-ask's `main.jsx`, which imports `formatDate` from its own `shared.jsx`: `"formatDate" is not exported by "src/shared.jsx"`. Replayed through the `7249885` `_ask` (024 then 025): the re-ask shows the kept files, the whole re-ask answer is used, the app **builds**, `/api/health` answers 200 and `/` serves the page. Stack Overflow has one module, so this replay has no recorded extra modules in it and is faithful.

**Point 1, 12306 108 → 49: a worse first draft plus no repairs.** The plan call was cut at 1,200 s and plan-fix-1 at 549 s; plan-fix-2 was used with 13 problems, one of them "module main has 19 pages; at most 8". One frontend call then wrote all 19 pages (25.6k output tokens), and the first check fell from 49 (v2) to 28. With no repair round (the 50-min limit), that version shipped. Stack Overflow's plan had the same shape (13 pages in one module). The cause is a v3 run condition (cut plan calls and the time limit), not a v3 code change: v3 changed no plan or module logic.

**Fix: `settle_modules` splits a module over 8 pages in list order** (`main`, `main_2`, ...; a taken id is skipped; a chunk follows its module). Readers of module ids:
- code generation reads the lists: `module_imports` (App.jsx imports), `_module_pages`, `components_text`, the shell module, stubs;
- the file check reads the lists (`check_static.py:289`);
- the export check and the layout check (`:302`, `:348`) and the repair file choice (`repair.py:32`) read `page["module"]`;
- component names come from page ids only.

The split updates both the list and `page["module"]`, so all of them agree. Orphans now join their named module without a room check, because the split handles overfill. Replays: 12306 v3 13 → 12 problems (modules 8/8/3), Stack Overflow v3 27 → 26 (8/5), Ctrip v3 28 → 7 (unchanged by the split); in each, App.jsx gets one import line per module and every page's module agrees with the lists. Test `test_an_overfull_module_is_split_in_list_order`; commit `b266f1b`.

**Point 3: the endpoint ends every request by 20 minutes.** No call in any downloaded run lasted longer than 1,200.8 s. Four ended at 1,200.16 to 1,200.83 s with no usage: v3 Ctrip plan, v3 12306 plan and tests:4, v3 Stack Overflow plan-fix-2. Earlier cuts also happen (714, 805, 1,100 s). Hard-stop worst case recomputed: 240 + about 20 (request in flight) + 26 (check) ≈ **286 min**. Comment updated in `f64e202`; no constant contradicts it. Recorded in `key-insights.md`.

**Point 4: repair answers (report only, nothing changed).** 23 repair rounds in 9 runs (v2 BookStack, Ctrip, PrestaShop, 12306, Stack Overflow; local upd-BookStack, upd-PrestaShop, upd-Ctrip, v4-BookStack):
- **15 of 23 ended "length" three times** (36k tokens each). All 8 that ended "stop" were short (55 to 6,395 tokens, plus one at 21,530).
- **No FILE blocks:** every answer used EDIT blocks.
- **Mostly repetition:** 3,574 SEARCH/REPLACE pairs were written; only **406 (11%)** are unique real changes (search ≠ replace). In the 15 long rounds it is 305 of 3,422 (9%); for example 4 of 449 (upd-PrestaShop a1.2) and 9 of 265 (v4-BookStack a1.1). The rest repeat code unchanged (search = replace) or repeat earlier edits. The runaway check does not catch this, because the repetition is of multi-line blocks.
- **What a cut loses:**
  - When the model closes each block (`=== END EDIT ===`), a cut loses only the pair being written.
  - When it never writes END lines, `_blocks` drops every block: a block without its end is discarded when the next header starts. That happened in 3 rounds (v2 Ctrip a2.1, v2 PrestaShop a1.2, v2 12306 a1.1): 841 pairs lost, including 77 real changes. Each of those rounds applied nothing, which is why v2's round lists skip r1 or r2.
- **Time:** at 7 to 18 tokens/s, a 36k-token round takes 33 to 86 min, so the 120-min limit allows about one round on a slow day. v4-BookStack (`603027a`) spent 72k of its 125k output tokens (¥1.45 against v3's ¥0.64) on two such rounds that held 12 real changes in total.

**Point 5:** v2 Stack Overflow shipped 10/66 on our own tests but scored 50/67 on the grader, so our generated Stack Overflow tests are far too strict and the repairs chased them. Recorded in `test-inputs/README.md`. No change.

## 7. Paid lane results (local, 2026-11-14) and the ZIP

Earlier lanes, by the commit their processes loaded:

| Lane | Commit | Result |
|---|---|---|
| BookStack | `603027a` | 34/35 grader-style; ¥1.45, 47 min (two repetitive repair rounds: 72k output tokens, 12 real changes) |
| Ctrip | `603027a` | first check 35/152, round 1 88/152; killed when the session ended (no grade) |
| PrestaShop | `7249885` | first check 33/86; killed when the session ended (no grade) |

Final lanes, all on **`f64e202`**, started detached at 14:25:19:

| Site | Bar | Grader-style suite | Own tests r0 → shipped | Est. cost | Time | Modules after settling |
|---|---|---|---|---|---|---|
| BookStack | ≥ 34/35 | **35/35** | 28 → 35/35 (a1-r3) | ¥0.85 | 27 min | 8/8/1 (plan had 0 problems; no plan-fix call) |
| PrestaShop | ≥ 15/21 | **20/21** | 32 → 63/86 (a1-r2) | ¥2.06 | 54 min | 8/2/7 |
| Ctrip | ≥ 8/18 | **15/18** | 32 → 92/152 (a1-r3) | ¥2.52 | 71 min | 8/8/8 |

For comparison, the shipped apps scored 29/35, 0/21 and 8/18 (v2) and 35/35, 11/21 and 8/18 (v3, PrestaShop as graded). PrestaShop runs optimistic (section 5, calibration), so 20/21 is not a graded pass rate.

Per call (point 11), in all three final lanes:
- **0 cut streams, 0 re-asks, 0 retries, 0 estimated usage records.**
- Continuations only on repair answers that hit "length".
- Test-writer wait 0 s; the longest call took 662 s.

So the lanes test the normal path, and the module split (it fired in all three). The slow-path fixes rest on the replays (Ctrip, Stack Overflow, the plans) and the fault-injection tests.

Ctrip's 3 remaining failures: REQ-5.5 save recipient address, REQ-8.1 reimbursement entry, REQ-9.1 airport guide. PrestaShop's 1: REQ-6.1 reveal password and sign in.

**ZIP:** `arcflash-2026-11-14-v4.zip` (project root), built from `f64e202`: 48 entries (v3's 47 plus `prompts/kept_files.md`), no `.env`, no outputs. Unzipped into an empty folder with a fresh virtualenv from `requirements.txt`, run without a key: exit 0, ships the template layout (`package.json`, `deploy.sh`, `frontend/`, `backend/`); `deploy.sh` with `PORT=3488` answers `/api/health` 200 and `/` 200.

## 8. Graded result (ARC-Bench, 2026-11-14 15:53, ZIP `arcflash-2026-11-14-v4.zip`)

**Score 71.51, 289/515 (56.1%), ¥10.24, 9.451M tokens, 604 min (sum of six sites). Best score so far** (v2: 68.44 at 290/515 and ¥16.49). The pass count is the same as v2; the score gain is the cost factor (16.49 / 10.24)^0.1 = 1.05.

| Site | v2 | v3 | **v4** | v4 local own tests (shipped) | v4 cost | v4 time |
|---|---|---|---|---|---|---|
| 12306 | 108 | 49 | **65/142** | 69/142 | ¥2.51 | 101 min |
| BookStack | 29 | 35 | **35/35** | 34/35 | ¥1.07 | 68 min |
| Ctrip | 81 | 0 | **96/152** | 111/152 | ¥2.29 | 119 min |
| Keep | 22 | 23 | **32/33** | 31/33 | ¥0.74 | 44 min |
| PrestaShop | 0 | 20 | **39/86** | 37/86 | ¥1.70 | 143 min |
| Stack Overflow | 50 | 0 | **22/67** | 7/66 | ¥1.94 | 129 min |

Downloaded builds: `builds-2026-11-14/<site>/` (renamed from build1 to build6: build1 Ctrip, build2 Stack Overflow, build3 12306, build4 Keep, build5 PrestaShop, build6 BookStack). Evidence; do not edit.

What it showed (full analysis: `../6-arclaser/evidence.md`): no cut stream broke an app, the module split fired, the hard stop never fired, every site shipped a version that started. The endpoint ran at 11 to 17 output tokens per second (v2: 190 to 250), which explains the runtime. The next generation, ArcLaser, is planned in `../6-arclaser/`.
