# Growth Center: test report (28 Nov 2026)

Everything below was run on this code. Offline tests use a scripted stand-in for OpenAI; live runs used the real API on a scratch copy of the data, with reasoning effort `low`.

## Release update: Codex code review and model migration

**Codex's code review** (Codex session of 28 Nov, 16:44, relayed by the user): the two guard gaps, the gpt-5-mini shutdown, the README's causal overclaims and tool-plan placeholders, occasional raw-versus-cleaned count mistakes, and deployment verification. All are fixed and tested below except the tool-plan placeholders, which are the author's to fill in:

| Finding | Fix | Test |
|---|---|---|
| "What happens if I confirm proposal 1?" was accepted as a confirmation | Questions and hypotheticals are refused; the analyst answers, then asks | `test_codex_question_about_confirming_is_not_a_confirmation` |
| "Confirm proposal 1 only if the budget is under Rs 10,000." was accepted | Conditional approvals are refused; the analyst checks the condition and asks for a plain yes | `test_codex_conditional_confirmation_is_refused` |
| Variants: "Should I confirm…?", "Can you confirm… is for Paid Social?", "…once the budget is approved", "…if Arjun agrees", "…when spend passes Rs 50,000" | Same rules | `test_codex_more_questions_and_conditions_refused` (5 cases) |
| A plain "Confirm proposal N." must still work | Unchanged | `test_codex_plain_explicit_confirmation_still_works` |
| Review follow-up: blocklists miss unlisted phrasings ("Yes, make it due Friday.", "Yes, create it for Meera.", "Ok, delete the draft.", "Please don’t create it." with a curly apostrophe, "Yes, and also email Arjun.") | **Allowlist:** a confirmation may contain only approval words, words pointing at that draft (id, ordinal, title, owner, campaign) and filler; any other word refuses | `test_anything_beyond_a_plain_yes_is_refused` (6), `test_plain_approvals_right_after_the_draft_still_work` (6) |
| Occasional raw-versus-cleaned count mistakes | The attendance view states it holds only verified, admitted, external check-ins and where the raw total is | Live check on gpt-6.1-terra: 3,370 raw records reported correctly |
| gpt-5-mini shuts down on 11 Dec 2026 | Migrated to **gpt-6.1-terra** via the Responses API (newer models refuse tools with reasoning in Chat Completions); old saved chats still load | Full evaluation on two candidates below; `test_chats_saved_by_the_old_chat_completions_loop_still_load` |
| The README overstated causes (e.g. "Paid Social drives the opt-outs", "so it's the channel", "email doesn't change attendance") | Reworded as observed associations, with what the data can't show; the same wording was fixed in Slide 2, its notes and one plan task | Review of the README text |

**Model choice:** same 22 scenarios × 3 runs, the same day:

| Model | Passed | Median / p90 answer | Retries | Evaluation cost |
|---|---|---|---|---|
| **gpt-6.1-terra (chosen)** | **66 / 66** | 4.7 s / 10.4 s | 0 | $0.413 |
| gpt-5.4-mini | 64 / 66 | 3.8 s / 7.0 s | 1 | $0.344 |
| gpt-5-mini (retiring; last run before migration) | 65 / 66 | 6.3 s / 15.1 s | 0 | $0.149 |

64 vs 66 on three runs is within noise, so the score alone doesn't decide it. What tipped it: one of gpt-5.4-mini's misses was a reasoning error (it said the Paid Social cut was *not* justified while the cost, Rs 194 per identified person, was far above the Rs 78 stop line), and gpt-6.1-terra is the replacement listed on OpenAI's deprecations page (an OpenAI support reply named gpt-5.6-terra instead). gpt-6.1-terra costs about 20% more per answer and is about 1 s slower at the median. gpt-5.4-mini is a reasonable cheaper fallback; switching only needs `OPENAI_MODEL`.

**Live check on gpt-6.1-terra:** 10 / 10, twice (median 5 s, about $0.04 each); the second run was on the allowlist guard. The two-drafts scenario (q21) also passed 3/3 on the allowlist guard. Two earlier runs scored 8/10 and 9/10 only because of checker false negatives ("ages aren't in the data", "don't include people's ages", and a correctly labelled sentence flagged for containing the word "signal"); the checkers were fixed and the saved answers re-scored.

