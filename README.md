# CampusFest Growth Plan + Growth Center

**Challenge A: Attendee Growth · Chennai** · Korak Das (EP22B031, IIT Madras, ep22b031@smail.iitm.ac.in) · RISA Labs Growth APM assignment

| Deliverable | Where |
|---|---|
| Three-slide PDF | [`slides/Growth-Strategy.pdf`](slides/Growth-Strategy.pdf) |
| **Live app** | **https://campusfest-growth-center-production.up.railway.app** (each browser gets its own private copy of the data; nothing you change affects other visitors) |
| Backup demo | [`demo/growth-center-demo.mp4`](demo/growth-center-demo.mp4) (93 s, silent, captioned, recorded on the live app) and the 2-minute script [`demo/DEMO.md`](demo/DEMO.md) |
| Working product (code) | [`growth-center/`](growth-center/): dashboard, campaign and task manager, and an embedded AI analyst. Setup is below. |
| Slide content with full backup | [`model/SLIDE1.md`](model/SLIDE1.md), [`model/SLIDE2.md`](model/SLIDE2.md), [`model/SLIDE3.md`](model/SLIDE3.md) |
| Calculations | [`model/`](model/) scripts and their saved outputs, plus [`growth-center/calc.py`](growth-center/calc.py), the shared library |

Tags used throughout: **[D]** fact from the dataset · **[S]** external source · **[A]** assumption · **projection** = facts × assumptions.

---

## 1. The plan in one paragraph

CampusFest 2025 drew **2,050** unique verified attendees on ₹2.74L of marketing spend [D]. The 2026 target is **4,247 base and 4,451 stretch** (downside 3,360) if a ₹6L budget is secured [A]. The stretch includes this year's 50/50 Commit-to-come test; with everyone treated it would be 4,479. With the same money as 2025, reallocation alone projects **2,754** at the ₹3L approved budget and **2,573** at the ₹2.74L actually spent [P].

- **In the model, the binding constraint is warm-channel capacity, not money [P].** In 2025, people first reached through partner colleges, referrals, ambassadors, search and community groups showed up at 81–92% and cost ₹69–108 per attendee; cold paid audiences showed up at 59–60% and cost ₹274–337 [D]. These are observed differences between channels and the audiences they reach, not proof that a channel causes attendance.
- **The first move is reallocation**, if each channel's 2025 conversion rates hold at the new spend [A].
- **Five ideas, three roles [P].** Every idea carries its own cost and was compared in all 32 combinations on base, downside and ₹3L. Two are **rolled out** and counted (the Attendance Cup and Commit-to-come); two are **pilots** with ₹5k each, whose cost is counted but whose benefit is not until they pass (the Show-Up League and Paid retargeting); one is an **operational requirement** with nothing credited (gate-proof entry). The plan is chosen on evidence, cost and downside, not the largest forecast (debate/ARENA-3.md).
- **Slide 3 turns this into signals.** Expected attendees to date decide which scenario we're in. Each channel's cost per registration against 2025 at the same campaign week decides where the next rupee goes.

## 2. Research and data

