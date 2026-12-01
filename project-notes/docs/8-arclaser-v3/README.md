# ArcLaser v2 graded result and ArcLaser v3

Two parts: (1) what the graded ArcLaser v2 run scored and why tests still fail; (2) what ArcLaser v3 changes (which knobs we turn to spend more for more tests), with the measurements behind each. Agent: `requirement-compilation-structure-arcflash/`, branch `arclaser-v3` (package still `arcflash`). Graded v2 builds: `../7-arclaser-v2/builds-2026-11-15/` (evidence, do not edit): **b1 Ctrip, b2 Keep, b3 BookStack, b4 PrestaShop, b5 Stack Overflow, b6 12306** (the order differs from ArcLaser's builds).

## 1. ArcLaser v2 on ARC-Bench (2026-11-15 21:37, `arclaser-v2-2026-11-15.zip`, commit `8991a64`)

| Score | Test pass rate | Cost | Runtime (sum) | Tokens |
|---|---|---|---|---|
| **90.19 (best so far; ArcLaser 82.24)** | 70.9 % (365/515) | ¥13.11 | 566 min 14 s | 16.961 M |

| Site | Tests | Features | Score | Runtime | Cost | Own tests at ship | ArcLaser tests |
|---|---|---|---|---|---|---|---|
| 12306 | 101/142 (71.1 %) | 63.4 % | 98.45 | 140 min 53 s | ¥1.56 | 93/142 | 90 |
| BookStack | 35/35 | 100 % | 117.57 | 49 min 15 s | ¥2.77 | 35/35 | 35 |
| Ctrip | 81/152 (53.3 %) | 47.4 % | 68.79 | 106 min 33 s | ¥2.52 | 86/152 | 80 |
| Keep | 33/33 | 100 % | 135.80 | 26 min 27 s | ¥0.62 | 33/33 | 33 |
| PrestaShop | 61/86 (70.9 %) | 61.8 % | 93.22 | 105 min 46 s | ¥1.59 | 59/86 | 60 |
| Stack Overflow | 54/67 (80.6 %) | 76.9 % | 95.30 | 137 min 20 s | ¥4.04 | 49/66 | 18 |

Gains against ArcLaser: +49 tests (Stack Overflow +36, 12306 +11, PrestaShop +1, Ctrip +1), cost ¥6.76 → ¥13.11. The score rose 8 points although cost doubled: the r^γ term moved from 1.33 to 1.27 only.

**Our own tests now predict the grader** on every site (own vs graded: Ctrip 86 vs 81, PrestaShop 59 vs 61, Stack Overflow 49 vs 54, 12306 93 vs 101, BookStack and Keep 100 % both). ArcLaser's Ctrip was 129 vs 80. So the yardstick is right; what is left is that the agent does not reach 100 % on its own tests.

The agent's cost estimate ran 1.46 times above the bill this time (¥19.08 estimated, ¥13.11 billed; per site 0.36 to 0.92 of the estimate). `PLATFORM_COST_FACTOR = 2.0` is too high; the platform bills about 1.4 times our list price.

**Spending room.** r = ¥13.11 ÷ (¥0.40 × 365) = 0.090, so the cost term is 0.090^−0.1 = 1.27 (score 70.9 × 1.27 = 90.19). The leaders spend ¥16 to ¥34. At our pass rate, spending ¥26 would cost a factor 1.07 (score 84.1); spending ¥40, a factor 1.12. Every passed test adds ¥0.40 of budget, so a change that doubles cost pays off when it adds more than 6.5 % to the pass rate (24 tests at 365).

## 2. Why tests still fail (evidence)

Method: `triage_builds.py` on the six graded builds, the failure groups of the shipped version (the last repair prompt is built from it), the graded databases, and a comparison with the v2 lanes (`arclaser-v2-lanes-2026-11-15/`).

### 2.1 Four sites stopped with 39 to 74 minutes unused
| Site | Shipped at | What ended the work |
|---|---|---|
| Ctrip | 107 min | attempt 1 stalled at 75/152 (three rounds without gain) → restart; attempt 2 reached 86, then three rounds without gain. Nothing ran after attempt 2. |
| PrestaShop | 106 min | attempt 1 used 13 rounds (58/86); the continued attempt (1c) ended after three rounds without gain |
| Stack Overflow | 137 min | attempt 2 used all 14 rounds (49/66) |
| 12306 | 141 min | the continued attempt used all 14 rounds (93/142) |

The repairs only stop on round counts, and the endpoint ran at a median of 16 to 53 output tokens/s, so rounds ran out before time did. Continued rounds still pay off: in the v2 lane, Ctrip went 88 → 96 → 119 → 132 → 137 → 139 over rounds 5 to 13 of one attempt.

### 2.2 Ctrip: a long tail of small failure groups, 3 aimed at per round
At ship, Ctrip had 66 own-test failures in **35 failure groups**, most with 1 to 3 tests (Add contact, Add invoice title, Airport guide, the Change buttons of Account security, several alert messages). A round aims at the 3 largest groups. Ctrip had **9 checked rounds in 107 minutes** (a Ctrip check takes 4 to 6 min), so most groups were never aimed at.

### 2.3 First versions pass a third of our tests; repairs do the rest
First checks of the graded run: Ctrip 51 and 47/152, 12306 33/142, PrestaShop 31/86, Stack Overflow 0 and 2/66, BookStack 15 and 15/35, Keep 25/33. Between 33 % and 50 % of repair rounds improve the best version (Ctrip 3 of 9, PrestaShop 6 of 18, Stack Overflow 10 of 20, 12306 9 of 20). The early improving rounds gain 15 to 38 tests, the later ones 1 to 3. So the first version sets how far the repairs must climb, and the climb's later steps are small.

### 2.4 Our own tests choose roles for unroled messages (hypothesis, not acted on)
12306's three largest own-test groups at ship (30 tests) are one message, "Passenger added successfully.", looked up as `status` (23 tests) and `alert` (7). The spec gives it no role, and the app renders it with `role="alert"`, so the 23 `status` tests cannot pass whatever the app does. The last 12306 repair rounds aimed at them. The v2 lanes' tests use `status` for an unroled name only 1 to 3 times per site, so this was one random test-writer choice. A static check would also flag correct templated status names (Stack Overflow's "Earn count <badge>"), so it is not built.

## 3. The knobs, measured (2026-11-16)

Which settings could turn money into tests? Measured on our endpoint (the same key and URL we enter on ARC-Bench).

**Models on the endpoint** (`/models`, free): deepseek-flash (ours), deepseek-v4-pro, glm-5.2/5.3, qwen3.6/3.7/3.8, kimi-k2.6/k2.7/k3, minimax-m3. A probe (one ~400-token answer each, 2026-11-16 10:35):

| Model | Answers | Output speed | Note |
|---|---|---|---|
| deepseek-flash, thinking off (ours) | yes | 262 tok/s | |
| deepseek-flash, thinking on | yes | 254 tok/s | 526 of 919 output tokens were reasoning |
| deepseek-v4-pro, thinking off | yes | 134 tok/s | about half of flash's speed |
| deepseek-v4-pro, thinking on | yes | 96 tok/s | 1,316 of 1,731 tokens reasoning |
| qwen3.8-max | yes | 53 tok/s | 4,000 tokens of reasoning and no answer within the limit |
| glm-5.3 | yes | 71 tok/s | 2,128 of 2,591 tokens reasoning |
| deepseek-v4-flash | no | | 403 "not in the team allowed list" |
| kimi-k2.7-code | no | | 400 "no provider selected" |

No usage record carries a price, and ARC-Bench does not publish its price table. DeepSeek's public lists put V4 Pro at about 3 times V4 Flash (sources disagree on the exact numbers, and one reports a later rise). The agent now estimates Pro at 3 times flash; the graded bill will tell.

**Thinking mode:** reasoning tokens count against the answer limit. In a repair replay with thinking on, all 8,000 tokens of the repair limit were reasoning and no edit came out (two rounds in a row). Thinking needs a much larger limit (we used 32k) and costs that output in time on a slow endpoint (7 to 15 tok/s: 10k reasoning tokens = 11 to 24 min per round).

**Repair replays (3 to 4 rounds from one saved lane version each, same machine load; gain over the start):**

| Setting | PrestaShop (start 65 to 67) | Stack Overflow (start 32) |
|---|---|---|
| flash, no thinking (v2) | 67 → 65, 66, 63 (+0); 8.5 min, ¥0.31 | 33, 33, 33, 36 (+4); 18 min, ¥0.38 |
| flash, thinking | 65 → 68, 71 (+6); 23 min, ¥0.36 | 19, 18, 36 (+4); 39 min, ¥0.47 |
| pro, no thinking | 66 → 64, 0, 0 (+0) | not run |
| pro, thinking | 65 → 64, 66, 69 (+4); 24.5 min, ¥0.21 | 42, 45, 14, 14 (+13); 57 min, ¥2.23 |

Pro with thinking reasons 4k to 11k tokens per repair, flash with thinking 9k to 32k (one answer used all 32k). Costs are the agent's list-price estimates (pro at 3 times flash).

## 4. Pro for plan and code: tried and dropped

Lanes on `ef16066` (plan and code by `deepseek-v4-pro`; archived in `arclaser-v3-lanes-2026-11-16/pro-generation-ef16066/`, stopped after about 65 min): first checks **Ctrip 8/152, 12306 16/142, PrestaShop 3/86, Stack Overflow 0/66** (flash in the graded run: 51 and 47, 33, 31, 0 and 2). The failures sit on the shared layout: Ctrip's "Personal center" was missing (36 tests) and global-navigation items (19); PrestaShop's "CLOTHES" link was missing from the global navigation (31) and "Sign in" rendered twice (32). Pro's shell answers were short (Ctrip 1.6k output tokens). After 4 to 8 repair rounds the lanes stood at Ctrip 30, 12306 44, PrestaShop 45, Stack Overflow 36: below the v2 graded run's levels at that point. So pro writes no plan or code.

Two earlier lane starts were aborted for faults found in them: `aborted-1669ca0` (pro left out `=== END FILE ===` in 18 of 31 module answers; 4 stub modules shipped), `aborted-19fd116` (the cost cap would have stopped Stack Overflow's repairs).

## 5. ArcLaser v3 as built (lanes running)

Commit `973d722`, branch `arclaser-v3`, 299 unit tests green (`tests/test_arclaser_v3.py`).

| # | Change | Evidence | Where |
|---|---|---|---|
| 1 | After the last attempt the best version is repaired until the time or cost budget; rounds without gain do not stop it; when every failure group has been tried, the rotation starts again (at most 40 rounds) | 2.1, 2.2 | `pipeline.py` 6b, `repair_loop(final=True)`, `MAX_FINAL_ROUNDS` |
| 2 | A repair round that follows a round without gain is written by `deepseek-v4-pro` with thinking (32k limit); other rounds stay quick flash rounds | section 3 replays | `repair.py`, `REPAIR_THINKING`, `STRONG_MODEL` |
| 3 | A thinking request cut before its answer begins is not retried and turns thinking off for the run; a refused pro model falls back to flash for the run | the endpoint ends every request by 20 min; 403 seen for another model | `llm.py` |
| 4 | A normally ended answer whose last file block has no end line is closed | pro: 18 of 31 module answers | `blocks.close_last_file_block`, `generate._ask` |
| 5 | Cost factor 1.4 (was 2.0); caps ¥0.12 per scenario, at least ¥6 (were ¥0.08, ¥3) | v2 graded bill; v2 Stack Overflow spent ¥4.56 of ¥5.28 | `config.py` |
| 6 | The model of each call is in `calls.jsonl` and `run.json` | | `llm.py` |

## 6. Paid lanes on `973d722` (2026-11-16 13:00 to 16:15)

Outputs: `arclaser-v3-lanes-2026-11-16/` (`<site>/`, `<site>.log`, `<site>-grade.log`). Four sites in parallel on the graded v2 builds' `requirements/`. Cost is the agent's estimate with factor 1.4 (the v2 lanes' estimates used 2.0; shown here recomputed at 1.4).

| Site | Suite v3 | Suite v2 lane | Own tests v3 / v2 lane / v2 graded | Cost est. v3 / v2 lane | Minutes v3 / v2 lane | Calls, output tokens |
|---|---|---|---|---|---|---|
| Ctrip | 16/18 | 17/18 | **139** / 140 / 86 | ¥4.72 / ¥2.25 | 180 / 77 | 90, 234k |
| 12306 | 11/13 | 12/13 | **104** / 102 / 93 | ¥4.57 / ¥2.00 | 177 / 82 | 64, 202k |
| PrestaShop | 20/21 | 21/21 | **69** / 70 / 59 | ¥4.03 / ¥1.96 | 178 / 69 | 72, 200k |
| Stack Overflow | **14/14** | 13/14 | **53** / 45 / 49 | ¥5.30 / ¥2.37 | 187 / 64 | 53, 239k |
| Sum | 61/66 | 63/66 | **365** / 357 / 287 | ¥18.62 / ¥8.58 | | |

Suite failures: Ctrip "Save recipient delivery address" (also failed in the v2 lane) and "Show identified flight ground service details"; 12306 "Confirm order and reach payment" and "Pay and persist upcoming state"; PrestaShop "Reveal password and sign in". The suites vary by one test between runs of the same agent, so suite differences of one are noise.

Repair rounds: pro with thinking wrote 23 rounds and improved the best version in 13 (57 %); flash wrote 79 and improved it in 34 (43 %), though the pro rounds were the harder ones (each came after a round without gain). No pro call was cut. Pro wrote 13 to 46 % of each site's output tokens.

**Reading.** Against the v2 lanes (fast endpoint, all their rounds used by 64 to 82 min), v3 is level: +8 own tests in sum (Stack Overflow +8, the rest within ±2), suites within noise, at about twice the cost and the full 180 min. Against the graded v2 run, where the repairs stopped with 39 to 74 min unused on a slower endpoint, the v3 lanes are 78 own tests ahead; that gap is what v3's longer repairs target, but part of it is run-to-run luck (the v2 lanes reached similar numbers). Cost: ¥18.62 estimated for these four sites against ¥8.58; at the v2 graded pass rate the doubled cost lowers the score by a factor of about 1.07, so v3 pays off if it adds about 24 graded tests.

ZIP: `arclaser-v3-2026-11-16.zip` (project root, agent code `973d722`, 49 entries: `main.py`, `requirements.txt`, `arcflash/`, no `.env`). Next: the user uploads it to ARC-Bench.