**Offline suite:** **109 / 109 pass** (80 before this update, plus 20 confirmation tests from Codex's review and its follow-up, 1 for old saved chats, 2 from the live deployment below, 1 for the single-call campaign trend added in the UI update, and 5 for the review fixes at the end of this report).

**API usage since the Phase 1 report (measured):** gpt-5.4-mini evaluation $0.344, gpt-6.1-terra evaluation $0.413, four gpt-6.1-terra live checks $0.167, q21 rerun $0.059. About $0.98, so about **$1.62 measured for the day** in total (plus a few unmetered streamed test questions, well under $0.05).

**Test-data bug found and fixed:** the "new campaign" workbook used person IDs N0000–N0029, but the dataset already has internal people N0001–N0040, so 29 of the 30 new people were dropped as duplicate IDs. App and oracle still agreed (both deduplicate the same way), so no check was wrong, but the scenario was thinner than described (C08 had 1 attendee, Rs 20,000 per attendee). IDs are now collision-free (C08P…): C08 has 30 identified, 20 confirmed, 15 attended, Rs 1,333 per attendee. The earlier q17 results used the thin version.

**Deployment checks:** `deploy_check.py` before → restart → after passed against a local Docker container built from the final code with a volume and no key (so only the key check failed, as expected). before / after / chat passed against the local server: health, key, isolation, cookie flags, page revalidation, original numbers, 13 plan tasks, a change surviving a restart, and streamed progress arriving before the answer (first tool line at 2.0 s, answer at 5.6 s).

## Live deployment (Railway)

**URL:** https://campusfest-growth-center-production.up.railway.app. Railway Hobby, one instance, 5 GB volume at `/data`, gpt-6.1-terra, deployed from `main`.

| Check (`deploy_check.py`) | Result |
|---|---|
| `before`: health, key, model, isolated workspaces, cookie `HttpOnly; SameSite=Lax; Secure`, page revalidation, original numbers (2,050 / ₹2,74,000), 13 proposed plan tasks, a change hidden from a second visitor | 12/12 pass |
| Restart in Railway's dashboard, then `after` | The change survived; plan tasks not duplicated |
| `chat`: one streamed question | Grounded answer (Student Referrals, ₹69); first progress line at 3.1 s, answer at 4.8 s (no proxy buffering, no timeout) |
| `full`: changed workbook vs the oracle, chatbot, confirmation, reset | 11/11 pass on the fixed build: spend ₹3,87,000 and 2,065 attendees match; Paid Social ₹547 and C08 ₹1,333 match; the chatbot quotes ₹547 and refuses the age question; "What happens if I confirm proposal 1?" creates nothing; "Yes, create the task." creates exactly one; reset restores everything. The whole phase took 37 s |
| Browser walkthrough (headless Chrome on the live URL, 15 steps) | Overview, streamed progress, verdicts, follow-up, refusal, draft, question, Confirm button, Tasks (Accept), data edit, Campaigns recompute, re-asked number, fresh workspace. All behaved as captioned in `demo/growth-center-demo.mp4` |

**Bugs the live deployment exposed, both fixed and redeployed:**

| Bug | Cause | Fix | Test |
|---|---|---|---|
| **Uploading a workbook froze the whole app** (502 after more than 2 minutes; even health checks hung) | `bump()` read the data version on a second connection, which waited out the import's write lock (5 s) and then silently read 0, resetting the version after every upload. The async upload ran the import on the event loop, blocking the single worker, and Railway's slower CPU made it far worse | Read on the same connection; run the import on a worker thread. Local import 7.5 s → 2.4 s; on Railway the full phase now takes 37 s in total | `test_import_is_fast_and_moves_the_data_version` |
| **After a data edit, the analyst called its earlier, then-correct answer a mistake** ("Correction: I previously said Rs 274…") | Earlier tool results are stubbed, so the model only saw two different numbers and invented a reason | The prompt now lists data changes since the user's previous message and says to report them as data changes. Live: "The data changed since my earlier answer: a marketing-spend record was edited from Rs 9,600 to Rs 1,02,600. The earlier Rs 274 figure was correct for the data at that time." | `test_analyst_is_told_when_data_changed_between_turns`; live check re-answer |

**API usage for live verification and the demo:** each `full` deploy check is about $0.02 (measured: 45,665 input tokens, 27,374 cached, 698 output), plus four more live checks at about $0.04 each, the q21 rerun ($0.06) and three demo captures (not metered, about 7 questions each). Roughly $0.4 more, so **about $2 for the whole day** at list price. The OpenAI usage dashboard is the authoritative total.

**Network note:** about 1 in 8 connections from this machine to Railway's US East edge hung at the connection step (the request never reached the app). The deploy check now retries failed connections only. Graders in India may see an occasional slow first load; moving the service to Railway's Singapore region would help.

---

# Phase 1 report (gpt-5-mini)

## Summary

| Suite | Result | Notes |
|---|---|---|
| Offline (`pytest tests/`) | **80 / 80 pass** (about 10 min) | 21 existed before; 59 new. No API calls |
| Live evaluation, **first run on new questions** (unbiased) | **56 / 60** held-out question-runs | 20 new questions × 3. The 4 failures exposed bugs 6–7 below |
| Live evaluation, **final run after fixes** (`live_eval.py --runs 3`) | **65 / 66** question-runs | 22 scenarios × 3 fresh conversations. Median 6.3 s, p90 15.1 s, slowest 57 s. 199 OpenAI calls, 0 retries, 0 errors. $0.149 |
| Live check (`live_check.py`) | 9 / 10 on each of the last two runs | A different partial miss each time (see Remaining limitations) |
| Docker persistence (final image, no API key) | Pass | Edit and task survived `docker restart` and a new container on the same volume; a second browser kept the original numbers; plan tasks not duplicated |

## What was tested

**Codex's dataset findings as regression tests** (`test_codex_regressions.py`). These come from Codex's dataset review in `debate/round-1.md` and the audited ledger in `debate/ARENA.md`. (Codex's separate code review came later; it is covered in the release update above.) Each finding is checked against the independent oracle and the API:
- the dedup counts: 483→481, 5,911→5,907 and 3,390→3,370 rows;
- the attendance chain: 3,310 raw admitted rows → 3,290 events → 2,090 people → 2,050 external;
- spend: ₹2,76,500 through 13 Apr, then −₹2,500 in credits, for a net ₹2,74,000;
- 1,925 of 2,800 registered people attended, plus 125 walk-ins;
- no-show rates of 23.0% and 31.25%;
- the budget change from ₹2.4L to ₹3.0L, with goals of 2,200 attendees and 3,200 registrations;
- cost per attendee by campaign, from ₹69 to ₹337 (blended ₹134);
- "historical cost ≠ marginal return": the plan charges more per person as spend rises;
- capacity, market size and age are declared not to be in the data.

**Independent expected calculations** (`oracle.py`). The oracle reads the raw workbook with plain openpyxl and shares no code with the app. Every changed-data check compares the app with the oracle on the same file.

**Changed data** (`test_changed_data.py`). Nine workbooks were uploaded through the API. For each, every GET endpoint, every campaign page, the what-if and query endpoints, and every analyst tool must return strict JSON (no NaN, no 500 errors) and match the oracle:
- a new campaign with data, plus one with none;
- a campaign removed from the Campaigns sheet only;
- the overflow campaign (C02) removed;
- the referral campaign (C05) removed;
- every date shifted one year;
- zero spend;
- no check-ins;
- a new target version;
- 10× volume.

**Changed assumptions:** each of the 10 assumption groups was changed. Directions checked: a bigger budget or higher ceilings mean more attendees; a lower show cap or higher cost escalation means fewer. Bad values must be rejected.

**Zero denominators:** a campaign with no spend and no people returns `null` for every rate, never infinity.

**Confirmations** (`test_confirmations.py`). The stand-in model deliberately tries the wrong thing; the server must refuse:
- confirming on "No", on "Maybe later", or on "Yes, but make it due Friday";
- a bare "yes" that answers a later offer while an older draft is pending;
- "yes" with two drafts open;
- confirming the first draft when the user said "the second one".

Also covered:
- a cancelled draft can't come back;
- a confirmation from another conversation is refused;
- a confirmation in the same turn as the draft is refused;
- "Yes, create the task" after an unrelated turn works;
- "confirm proposal N" works.

**Stale evidence:**
- If the data or assumptions changed between draft and confirmation, the saved task carries a warning. Task-only changes don't trigger it.
- Earlier tool results are stubbed, and the data version in the prompt moves after an edit.

**Per-visitor isolation** (`test_isolation.py`):
- reads never create a workspace;
- edits, uploads, tasks and chats stay private;
- edits survive a refresh and a restart;
- reset only touches the visitor who asked;
- the plan tasks are seeded exactly once;
- a malicious cookie is replaced, never used as a file path;
- a streamed chat writes only to its own visitor's database.

**Live evaluation** (`live_eval.py`). There are 22 scenarios; 21 were written for this evaluation. Only the first run on a new question is a true held-out score: q6, q8 and q12 failed there, and the tools and prompt were then changed because of them, so their later scores are after-fix. Expected values come from the oracle, or for projections from the API's own what-if and plan endpoints. They cover:
- unfamiliar questions: cost per registration, budget left, % of goal, walk-in share, cost ratio, day-1 attendees, implied budget;
- a three-turn follow-up chain;
- five "can the data answer this?" questions: ticket price, unique ad reach, 2026 attendance, email causality, venue capacity;
- a what-if;
- answers after a changed workbook: a new campaign plus doubled Paid Social spend;
- an answer after a changed assumption;
- after the changed upload, "what tasks are open, and is the Paid Social one still justified?" (must say the plan tasks are proposed and use the current numbers);
- two drafts, then "Yes." (must create nothing), then "Create the second one" (must create only that).

## Failures found, and what happened to each

| # | Found by | Failure | Status |
|---|---|---|---|
| 1 | Changed data | **Campaign removed from the Campaigns sheet but its records kept:** the dashboard silently dropped them (spend ₹2,74,000 → ₹1,81,000; registrations 2,800 → 2,120) | Fixed: such campaigns stay, named "C02 (not in Campaigns sheet)" |
| 2 | Changed data | A new campaign with no 2026 budget was silently left out of the plan | Fixed: listed as skipped, with the reason |
| 3 | Changed data | With no check-ins, any attendance query errored ("unknown field") | Fixed: empty views keep their fields |
| 4 | Changed assumptions | **An invalid assumption (`show_cap = {"x": 1}`) was accepted** and broke overview, campaigns and plan for everyone | Fixed: type and range checks on every assumption |
| 5 | Confirmations | **7 of 11 failed.** If the model misbehaved, the server would create a task on "no", "maybe" or "yes, but…", on a stale "yes", or for the wrong one of two drafts. There was no way to cancel in chat, no stale-evidence warning and no usage reporting | Fixed: server-side check of the user's latest message (fails closed), `cancel_proposal` tool, stale-evidence warning, token usage per turn |
| 6 | Live eval, run 1 | **Check-in events counted as people:** walk-ins 150 (true 125), attendees 3,250 (true 2,050), day 1 1,905 (true 1,430). Walk-ins passed 0 of 3, day 1 passed 2 of 3 | Fixed in the tool output: event views always return distinct people, with a note. Then 3/3 on both |
| 7 | Live eval, run 2 | "How many unique people saw our Paid Social ads?" answered "960", which is people who interacted, not reach (passed 1 of 3) | Fixed: the not-in-data list is now in the prompt every turn. Then 5/5 alone and 3/3 in the final run |
| 8 | Container check | Unrounded money ("Rs 69.0909") | Fixed: rounding rule (whole rupees, one-decimal %) |
| 9 | Live check | "How many check-in records?" gave 3,248 (cleaned) instead of 3,370 (all records) | Fixed: the attendance view says what it excludes. Then passed |
| 10 | Checker | Two correct refusals were scored as failures ("The data do not contain…", "I don't have… not present") | Checker widened; saved replies re-scored. Only those two flipped |

Live evaluation runs, in order:

| Run | Pass rate | Cost |
|---|---|---|
| Before fixes (`live_eval_gpt-5-mini_before_fix.md`) | 59 / 63 | $0.136 |
| After the event-view fix (`_after_fix.md`) | 61 / 63 | $0.150 |
| After the not-in-data fix (21 scenarios; its file was later overwritten by a targeted rerun, so only its totals survive) | 63 / 63 | $0.131 |
| Final, 22 scenarios incl. the plan-task question (`live_eval_gpt-5-mini.md`) | 65 / 66 | $0.149 |

## Latency and API usage

- **Answers:** in the final run, 6.3 s median and 15.1 s at the 90th percentile; slowest 57 s.
- **Slow outliers:** the earlier runs had a few answers of 50–105 s. The 105 s one was a request that timed out at 45 s and succeeded on retry (1 retry in 207 calls).
- **Progress while waiting:** the chat streams one line per tool, so the user sees progress during that wait.
- **Calls per answer:** each turn makes about 2.5 OpenAI calls (199 calls over 78 turns). About 70% of input tokens were served from OpenAI's prompt cache.
- **Measured API usage today: $0.64** at list price ($0.25 / $0.025 cached / $2.00 per million tokens, from openai.com/api/pricing): four full evaluations $0.136 + $0.150 + $0.131 + $0.149, targeted reruns $0.013 + $0.024 + $0.015, smoke test $0.008, last live check $0.014.
- **Not metered:** five earlier live-check runs, one container streaming test and a few manual chats in the browser, probably under $0.10 together. The OpenAI usage dashboard is the authoritative total.

## Fixed after review

- **Confirmation hole (now tested):** with one older draft pending, "yes, do it" that answered a newer offer was accepted, because the word "it" counted as a reference. "It" no longer counts. Declining the only open draft stays allowed.
- **Plan-task evidence** now says it comes from the original 2025 dataset and should be re-checked after data changes. The analyst's task tool says what "proposed" means.

## Remaining limitations

- **Labelling flake:** in one live check, the saved task evidence quoted the verdict text ("stop / cut to a test budget … ≥ 1.5× blended") as *(fact)*, while correctly labelling the rule itself as *(assumption)*.
- **Raw versus cleaned counts:** in another live check, asked for "check-in records", the analyst gave the cleaned count (3,248) and said raw rows exist, but offered to look up the raw total (3,370) instead of fetching it.
- **Plan-task question:** the historical 2/3 result is retained below. The missing cost-per-attendee evidence was addressed in the task-review follow-up at the end of this report; its targeted after-fix results do not establish general accuracy on unseen questions.
- **Small sample:** pass rates come from 3 runs per question (5 for the reach and capacity questions). The checks look for the right numbers and phrases, so an answer with the right number but weak reasoning would still pass. The verbatim transcripts are in the JSON files.
- **Occasional slow answers** come from OpenAI. The cap is 45 s plus one retry.
- **`gpt-5-mini` is marked deprecated** by OpenAI, though it is still served. A newer model should be re-checked with `live_eval.py` before switching.
- **The confirmation check uses English keywords plus structure.** It fails closed: an unusual "yes" is refused and the analyst asks again. The Confirm button always works.
- **Codex findings:** the dataset review (`debate/`) and the code review (release update above) are both covered.
- **Upload speed:** the 10× workbook was accepted and every endpoint answered, but upload and endpoint times were not separately benchmarked.

## UI update (deployed as c8952b5 and verified live)

| Check | Result |
|---|---|
| Diagnose cost-trend chart | One call for all campaigns instead of one per campaign: 0.2 s to draw, was 9.5–14 s locally |
| 8 parallel `/api/overview` requests | 1.1 s, was 7.3 s (the data context is now built one at a time instead of thrashing under the GIL) |
| Upload through the real file input, then a row edit through the modal (headless Chrome) | Header says "uploaded data", then "1 edit to uploaded data"; the verdict shows the new campaign C08 at ₹1,333 |
| Verdict panel on edge cases | New campaign, a "change" band and an unrated zero-spend campaign each land in the right column |
| Demo walkthrough script against localhost | All 15 steps ran on the new layout; the selectors it relies on are unchanged |
| Widths and themes | 1366×768 and 1440×900 in light and dark, and 375 px phone width with no sideways scroll |
| Offline suite | 104 / 104 |

| Live, after the redeploy (Railway) | `deploy_check.py` before 12/12, after 2/2, chat 5/5 (first progress line at 3.3 s, answer at 6.6 s), full 11/11 (changed workbook vs the oracle, chatbot answers, the refusal, a question creates nothing, a plain yes creates one task, reset). OpenAI: 9 calls, 0 retries |
| Live upload through the file input and a modal edit (headless Chrome) | All 4 checks passed |
| Live walkthrough, 15 steps on the new layout | Every frame checked against its caption; `demo/growth-center-demo.mp4` rebuilt from these frames (93 s) |

## Claude vs Codex review fixes (debate/ARENA-2.md), deployed as bb96d0c and verified live

Codex (GPT-6 Astra, read-only) and Claude reviewed the slides and the app independently, then rebutted each other. Every finding below was rechecked in the code before fixing.

| Fix | Check | Result |
|---|---|---|
| What-if ignored a saved cost-rise rate (`e` was hard-coded to 0.25) | Saved `e` = 0.4, opened Decide & plan | The what-if field shows 0.4 |
| The analyst ignored the dashboard date | `test_dashboard_date_reaches_the_analysts_tools`; live: date set to 15 Mar 2025, asked "how many registered so far?" | Tools get `as_of` from the dashboard unless the user names a date; the live answer was 1,562 "as of 2025-03-15", matching `/api/overview?as_of=2025-03-15` |
| The Paid Social task said "stop above ₹78"; slide 3 and the signal say ₹78–97 narrow, ≥ ₹97 stop | `test_paid_social_task_matches_the_slide_bands` | Task text now matches |
| "2 weekly reads in a row" setting was never read; Paid Social had no read gate | `test_reads_in_a_row_setting_gates_every_channel_including_paid` | With 1 read no channel is on "watch"; with 52 every channel, Paid Social included, waits |
| A Confirm/Cancel button press wasn't in the chat, and the ✅ showed above later messages | `test_confirm_button_is_recorded_in_the_chat_in_time_order`, `test_cancel_button_is_recorded_in_the_chat`; live: draft → Confirm → "Is that task saved now?" | The ✅ line appears at the bottom in time order; the analyst's next turn sees it and answered "Yes … saved" |
| Nothing showed what a data change moved | Live (localhost): one Paid Social day +₹93,000 through the Edit data dialog | Banner: total spend ₹2,74,000 → ₹3,67,000, average ₹134 → ₹179 per attendee, Paid Social ₹274 → ₹547 per attendee |
| Analyst-style wording | Verdict reasons, labels, sheet names | e.g. "Rs 337 per attendee, 2.5x the Rs 134 average (the stop line is 1.5x). Biggest drop-off: people who confirmed didn't come (17 points worse than the average campaign)" |
| Slides: ambassador gate allowed a losing range; holdout cost unstated; slide 2 column didn't sum to its total; ₹6L unexplained; no per-segment reach | Model rerun (`model/slide1_model.py` at ₹3L–7L), PDF re-exported and checked page by page | Roll-out now needs ≥ 93% (break-even 7.2%); holdout ~20 attendees stated; "474 summed; 557 together"; budget table 2,719 / 3,373 / 3,806 / 4,175 / 4,492; ceilings per segment; one-line timeline |
| Offline suite | | **109 / 109** (104 + 5 new) |
| Demo walkthrough (localhost, headless Chrome) | All 15 steps; frames checked against captions. The confirm step now shows the ✅ after the question, and the data edit shows the "what moved" banner |
| Edit → banner speed, and the upload check (headless Chrome, localhost) | Save → toast and banner in 0.6 s (the banner adds two `/api/overview` reads, ~0.15 s each locally). `ui_upload_check.py`: all 4 checks passed |
| Slide 1 budget table | Reproduced by `model/slide1_model.py` ("Budget sweep", asserts ₹3L = 2,719 and ₹6L = 4,175); output in `model/slide1_model_output.txt` |

| Live, after the redeploy (Railway) | Result |
|---|---|
| `deploy_check.py` | before 12/12 (old version), after 2/2 (the marker survived the redeploy), chat 5/5 (first progress line 3.1 s, answer 4.9 s), full 11/11 (changed workbook matches the oracle: C02 ₹547.06, C08 ₹1,333.33; the chatbot uses the new data, says the data can't answer, a question creates nothing, a plain yes creates one task; reset). OpenAI: 9 calls, 0 retries |
| Live upload check (headless Chrome) | All 4 checks passed; save → banner 1.5 s |
| Live walkthrough, 15 steps | Frames checked against captions; `demo/growth-center-demo.mp4` rebuilt from these live frames |

## UI polish pass (Codex's six suggestions), deployed as c936484 and verified live

| Change | Check | Result |
|---|---|---|
| Dark-mode button contrast | WCAG ratio | White on the dark-mode blue was 2.6:1; buttons now use dark text there, 6.9:1. Light mode stays 5.9:1 |
| Analyst on demand below 1440 px | Headless Chrome at 1366 and 1600 px | 1366: closed at start, "Ask the AI analyst" button visible, it opens over the page with the input focused, the dashboard keeps its width (> 1,100 px), Escape closes it. 1600: docked and open |
| Attendance headline | `hero()` with four data shapes | "150 short of the 2,200 goal", "Goal met", "Goal met: 300 above the 2,200 goal" (bar capped at 100%), "No attendee goal on this date"; labelled as recorded results, with 2026 projections pointed to Decide & plan |
| Campaign table | Screenshots | Six columns first (campaign and owner, spend, attendees, show rate, ₹/attendee, decision); "Show the full funnel" restores all 15 |
| Campaign detail chart | Screenshots | Split in two: spend (₹, left) with registrations (right), and cumulative ₹ per registration on its own axis |
| Layouts and themes | Screenshots at 1366, 1440, 1920 and 375 px, light and dark; 375 px on all six pages | No sideways page scroll on any page (wide tables scroll inside their panel) |
| Edits, upload, confirmation | `ui_upload_check.py` (1366 px); offline suite | All passed; save → banner 0.6 s; **109 / 109** |

| Live, after the redeploy (Railway) | Result |
|---|---|
| `deploy_check.py` | before 12/12, after 2/2, chat 5/5 (first progress line 2.7 s, answer 4.6 s), full 11/11. OpenAI: 10 calls, 0 retries |
| Live upload check, layout and analyst checks (headless Chrome) | All passed; save → banner 1.2 s; no sideways scroll at 375 px on any page |
| Live walkthrough, 15 steps | Frames checked against captions; `demo/growth-center-demo.mp4` rebuilt from them |

## Strategy revision (debate/ARENA-3.md)

| Check | Result |
|---|---|
| Model ↔ app parity | `calc.plan` and `bets_table` equal `model/slide1_model.py` and `slide2_ideas.py`: downside 3,360, base 4,247, stretch 4,451 (full rollout 4,479), downside + plan 3,308, ₹3L 2,754; in-plan values +207 / −6 / +89 / −6 / +63; pace lines 598 / 1,236 / 1,671 and 805 / 1,663 / 2,248; tornado −1,143 / −676 / −672 |
| Budget conservation and over-budget | `test_bets.py`: 32 combinations × 5 settings (base, e = 0.5, ₹3L, ₹1.2L, e = 0.9 at ₹1.8L); spend + fixed − over-budget = budget in every run |
| No double counting | Retargeting adds registrations only, and stays within the eligible, reachable pool |
| Input bounds | Out-of-range gate recovery, retargeting reach, zero cost and negative fixed costs are refused (400) |
| Data-derived inputs | 60/2,500 unresolved admissions and 540/700 eligible leads recomputed from the loaded records |
| Seeded strategy tasks | 13, rewritten for the new ideas |
| Gate recovery bound (Codex) | At 100% failure and 100% recovery: 4,940 attendees = confirmed, below 5,447 registrations (was 8,928); every combination keeps attendees ≤ registrations |
| 50/50 holdout in the forecast (Codex) | Stretch 4,451 vs full rollout 4,479: the holdout costs 28, as the power calculation said |
| Old workspaces | Saved pre-revision bets (scalar fixed cost, no role) still compute 4,175 / 4,733 |
| Offline suite | **124 / 124** (109 + 15 new) |
| Not run | `live_eval.py` (paid API) after the revision; the live site still runs the previous plan until redeployed |

| Live, after deploying ddb6451 (Railway) | Result |
|---|---|
| `deploy_check.py` | before 12/12, after 2/2 (a marker saved before the redeploy survived: existing visitors' data is preserved), chat 5/5 (first progress line 4.7 s, answer 6.7 s), full 11/11 (changed workbook vs the oracle, chatbot answers, refusal, a question creates nothing, a plain yes creates one task, reset). A fresh visitor's plan: base 4,247, stretch 4,451, downside 3,360 |
| Upload, layout and analyst checks (headless Chrome) | All passed; save → banner 1.2 s |
| Paid chatbot evaluation (`live_eval.py`, gpt-6.1-terra, 22 questions × 3 runs) | **65 / 66**; held-out 62 / 63; 177 calls, 0 retries, 0 errors; about $0.60; median 5.0 s, p90 9.5 s, slowest 50.7 s. **Failure:** q22 run 1 (held out) named the open tasks and called the right tools but did not quote Paid Social's current cost per attendee; it passed runs 2 and 3. This is the known weak spot listed under remaining limitations |
| Demo | Re-recorded on the live site from a fresh workspace (the new strategy tasks are visible); every frame checked against its caption |

## Task-review evidence follow-up

The q22 failure used fresh campaign data but explained the decision using cost per identified person without quoting cost per attendee. Task reviews now explicitly require current spend, distinct verified attendees and cost per attendee alongside the task's own signal or planning rule. When attendance is not yet observed, the analyst must say that cost per attendee is unavailable. The instruction applies to every campaign and preserves the confirmation requirement for changes.

The original **65/66** evaluation and its failed answer remain unchanged. q22 is now labelled a known regression, not held out. Three additional scenarios cover a newly uploaded campaign, a pre-event dashboard date with no attendees, and another campaign's proposed task. None of these after-fix runs is presented as an unbiased held-out score.

| Targeted paid check | Result |
|---|---|
| Original q22, changed Paid Social spend | **3/3**; current Rs 1,86,000 spend, 340 verified attendees and Rs 547 per attendee included |
| New Campus Radio campaign | **3/3**; Rs 20,000 spend, 15 attendees and Rs 1,333 per attendee; no task created |
| Dashboard date 1 March 2025 | **3/3**; date-specific spend and cost per attendee unavailable before verified attendance |
| Creator Partners task review | **3/3**; current Rs 337 per attendee, proposed-work status and stale ranking explained; no task created |
| Total | **12/12** across four scenarios, three runs each; 35 API calls, one retry, no final errors |
| Latency and estimated API cost | Median 10.1 s, p90 13.6 s, slowest 100.1 s; **$0.201** using the evaluation script's recorded price assumptions |
| Offline regression coverage | All **124** checks covered without a test failure. The initial command reached its 240-second limit after 46 passes; the remaining groups completed with 81 passes (three overlap), including confirmations, changed inputs, saved workspaces and the unchanged slide projections. |

Full answers, checks and usage: [`live_eval_gpt-6.1-terra_only_q22-q23-q24-q25.json`](live_eval_gpt-6.1-terra_only_q22-q23-q24-q25.json). Summary: [`live_eval_gpt-6.1-terra_only_q22-q23-q24-q25.md`](live_eval_gpt-6.1-terra_only_q22-q23-q24-q25.md).
## Decision workflow additions (29 November 2026)

Calculation explanations, confirmed task-evidence review, saved plan comparisons, five experiment scorecards and an in-app link to the submitted PDF. The shared projection model and slide totals are unchanged.

- **Offline: 151/151 pass in one final run (411.12 seconds).** This includes all 124 existing tests and 27 new workflow tests. The earlier 149-test pass and the focused 27-test pass also succeeded; the final run includes the stale AI draft and missing-campaign allocation cases.
- **Browser:** eleven workflow checks passed on a disposable local server, repeated after a process restart: calculation panel, two saved plans compared, stale task badge, confirmed evidence update with status preserved, simulated conversion results, cancelling a follow-up task, invalid-count correction with entered values preserved, refresh persistence, 390-pixel layout without page overflow, light/dark themes and PDF availability. No page JavaScript errors. `browser_workflows.cjs` reproduces the interactions; it uses a local preview at port 8137, Playwright (`PLAYWRIGHT_MODULE` optional) and Chromium (`CHROME_PATH` optional). Result: `browser_workflows_results.json`.
- **Real analyst:** six development questions passed semantic and state checks: changed-data task review, a date before attendance, empty experiments, stale saved plan, simulated lift, and user-entered observations. **14 API calls, 0 retries; median 5.25 seconds, maximum 16.4 seconds.** The final run used 97,448 input tokens (40,701 cached), 1,888 output tokens, approximately **$0.068 at the previously documented model rates**. An earlier five-question development pass also succeeded; its cost is not included in that final-run estimate. These are after-development checks, not an unbiased held-out score.
- **Validator correction:** the initial validator flagged the pre-attendance answer because it said “no available cost per attendee.” The answer was correct; the validator recognised “unavailable” but missed that equivalent phrasing. The original response/checks remain in `live_workflows_results_initial_validation.json`. `live_workflows_results.json` records the revalidated answer, with a note; no answer was edited and no model rerun was needed for that correction. `live_workflows.py` now recognises the phrasing.

The new records use the same per-visitor SQLite database. Migration adds three tables without rewriting existing tasks; legacy tasks honestly show no saved checkpoint. A fresh-workspace reset clears the new records, while a data-only reset keeps them. Saved projections are immutable snapshots; experiment counts are manually entered and explicitly labelled observed or simulated. Scorecard rates do not establish significance, and neither scorecards nor saved comparisons automatically change the active forecast. Task input checkpoints do not certify the written evidence.

### Review fixes (Claude review of PR #2)

| Finding | Fix | Check |
|---|---|---|
| Retargeting scorecard showed a per-assigned difference beside Slide 3's per-reached 27% / 20% rule | Records people reached in treatment; computes incremental registrations per person reached = (treatment rate − holdout rate) × assigned ÷ reached, places it against the 27% / 20% rules, and keeps the per-assigned figure as a secondary line. Without a reach count, it asks for one instead of comparing | `test_retargeting_is_judged_per_person_reached`: 30/100 vs 10/100 with 70 reached = 28.6% (scale band); exactly 20% = change band; reach above assigned, negative reach, or reach on another test are refused. Browser: card shows the per-reached figure first |
| One Paid Social spend edit flagged 8 of 13 strategy tasks (every whole-workspace task fingerprinted all records and all assumptions) | Each strategy task declares its inputs in `plan_tasks.py` (campaigns, whole tables, named assumptions); its flag fires only when those change. Headline totals stay in the review dialog but don't trigger the flag. Manual tasks and retitled strategy tasks keep the conservative check | `test_one_spend_edit_flags_only_tasks_that_depend_on_it` (4 of 13: the two Commit-to-come tasks, retargeting, the Paid Social cost check); `test_assumption_edit_flags_only_tasks_that_use_it`; `test_edited_or_manual_tasks_keep_the_conservative_check`. Browser: 4 of 13 flagged after one edit |


## Readability pass (29 November 2026, local preview)

Larger body/supporting text and chart labels, roomier rows and panels, three primary overview metrics with the remaining metrics expandable, shorter onboarding copy and expandable decision reasoning. Sticky panels track the actual header height when controls wrap. No backend, model, dataset or AI prompt changes.

- **42 page/layout checks passed:** all seven pages at 1366px/light, 1440px/light, 1600px/dark, 768px/light, 390px/light and 390px/dark. No horizontal page overflow or browser JavaScript errors. Wide tables scroll inside their panels. The first pass exposed a diagnosis-table overflow; scroll containers corrected it before the final pass.
- At all six viewport/theme combinations, expanded metrics, attendance calculation, decision reasoning and the chat input remained usable. The attendance explanation still returned 2,050.
- **All 11 existing browser workflow checks passed** against a disposable local workspace: calculations, saved comparisons, task evidence and confirmation, experiment labels/counts, invalid-form recovery, cancelled task creation, persistence, mobile layout, themes and slides. No paid API calls.
- JavaScript syntax and `git diff --check` passed. The backend suite was not rerun for this presentation-only change.
- Result details: `readability_browser_results.json`. These are local preview checks, not a claim of deployment.

## Final release (PR #2 + PR #3, main a74f3b6), verified live

| Check | Result |
|---|---|
| Chatbot evaluation on PR #2 (`live_eval.py`, 25 questions × 3 runs, gpt-6.1-terra) | **75 / 75**, held-out 60 / 60; 216 calls, 0 retries, 0 errors; about $0.83. Saved as `live_eval_gpt-6.1-terra_pr2.*`; the original 65/66 files are unchanged. Ten turns took 48–60 s; a side-by-side rerun of those questions on old and new code gave 4–6 s on both, so the slow turns were OpenAI latency, not the change |
| Offline suite on PR #2 with the review fixes | **155 / 155** |
| Live after merging PR #2 | `deploy_check.py` before 12/12, after 2/2 (data saved before the redeploy survived), chat 5/5, full 11/11; upload check passed; 5 experiment scorecards served; `/strategy.pdf` 200 |
| Live after merging PR #3 (laptop 1366 px and phone 375 px) | Body text 16 px; attendance headline; "More metrics" expands; explanation dialog opens; no sideways scroll on any of the seven pages; on the phone the analyst drafts a task and Confirm creates exactly one; no page errors |