**Dataset rules applied** (from the workbook's Read me):
- Deduplicate on stable IDs: 2 daily-marketing, 4 history and 20 check-in rows removed.
- Use the latest status version per registration.
- External people only: staff, internal and test records are removed.
- Attendee = verified, admitted check-in.
- Marketing counts are anonymous platform counts, not people.
- Spend is net of credits.

**Findings behind the plan [D].** All are observational (2025 had no randomised holdouts), so they show associations, not causes:

| Finding | Number |
|---|---|
| The show-rate gap between channels appears in every lead-time bucket, so registration timing doesn't explain it. The data can't separate the channel from the audience it reaches | Paid 57–62%, Creators 58–63%, College 90–94% |
| Opening the nurture email isn't associated with higher attendance. Without a holdout this can't show the email has no effect | Among confirmed registrants who were sent one: openers 77% (n = 416), non-openers 77% (n = 210) |
| Cost per registration fell over the campaign in warm channels and rose in Paid (a time trend; it doesn't show that more spend lowers cost) | College ₹197 in week 2 → ₹69 by the end; Paid ₹108 → ₹137 |
| Paid Social had the highest opt-out rate | 12.2% of its identified people opted out, against 3–4% for warm channels |
| No waitlisted person attended | 88 waitlisted, 0 attended |
| 2025 missed its targets | 2,800 of 3,200 registrations (88%), 2,050 of 2,200 visitors (93%) |

**External sources [S]:**
- AISHE 2021-22 (enrolment 4.33 crore, GER 28.4%).
- Tamil Nadu GER 47% (Lok Sabha answer and Economic Survey).
- Census 2011 (Chennai UA 8.65M).
- Saarang (~80k footfall, 500+ colleges).

Links are in [`model/SLIDE1.md`](model/SLIDE1.md#sources-s). Chennai has about **5 lakh** students (top-down; a bottom-up figure is only a sanity check), so the base plan is 0.8% of them.

## 3. Assumptions (all editable in the app under *Decide & plan*)

| Assumption | Value | Why / how we'd replace it |
|---|---|---|
| 2026 budget | ₹6L, allocated by campaign (Ambassadors ₹1.82L, Paid Social ₹28k floor) | 2× 2025's revised ₹3L, assuming sponsors fund it. Chosen where the warm channels fill up: base attendees at ₹3L / 4L / 5L / 6L / 7L = 2,754 / 3,417 / 3,865 / 4,247 / 4,492, so each extra attendee costs ₹151 / ₹223 / ₹262 / ₹408 per added lakh. By ₹6L all 5 warm channels are full and further money mostly buys Paid Social. Moving ₹22k from Paid to Ambassadors was the only single reallocation that raised the base (+72) |
| Warm-channel ceilings | College and Ambassadors 3×, Community 2×, Organic 1.5× of 2025's identified people | Placeholder. This is the biggest open input: replace with units signed × people per unit |
| Cost escalation e | 0.25 base, 0.50 downside | Cost per identified person × (spend / 2025 spend)^e. No direct evidence; read live from the cost index |
| Overflow channel | Paid Social | The only channel without an audience ceiling |
| Referral ceiling | 0.17 referred people per non-referral registrant | 2025 rate [D] |
| Show-rate cap | 92% | 2025's best channel |
| Idea effects and costs | See §5 | Each one is tested (Slide 3) |
| Unresolved admissions | 60 of 2,500 confirmed (2.4%) reached the gate and were never admitted [D] | Cause unknown (no reason field). Ambassadors' observed 390/480 stays the baseline |
| Retargetable pool | 540 of 700 unregistered leads had not opted out [D]; 70% reachable, 20% register, ₹40 per person reached [A] | Pilot with a holdout |
| Verdict thresholds | Scale if ₹/attendee ≤ 1.0× blended; cut if ≥ 1.5× | Rule for the historical scale / change / stop view |
| Signal gates | ≥ 30 registrations and 2 weekly reads in a row | Avoids acting on noise. 2025's week-2 cells sat on 35–91 registrations |

## 4. Calculations

**Funnel per channel.** 2026 identified people = spend ÷ (2025 cost per identified person × (spend / 2025 spend)^e), capped at the ceiling. Budget a capped channel can't use spills to Paid Social. Registered, confirmed and attended people follow at each channel's 2025 conversion rates. Walk-ins are added at 2025's 6.1% share.

| | 2025 [D] | Base | Stretch |
|---|---|---|---|
| Identified people | 3,500 | 6,590 | 6,370 |
| Registered | 2,800 | 5,450 | 5,400 |
| Confirmed | 2,500 | 4,940 | 4,950 |
| Attended + walk-ins | 2,050 | 4,247 | 4,451 |
| ₹ per attendee | ₹134 | ₹141 | ₹135 |

**Capacity at stretch:** about 3,100 people on day 1 and about 870 admits in the peak hour, so 4 entry lanes at 250 per lane-hour [A].

**What moves the stretch most** (one change at a time):

| Change | Attendees |
|---|---|
| e = 0.50 | −1,143 |
| Ceilings × ⅔ | −676 |
| Budget −20% | −672 |
| The Cup signs no extra colleges | −250 |
| Referral rate 0.12 | −95 |
| Commit-to-come lift is zero | −28 |
| Ceilings × 4⁄3 | +81 |

Reproduce with `model/slide1_model.py`, `slide2_ideas.py` and `slide3_triggers.py`. `growth-center/tests/test_golden.py` asserts the app's library returns the same numbers.

## 5. Prioritisation framework (Slide 2)

**In-plan value** is what an idea adds given the others: for a rolled-out idea, remove it from the funded plan and measure the loss (its cost returns to the fill); for a pilot or operations idea, add it at full scale on top and measure the gain. **EV** = in-plan value × confidence (0.7 if it scales a 2025 pattern, 0.4 if new) [A]. Every idea carries its own cost and is re-run under the downside case.

| # | Idea | Role | In plan (base / downside) | EV | Decision |
|---|---|---|---|---|---|
| 1 | Attendance Cup: colleges compete on verified Day-1 arrivals per 100 students; the winner opens the Day-2 stage (₹15k) | Roll out | +207 / −43 | 145 | Double down, gated by a 5-college pilot |
| 2 | Commit-to-come: plus-one + "tap to confirm" (₹10k) | Roll out as a 50/50 test | −6 / +6 this year (half held out) | −2 | Keep for 2027 if the lift is ≥ +8.4pp; the holdout's ~28 attendees are in the forecast |
| 3 | Show-Up League (non-cash squads) | Pilot, ₹5k | +89 / −106 if scaled (modelled) | 36 | Scale if referral rate ≥ 0.25 at ≤ 1.1× cost |
| 4 | Paid retargeting of identified, unregistered leads | Pilot, ₹5k | −6 / +4 if scaled | −2 | Scale if ≥ 27% of people reached register vs a holdout (≈ ₹213 per projected attendee [P]); stop below 20% |
| 5 | Gate-proof entry: dry run, offline scanners, manual desk | Operations, ₹20k from the venue budget [A] | +63 / +48 if half recovered, not credited | — | Required |

**Combinations at full scale** (base / downside): no ideas 4,247 / 3,360; Cup alone 4,489 / 3,327; **Cup + Commit-to-come 4,518 / 3,372**; all four of the earlier counted set 4,481 / 3,342; Cup + Commit + League 4,610 / 3,325. Cup + Commit-to-come is funded. With Commit-to-come run as a 50/50 test and the ₹10k of pilots, the stretch is 4,451. Full table: `model/slide2_ideas_output.txt`.

We reject paying ambassadors per check-in (all 60 unresolved admissions were Ambassadors' registrants: 60 of their 90 no-shows, so the gate is the lever, not pay), more creator spend (cut to a ₹30k test with a kill rule), nurture email as a way to raise attendance (no association in 2025, and no holdout to show an effect), and broad paid awareness.

## 6. Experiments and thresholds (Slide 3)

**Two signals:**
- **Pace:** expected attendees to date (registrations × each channel's registration-to-attendance rate) against stretch and downside lines. Readable from 8 weeks to go.
- **Channel cost index:** ₹ per registration ÷ 2025's at the same campaign week.
  - 🟢 Scale: at or below the plan index.
  - 🔴 Stop: an expected attendee costs at least the next rupee in Paid Social (₹285).
  - 🟡 Change: in between.

Every idea has a gate, and each test is checked for whether it can see its effect in time. Commit-to-come's 50/50 split keeps it if the observed lift is ≥ +8.4pp, but has only 65% power at a true +10pp lift; its control half costs about 28 attendees, which the 4,451 forecast includes. The retargeting pilot is judged before the event on incremental registrations per person reached against a holdout (scale at ≥ 27%, stop below 20%); the attendee cost it implies is a projection. The gate's dry run must reach ≥ 4 scans per minute per lane with < 1% false denials. Details: [`model/SLIDE3.md`](model/SLIDE3.md).

## 7. The Growth Center

```
growth-center/
  calc.py       shared calculations: funnel, targets, diagnosis, verdicts, projection, bets, signals (pure functions)
  services.py   one service layer used by BOTH the dashboard API and the AI analyst's tools
  store.py      SQLite: facts (imported, deduplicated, editable, audit-logged) | assumptions | tasks, proposals, chat;
                per-visitor workspaces (copy of a read-only template on first change)
  analyst.py    OpenAI Responses API tool loop (store=False), 17 tools, streamed progress, server-side checks on every confirmation
  plan_tasks.py the Slide 2-3 action plan, seeded into every workspace as *proposed* tasks
  app.py        FastAPI routes + visitor middleware + static UI (static/index.html, app.js, style.css)
  Dockerfile, railway.json, ../render.yaml   deployment with the database on a persistent disk at /data
  tests/        offline suite (OpenAI replaced by a scripted fake), independent oracle, live check and live evaluation
```

**What it does (against the brief):**

*Layout.* Overview leads with verified attendance, marketing spend and cost per attendee. Registrations, identified people, show rate and open tasks are available under **More metrics**. A short **Start here** guide connects the verdict, analyst, data edits and tasks. Decision cards show campaign cost and show rate immediately, with detailed reasoning available on demand. Body text is 16px at the default browser size, supporting copy is generally 14–15px, and tables use 15px text with roomier rows. Panels adapt to the available width; wide tables scroll within their panels. On wide screens the analyst sits beside the dashboard; below 1440px it opens from an always-visible button. Campaigns shows six columns first, with **Show the full funnel** for the rest.

1. **Measure:** the full funnel, campaign KPIs, targets against actuals (the target version effective on the chosen date), budget against spend, and 2026 projections. **Go back to a date** replays any day: no later outcome leaks into an earlier date, and the analyst answers for the same date. After an edit or upload, a banner lists what moved (attendees, spend, each campaign's ₹ per attendee, show rate and verdict).
2. **Diagnose:** the bottleneck stage per campaign against the portfolio, show rate by campaign × lead time, email openers against non-openers (an association, not an effect), guardrails, and the weekly cost curve.
3. **Decide:** scale / change / stop per campaign (historical rule) and the Slide 3 signals with their actions; bets, sensitivity, and a what-if that isn't saved.
4. **Execute:** a task board with owners, campaigns, due dates, priority and evidence; campaign create and edit; "+ Task" from any verdict or signal. Every workspace starts with the Slide 2–3 action plan as 13 **proposed** tasks (labelled "Strategy", owners from the dataset, timing relative to the festival, evidence tagged [D]/[A]/[P]); **Accept** moves one to To do.
5. **Change the data:**
   - Edit any record, add or delete rows, or upload a new workbook (validated before it replaces anything).
   - Edit assumptions.
   - Every change is logged, and "Start over → Restore the original records only" restores the workbook. "Start over → Start a fresh workspace" also restores assumptions, the plan tasks and empty chats.
   - Nothing is cached, so the next page load or chat answer uses the new data.
   - **Each browser gets its own workspace** (cookie `gc_vid`). Reads come from a read-only template until the visitor first changes something; then they get a private copy that survives refreshes, restarts and redeploys. One grader's edits never show up for another.
6. **AI analyst:**
   - Its tools call the same functions as the dashboard, including a generic count/sum/average query over *cleaned* views, so unfamiliar questions get the dashboard's definitions.
   - Every number is labelled fact, assumption or projection.
   - A data dictionary lists what the data **doesn't** contain (ticket price, demographics, 2026 actuals, venue capacity, etc.), so it can say "the data can't answer that".
   - Tasks: the model can only draft a proposal. A person confirms it with the button, or in words in a **later** message. The server checks every chat confirmation against the user's latest message. It refuses one made in the same turn as the draft, one whose message contains anything beyond approval words, words pointing at that draft and filler (so questions, conditions, changes and other actions all refuse), and a bare "yes" while two drafts are open or after the analyst offered something else. The model can also cancel a draft the user declines. If the data changed between the draft and the confirmation, the saved task's evidence carries a warning.
   - Progress is streamed: while it works, the chat shows one line per tool ("Reading every campaign's funnel and costs…").

### Inspect and review decisions

- **Explain a number:** the attendance headline and supporting KPIs open a calculation panel with the actual numerator, denominator, date, source sheets and counting rules. Campaign cost explanations use first-touch attribution. A zero denominator shows unavailable.
- **Review task evidence:** the Tasks board compares saved input checkpoints with current campaign records and planning assumptions. Relevant record changes, even when headline totals match, trigger review. Older tasks without a checkpoint say so. Reviewers see saved/current KPIs and edit the written evidence, then explicitly confirm. A token check rejects a confirmation if inputs changed while the review was open. This updates evidence and its checkpoint; it does not change status, owner or deadline. A checkpoint tracks inputs, not the truth of a written claim.
- **Save and compare plans:** under Decide & plan, preview allocations and cost escalation, then save a named projection. Compare up to four snapshots on attendance, budget, cost, downside and capacity. Snapshots preserve their input assumptions and results; data or assumption changes mark them stale. They never silently replace the active plan. Up to 20 saved comparisons per workspace.
- **Experiment scorecards:** the five strategy bets start with no results collected. Record the protocol, owner, checkpoint date, labelled results and a human decision. Conversion counts produce descriptive arm rates and percentage-point differences; they do not establish causality or significance. Retargeting's assigned-person difference is explicitly distinguished from its per-reached decision gate. Milestones use result notes. Observations require a source; simulations require a method. Neither automatically changes attendance records or forecast assumptions. Follow-up tasks use the normal review-and-save form.
- **Strategy in context:** View strategy slides opens the submitted three-slide PDF. The served copy is `growth-center/static/Growth-Strategy.pdf`; a test checks it matches `slides/Growth-Strategy.pdf`, so update both when regenerating the slides.

Saved plans, checkpoints and scorecards share the existing persistent visitor workspace. A fresh-workspace reset clears them; restoring only the original records keeps them. The AI can read all four new workflows, including their dates and source labels; its existing task-confirmation rules still apply.

### Setup

```bash
cd growth-center
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt   # or: python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # then put your OpenAI API key in .env
.venv/bin/uvicorn app:app --port 8000
```

Open http://localhost:8000. At start it builds `data/template.db` from `seed/Attendee Dataset.xlsx` (plus the plan tasks) and keeps an untouched copy as `data/original.xlsx`; visitors' workspaces go to `data/visitors/`. The dashboard works without a key; the chat panel says it isn't connected.

Settings (environment or `.env`): `OPENAI_API_KEY`, `OPENAI_MODEL` (default `gpt-6.1-terra`), `OPENAI_REASONING_EFFORT` (default `low`), `GC_DATA_DIR` (where databases live; `/data` in the container), `GC_ISOLATE` (`1` = a workspace per browser, `0` = one shared database), `GC_MAX_VISITORS` (default 300; the least recently used workspaces beyond this are deleted).

### Testing

Full results, failures and limitations: **[growth-center/tests/TEST_REPORT.md](growth-center/tests/TEST_REPORT.md)**.

- **Offline suite** (`.venv/bin/python -m pytest -q tests`, about 10 minutes, no API calls): golden slide numbers; Codex's audited findings as regression tests; 9 changed workbooks (new campaign, campaign removed from the sheet only, overflow and referral campaigns removed, dates shifted a year, zero spend, no check-ins, new targets, 10× volume) each compared with an **independent oracle** that reads the raw workbook with plain openpyxl; every assumption changed; zero denominators; strict JSON (no NaN); confirmations (no, maybe, yes-with-changes, stale yes, two drafts, the second one, cancel, cross-conversation); stale evidence; per-visitor isolation, refresh and restart persistence.
- **Live check** (`tests/live_check.py`): one scripted conversation against the real API: answer, edit, re-answer, definitions, refusal, draft → unrelated message → confirm.
- **Live evaluation** (`tests/live_eval.py --runs 3`): 25 scenarios, including the original 22 and three task-review checks for another campaign, a newly uploaded campaign and a date before attendance exists. Expected numbers come from the oracle; latency, OpenAI calls, retries and tokens are reported. The first run on new questions was the unbiased score (56/60); later scores are after fixes. The known task-review regression and its follow-up scenarios are explicitly not labelled held out. Run just those with `--only q22,q23,q24,q25`; targeted results never overwrite the full evaluation report.
- **Decision workflow checks:** `tests/test_workflows.py` covers calculation explanations, relevant versus unrelated edits, explicit evidence confirmation, stale previews, saved-plan persistence, result provenance, zero denominators, migration and isolation. `tests/live_workflows.py` runs six bounded real-model development checks (paid API, disposable data) and writes `tests/live_workflows_results.json`; these are separate from the historical evaluation and are not a held-out accuracy estimate.

### Deployment

The container keeps every database under `/data`, so **a persistent disk must be mounted there** (a host that wipes the disk restarts everyone from the seed). One process only.

- **Railway:** new project → deploy from the GitHub repo → set the service's root directory to `growth-center` (it reads `railway.json` and the `Dockerfile`) → add a volume mounted at `/data` → set `OPENAI_API_KEY` in Variables → generate a domain. Health check: `/api/health`.
- **Render:** New → Blueprint → pick the repo; `render.yaml` defines a Starter web service with a 1 GB disk at `/data`. Paste `OPENAI_API_KEY` when asked.
- Verified locally with Docker: an edit and a new task survived `docker restart` and a fresh container on the same volume; a second browser kept the original numbers; the plan tasks were not duplicated.
- No login: anyone with the link can use the analyst, so keep a spending limit on the OpenAI project.

**Final deployment checklist** (run `growth-center/deploy_check.py` from your machine against the live URL):
1. Host settings: one instance, a persistent volume at `/data`, health check `/api/health`, HTTPS on.
2. Variables: `OPENAI_API_KEY` (pasted in the host's dashboard, never committed), `OPENAI_MODEL` (see the model note in Known limitations), `OPENAI_REASONING_EFFORT=low`.
3. OpenAI project: a monthly spending limit is set.
4. `python deploy_check.py https://<app> before`: health, key present, isolated workspaces, cookie `HttpOnly; SameSite; Secure`, page revalidation, original numbers (2,050 attendees, ₹2,74,000), 13 proposed plan tasks, a saved change hidden from a second visitor.
5. Restart or redeploy the service in the host's dashboard, then `python deploy_check.py https://<app> after`: the change survived and the plan tasks were not duplicated.
6. `python deploy_check.py https://<app> chat`: one streamed question (about 1 cent). Progress lines must arrive before the answer (otherwise the host's proxy is buffering), and the turn must finish without a proxy timeout.
7. In a browser: Overview, Tasks (Accept a proposed task), Edit data (edit a value, then "Start over → Start a fresh workspace"), and one chat with a task draft confirmed by the button.

All of steps 4–7 passed on the live Railway deployment (29 Nov 2026), including a restart between `before` and `after`; see the [test report](growth-center/tests/TEST_REPORT.md#live-deployment-railway). They also passed against the local server and a local Docker container.

### Demo workflow (one complete insight → action loop)

1. **"Which campaigns should we scale or cut, and why?"** The analyst calls the verdict and funnel tools. It names Paid Social and Creators as cut candidates (₹274 and ₹337 per attendee, 2.0× and 2.5× the blended ₹134, fact) and says the threshold is an assumption.
2. **"Is Paid Social's low show rate about timing?"** This is a follow-up. It answers from the lead-time table: 57–62% in every bucket, so timing doesn't explain it; it notes this is an association with the channel and its audience, not proof of cause.
3. **"Which age group attends most?"** It answers that the data has no age field, and offers what exists.
4. **"Create a task for Arjun to move Paid Social to retargeting only, due next Friday."** It drafts a proposal and a card appears with the evidence.
5. **Click Confirm.** The task appears on the Tasks board as AI-sourced.
6. **Edit data → Daily Marketing:** double a Paid Social spend row; the banner shows what moved. Then ask again: the answer and the signals change.

## 8. Tools used

- **Claude Code** (Anthropic, Claude Opus 5.5): analysis, model code, app code, tests, slide drafting. Plan: Claude Pro.
- **Codex** (OpenAI): an independent review of the A vs B choice (see [`debate/`](debate/)) and a code review before release (fixes in the [test report](growth-center/tests/TEST_REPORT.md)). Plan: ChatGPT Pro.
- **OpenAI API:** the model behind the embedded analyst (`gpt-6.1-terra` via the Responses API), set by `OPENAI_MODEL`. Pay-as-you-go.
- **Python 3.13:** openpyxl, FastAPI, Uvicorn, SQLite, pytest.
- **Front end:** Chart.js 4.4.1, marked 12, DOMPurify 3.1 (CDN).

**Reused:** the dataset and the public sources above. **Written for this project:** everything else.

**Verified:** see [Testing](#testing) and the [test report](growth-center/tests/TEST_REPORT.md). Codex's code review (confirmation-guard gaps, the gpt-5-mini shutdown, causal overclaims, raw-versus-cleaned counts, deployment checks) is fixed and tested there. Codex's dataset findings in [`debate/`](debate/) (row counts after dedup, the 3,310 → 3,290 → 2,090 → 2,050 attendance chain, spend before and after post-event credits, 1,925 of 2,800 registered attendees, cost per attendee by campaign) are regression tests.

## 9. Known limitations

- **Placeholders:** the budget, channel ceilings and venue inputs are placeholders. The ceilings move the stretch the most after cost escalation.
- **Cost escalation (e)** isn't evidenced. The downside case covers it, and the cost index reads it live.
- **Historical replay only:** signals compare the loaded records with the original 2025 records. There are no 2026 actuals, so pace lines are projections only.
- **Attribution** is first touch (the campaign that first identified a person), as in the dataset.
- **The optional ambassador pay split** (not in the plan) ignores clustering by ambassador, so its true detectable gap is larger than stated. **Commit-to-come's test** is underpowered (65% at +10pp).
- **No login or roles.** Each browser has a private workspace, but anyone with the link can use it (and the analyst). Clearing cookies starts a new workspace.
- **Hosting:** SQLite needs a persistent disk and a single process. On hosts that wipe the disk, everyone restarts from the seed.
- **The AI analyst's answers depend on the OpenAI model.** Numbers come from tools, but tool choice varies run to run; the live evaluation measures a pass rate, not a guarantee (see the test report).
- **Model:** `gpt-6.1-terra` ($1.00 input / $0.05 cached / $5.00 output per million tokens; about half a US cent per answer in the evaluation). It replaced `gpt-5-mini`, which OpenAI shuts down on 11 Dec 2026. Both candidates were evaluated: gpt-6.1-terra 66/66, gpt-5.4-mini 64/66, a gap within noise; gpt-6.1-terra was chosen because one gpt-5.4-mini miss was a reasoning error and because OpenAI's deprecations page lists it as the replacement ([test report](growth-center/tests/TEST_REPORT.md)). gpt-5.4-mini is a cheaper fallback (set `OPENAI_MODEL`). Newer models accept tools with reasoning only through the Responses API, so the analyst moved there; chats saved by the older loop still load. Any future model change should be re-run through `tests/live_eval.py`.
- **Confirmation checks are English keyword and structure rules.** A chat confirmation may contain only approval words, words pointing at the draft and filler; anything else (a question, a condition, a change, another action) is refused and the analyst asks again. This fails closed, so some genuine approvals with extra words are refused too; the Confirm button always works.
- **Workspaces are pruned** beyond `GC_MAX_VISITORS` (least recently used first).
