# Growth Center: Phase 1 test report (28 Nov 2026)

Everything below was run on this code. Offline tests use a scripted stand-in for OpenAI; live runs used the real API (`gpt-5-mini`, reasoning effort `low`) on a scratch copy of the data.

## Summary

| Suite | Result | Notes |
|---|---|---|
| Offline (`pytest tests/`) | **80 / 80 pass** (about 10 min) | 21 existed before; 59 new. No API calls |
| Live evaluation, **first run on new questions** (unbiased) | **56 / 60** held-out question-runs | 20 new questions × 3. The 4 failures exposed bugs 6–7 below |
| Live evaluation, **final run after fixes** (`live_eval.py --runs 3`) | **65 / 66** question-runs | 22 scenarios × 3 fresh conversations. Median 6.3 s, p90 15.1 s, slowest 57 s. 199 OpenAI calls, 0 retries, 0 errors. $0.149 |
| Live check (`live_check.py`) | 9 / 10 on each of the last two runs | A different partial miss each time (see Remaining limitations) |
| Docker persistence (final image, no API key) | Pass | Edit and task survived `docker restart` and a new container on the same volume; a second browser kept the original numbers; plan tasks not duplicated |

## What was tested

**Codex's findings as regression tests** (`test_codex_regressions.py`). These come from Codex's dataset review in `debate/round-1.md` and the audited ledger in `debate/ARENA.md`. A search of Codex's local sessions found no separate code review; if there is one, its findings are not covered yet. Each finding is checked against the independent oracle and the API:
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
- **Plan-task question:** 2 of 3. In the failing run the analyst said the Paid Social proposals are still justified but did not quote Paid Social's current cost per attendee.
- **Small sample:** pass rates come from 3 runs per question (5 for the reach and capacity questions). The checks look for the right numbers and phrases, so an answer with the right number but weak reasoning would still pass. The verbatim transcripts are in the JSON files.
- **Occasional slow answers** come from OpenAI. The cap is 45 s plus one retry.
- **`gpt-5-mini` is marked deprecated** by OpenAI, though it is still served. A newer model should be re-checked with `live_eval.py` before switching.
- **The confirmation check uses English keywords plus structure.** It fails closed: an unusual "yes" is refused and the analyst asks again. The Confirm button always works.
- **Codex findings:** only the dataset review in `debate/` exists locally. A separate Codex review of the app would need to be shared.
- **Upload speed:** the 10× workbook was accepted and every endpoint answered, but upload and endpoint times were not separately benchmarked.
