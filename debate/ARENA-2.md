# ⚔️ THE ARENA, Round 2: Is the submission ready? (Part 1 slides + Part 2 app)

> 🟦 **Claude** (Opus 5.5) · 🟥 **Codex** (GPT-6 Astra; extra-high effort in round 1, high in round 2, read-only, no network) · ⚖️ **Judge**: you
> Both sides reviewed independently first, then each rebutted the other. Every disputed claim was rechecked in the code or the model output.

| Round | 🟦 Claude | 🟥 Codex |
|---|---|---|
| 1. Independent review | [p12-claude-round-1.md](p12-claude-round-1.md) | [p12-codex-round-1.md](p12-codex-round-1.md) |
| 2. Rebuttal | [p12-claude-round-2.md](p12-claude-round-2.md) | [p12-codex-round-2.md](p12-codex-round-2.md) |

---

## 📊 Verified findings (both sides agree after recheck)

| # | Finding | Found by | Evidence | Kind |
|---|---|---|---|---|
| V1 | The suggested Paid Social task stops above ₹78; slide 3 and the app's signal say ₹78–97 → narrow, ≥ ₹97 → stop | Codex | `growth-center/plan_tasks.py:19-21` vs `slides.html` slide 3, `calc.py:551` | 🐞 bug (wording contradicts the rule) |
| V2 | The "2 weekly reads in a row" setting is never read; Paid Social has no read gate at all, so it can turn red on one noisy week | Codex | `calc.py:290`, `store.py:457`, `calc.py:546-570` | 🐞 bug (breaks slide 3's "no rule fires on noise") |
| V3 | What-if always starts with cost escalation 0.25, ignoring a saved change | Codex | `static/app.js:266` | 🐞 bug |
| V4 | The analyst ignores the dashboard's "View as of" date and answers for the last day | Codex | `static/app.js:445`, `analyst.py:44` | 🐞 bug |
| V5 | After a Confirm-button click, the analyst's next turn isn't told the task was created; the chat log shows the ✅ card above later messages, so our demo frame 9 *looks* like the bot says "still waiting" after creation | Codex, corrected by Claude | `static/app.js:425`, `analyst.py:278, 365` | 🐞 bug (context) + 🎨 display order |
| V6 | Ambassador rollout at > 85% of control allows a losing range: the bet breaks even at a 7.2% recruiting drop; 15% is only the smallest drop we can *detect* at 6 weeks | Codex | `model/slide3_triggers_output.txt:34-35` | 🧠 decision logic |
| V7 | Commit-to-come's 20% control arm costs ~20 attendees, not deducted from the stretch | Codex | `slide3_triggers_output.txt:36` | 🧠 small (0.4%) |
| V8 | Slide 2's column shows leave-one-out values (sum 474) but the total says "+557, overlap 75". The 75 comes from the *standalone* values (sum 632). A reviewer adding the column gets 474 ≠ 557 | Codex, confirmed by Claude | `model/slide2_ideas.py:55-71`, `slide2_ideas_output.txt:9` | 🎨 presentation |
| V9 | Slide 1 never says why the budget is ₹6L, which drives the 2× headline | Claude, corrected by Codex | Slide 1 card | 🎨 presentation. Codex: my suggested wording was wrong (4 of 5 warm channels cap; ₹320 is an average, not a marginal cost). Show attendees at several budgets instead |
| V10 | Audience "segments" are acquisition channels; their sizes are ceilings set at 1.5–3× 2025 (an assumption) | Both | `README.md:58` | 🧠 model |
| V11 | Slides are dense; slide 3's table needs study, not a skim | Both | — | 🎨 presentation |
| V12 | After a data edit, there is a toast and a before/after log, but the dashboard doesn't show which numbers or verdicts moved | Claude, narrowed by Codex | `static/app.js:151, 358` | 🎨 UX |
| V13 | Analyst-style wording in the UI ("Rs 337 … >= 1.5x blended", "-17pp vs portfolio", "scale by adding units", "keep the spill", "Reg/ident", `daily_marketing`, JSON assumptions) | Both | `calc.py:253-259`, `static/app.js` | 🎨 UX copy |

## 🏳️ Concessions

| By | Conceded |
|---|---|
| Claude | Missed V1–V4: I checked that slide-3 features *exist*, not that they're *consistent*. Codex's headline, "one decision rule everywhere", is the better one |
| Claude | Chatbot 4.5 → 4; my ₹6L wording was wrong |
| Codex | Withdrew frame 9 as proof of a wrong answer (it's display order); context omission is real but no wrong answer is proven |
| Codex | Accepted the readability, timeline, audience-sizing and data-change-visibility points |

## ⚖️ Still disputed (judge decides)

- **Experimentation: 3/5 (Codex) or 4/5 (Claude)?** Codex: V2 and V6 mean the gates don't protect the economics. Claude: every idea has numeric scale/change/stop gates plus power checks, and V6 is one gate out of seven. *Both agree it rises to 4+ once V2 and V6 are fixed.*
- **How much the post-edit banner matters.** Claude ranks it high because graders say they'll change data. Codex ranks correctness fixes first.

## 🛠️ Merged fix list (ranked by score gain ÷ effort)

| # | Fix | Files | Kind | Effort |
|---|---|---|---|:---:|
| 1 | What-if starts from the saved escalation | `static/app.js` | 🐞 | S |
| 2 | Send the "View as of" date with every chat message | `static/app.js`, `app.py`, `analyst.py` | 🐞 | S |
| 3 | One Paid Social rule everywhere (₹78 / ₹97) and enforce 2 reads in a row for every channel, using the setting | `calc.py`, `plan_tasks.py` (+ test) | 🐞 | M |
| 4 | Tell the analyst when a draft was confirmed or cancelled; show the ✅ in time order; re-record demo frame 9 | `analyst.py`, `static/app.js`, `demo/` | 🐞 | S |
| 5 | Ambassador gate protects break-even (roll out only at ≥ ~93% of control, or quantify the hybrid cap); footnote the 20-attendee holdout | `model/slide3_triggers.py`, `slides.html`, `plan_tasks.py` | 🧠 | M |
| 6 | Slide 2: label the column "value inside the plan", show "474 summed → 557 together"; add a one-row timeline | `slides.html` | 🎨 | S |
| 7 | Slide 1: attendees at ₹3L / ₹4L / ₹5L / ₹6L to justify the budget; a reachable-pool line per segment | `model/slide1_model.py`, `slides.html` | 🧠🎨 | M |
| 8 | After an edit, show what moved: "Paid Social ₹274 → ₹547 per attendee; verdict now Stop" | `static/app.js` | 🎨 | M |
| 9 | Plain-language verdict reasons and labels (V13) | `calc.py`, `static/app.js` | 🎨 | S |

Fixes 1–4 are bugs a grader could hit while testing. Fixes 5–7 change the slides, so the PDF must be re-exported. Every app fix needs the tests re-run, a redeploy, and the live checks re-run.

## 🏆 Scorecard

| Wt | Criterion | 🟦 Claude | 🟥 Codex | Judge |
|---|---|---|---|---|
| 20% | Ambition & quant | 4 | 4 | |
| 20% | Ideas & trade-offs | 4.5 | 4 | |
| 15% | Experimentation | 4 | 3 | |
| 20% | Dashboard & management | 4 | 4 | |
| 20% | AI chatbot | 4 | 4 | |
| 5% | Communication | 4 | 4 | |
| | **Weighted** | **4.1** (round 2 text says 4.0; this is the exact sum) | **3.85** | |

**Both agree on the one change that matters most:** make the slides, the app's signals and the suggested tasks follow one tested decision rule (fixes 3 and 5). Then make a data change visibly flow through the app (fix 8).

## ✅ Status (judge chose: all nine)

All nine fixes are applied and checked locally; see "Claude vs Codex review fixes" in [`growth-center/tests/TEST_REPORT.md`](../growth-center/tests/TEST_REPORT.md). Offline suite 109 / 109. Codex's "typed planning controls" (replacing the JSON assumption editor) was not done: the editor stays inside the collapsed *Planning assumptions* panel.
