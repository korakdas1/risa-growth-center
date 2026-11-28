# CampusFest Growth Plan + Growth Center

**Challenge A: Attendee Growth · Chennai** · Korak Das (EP22B031, IIT Madras, ep22b031@smail.iitm.ac.in) · RISA Labs Growth APM assignment

| Deliverable | Where |
|---|---|
| Three-slide PDF | [`slides/Growth-Strategy.pdf`](slides/Growth-Strategy.pdf) |
| Working product | [`growth-center/`](growth-center/): dashboard, campaign and task manager, and an embedded AI analyst. Setup is below. |
| Slide content with full backup | [`model/SLIDE1.md`](model/SLIDE1.md), [`model/SLIDE2.md`](model/SLIDE2.md), [`model/SLIDE3.md`](model/SLIDE3.md) |
| Calculations | [`model/`](model/) scripts and their saved outputs, plus [`growth-center/calc.py`](growth-center/calc.py), the shared library |

Tags used throughout: **[D]** fact from the dataset · **[S]** external source · **[A]** assumption · **projection** = facts × assumptions.

---

## 1. The plan in one paragraph

CampusFest 2025 drew **2,050** unique verified attendees on ₹2.74L of marketing spend [D]. The 2026 target is **4,175 base and 4,733 stretch** (downside 3,344), on a placeholder ₹6L budget [A].

- **The binding constraint is warm-channel capacity, not money.** Partner colleges, referrals, ambassadors, search and community groups bring people who show up (81–92%) at ₹69–108 per attendee. Cold paid audiences show up at 59–60% and cost ₹274–337 per attendee [D].
- **The first move is reallocation.** At 2025's own ₹3L, moving money from Paid Social and Creators to the warm channels projects **2,719 attendees (+33%)**.
- **Four bets lift the base to the stretch.** Each is costed and ranked by its value inside the full plan × confidence. A fifth, a cash referral reward, is deprioritised because it's negative inside the plan.
- **Slide 3 turns this into signals.** Expected attendees to date decide which scenario we're in. Each channel's cost per registration against 2025 at the same campaign week decides where the next rupee goes.

## 2. Research and data

**Dataset rules applied** (from the workbook's Read me):
- Deduplicate on stable IDs: 2 daily-marketing, 4 history and 20 check-in rows removed.
- Use the latest status version per registration.
- External people only: staff, internal and test records are removed.
- Attendee = verified, admitted check-in.
- Marketing counts are anonymous platform counts, not people.
- Spend is net of credits.

**Findings that drive the plan [D]:**

| Finding | Number |
|---|---|
| Show rate by channel holds in every lead-time bucket, so it's the channel, not the timing | Paid 57–62%, Creators 58–63%, College 90–94% |
| Nurture email doesn't change attendance | Among confirmed registrants who were sent one: openers 77% (n = 416), non-openers 77% (n = 210) |
| Cost per registration falls with time in warm channels and rises in Paid | College ₹197 in week 2 → ₹69 by the end; Paid ₹108 → ₹137 |
| Paid Social drives the opt-outs | 12.2% of its identified people opted out, against 3–4% for warm channels |
| Waitlist demand was lost | 88 waitlisted, 0 attended |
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
| 2026 budget | ₹6L, allocated by campaign | Placeholder: 2× 2025's revised ₹3L. The headline scales with it |
| Warm-channel ceilings | College and Ambassadors 3×, Community 2×, Organic 1.5× of 2025's identified people | Placeholder. This is the biggest open input: replace with units signed × people per unit |
| Cost escalation e | 0.25 base, 0.50 downside | Cost per identified person × (spend / 2025 spend)^e. No direct evidence; read live from the cost index |
| Overflow channel | Paid Social | The only channel without an audience ceiling |
| Referral ceiling | 0.17 referred people per non-referral registrant | 2025 rate [D] |
| Show-rate cap | 92% | 2025's best channel |
| Bet effects | See §5 | Each one is tested (Slide 3) |
| Verdict thresholds | Scale if ₹/attendee ≤ 1.0× blended; cut if ≥ 1.5× | Rule for the historical scale / change / stop view |
| Signal gates | ≥ 30 registrations and 2 weekly reads in a row | Avoids acting on noise. 2025's week-2 cells sat on 35–91 registrations |

## 4. Calculations

**Funnel per channel.** 2026 identified people = spend ÷ (2025 cost per identified person × (spend / 2025 spend)^e), capped at the ceiling. Budget a capped channel can't use spills to Paid Social. Registered, confirmed and attended people follow at each channel's 2025 conversion rates. Walk-ins are added at 2025's 6.1% share.

| | 2025 [D] | Base | Stretch |
|---|---|---|---|
| Identified people | 3,500 | 6,560 | 6,830 |
| Registered | 2,800 | 5,400 | 5,700 |
| Confirmed | 2,500 | 4,890 | 5,190 |
| Attended + walk-ins | 2,050 | 4,175 | 4,733 |
| ₹ per attendee | ₹134 | ₹144 | ₹127 |

**Capacity at stretch:** about 3,300 people on day 1 and about 920 admits in the peak hour, so 4 entry lanes at 250 per lane-hour [A].

**What moves the stretch most** (one change at a time):

| Change | Attendees |
|---|---|
| e = 0.50 | −1,148 |
| Budget −20% | −698 |
| Ceilings × ⅔ | −522 |
| No show-rate lifts | −195 |
| No retargeting saving | −109 |
| Referral rate 0.12 | −84 |
| Ceilings × 4⁄3 | +74 |

Reproduce with `model/slide1_model.py`, `slide2_ideas.py` and `slide3_triggers.py`. `growth-center/tests/test_golden.py` asserts the app's library returns the same numbers.

## 5. Prioritisation framework (Slide 2)

**In-plan value** is what a bet adds given the others: remove it from the full plan and measure the loss. **EV** = in-plan value × confidence. Confidence is 0.7 if the bet copies something that worked in 2025, and 0.4 if it's a new mechanism. Every bet carries its own cost and is re-run under the downside case.

| Rank | Bet | In plan (base / downside) | EV | Decision |
|---|---|---|---|---|
| 1 | Club Captains: partner-college groups | +205 / 0 | 143 | Double down, gated by a 5-college pilot |
| 2 | Paid Social retargeting only | +109 / +106 | 44 | Do by default |
| 3 | Pay ambassadors per check-in | +98 / +70 | 39 | Split test; stop if recruiting falls ≥ 15% |
| 4 | Commit-to-come (plus-one + reconfirm) | +62 / +75 | 25 | 80/20 A/B |
| 5 | Squad Referral with a cash reward | −27 / −77 | — | Deprioritise; test a non-cash version only |

We reject more creator spend (cut to a ₹30k test with a kill rule), nurture email as a way to raise attendance, broad paid awareness, and an on-ground walk-in drive.

## 6. Experiments and thresholds (Slide 3)

**Two signals:**
- **Pace:** expected attendees to date against stretch and downside lines. Readable from 8 weeks to go.
- **Channel cost index:** ₹ per registration ÷ 2025's at the same campaign week.
  - 🟢 Scale: at or below the plan index.
  - 🔴 Stop: an expected attendee costs at least the next rupee in Paid Social (₹251).
  - 🟡 Change: in between.

Every bet has a gate, and each gate is checked for whether its test can detect the effect in time. For example, Bet 3's 7.2% break-even can't be detected before the event, so the stop line is 85% and the roll-out uses hybrid pay. Details: [`model/SLIDE3.md`](model/SLIDE3.md).

## 7. The Growth Center

```
growth-center/
  calc.py       shared calculations: funnel, targets, diagnosis, verdicts, projection, bets, signals (pure functions)
  services.py   one service layer used by BOTH the dashboard API and the AI analyst's tools
  store.py      SQLite: facts (imported, deduplicated, editable, audit-logged) | assumptions | tasks, proposals, chat;
                per-visitor workspaces (copy of a read-only template on first change)
  analyst.py    OpenAI tool-calling loop, 17 tools, streamed progress, server-side checks on every confirmation
  plan_tasks.py the Slide 2-3 action plan, seeded into every workspace as *proposed* tasks
  app.py        FastAPI routes + visitor middleware + static UI (static/index.html, app.js, style.css)
  Dockerfile, railway.json, ../render.yaml   deployment with the database on a persistent disk at /data
  tests/        offline suite (OpenAI replaced by a scripted fake), independent oracle, live check and live evaluation
```

**What it does (against the brief):**
1. **Measure:** the full funnel, campaign KPIs, targets against actuals (the target version effective on the chosen date), budget against spend, and 2026 projections. An **as-of date** replays any day: no later outcome leaks into an earlier date.
2. **Diagnose:** the bottleneck stage per campaign against the portfolio, show rate by campaign × lead time, the email effect, guardrails, and the weekly cost curve.
3. **Decide:** scale / change / stop per campaign (historical rule) and the Slide 3 signals with their actions; bets, sensitivity, and a what-if that isn't saved.
4. **Execute:** a task board with owners, campaigns, due dates, priority and evidence; campaign create and edit; "+ Task" from any verdict or signal. Every workspace starts with the Slide 2–3 action plan as 13 **proposed** tasks (labelled "Strategy", owners from the dataset, timing relative to the festival, evidence tagged [D]/[A]/[P]); **Accept** moves one to To do.
5. **Change the data:**
   - Edit any record, add or delete rows, or upload a new workbook (validated before it replaces anything).
   - Edit assumptions.
   - Every change is logged, and "Reset to original data" restores the workbook. "Start a fresh workspace" also restores assumptions, the plan tasks and empty chats.
   - Nothing is cached, so the next page load or chat answer uses the new data.
   - **Each browser gets its own workspace** (cookie `gc_vid`). Reads come from a read-only template until the visitor first changes something; then they get a private copy that survives refreshes, restarts and redeploys. One grader's edits never show up for another.
6. **AI analyst:**
   - Its tools call the same functions as the dashboard, including a generic count/sum/average query over *cleaned* views, so unfamiliar questions get the dashboard's definitions.
   - Every number is labelled fact, assumption or projection.
   - A data dictionary lists what the data **doesn't** contain (ticket price, demographics, 2026 actuals, venue capacity, etc.), so it can say "the data can't answer that".
   - Tasks: the model can only draft a proposal. A person confirms it with the button, or in words in a **later** message. The server checks every chat confirmation against the user's latest message and refuses it if it came in the same turn, says no / maybe / wait, approves "with changes", or is a bare "yes" while two drafts are open or after the analyst offered something else. The model can also cancel a draft the user declines. If the data changed between the draft and the confirmation, the saved task's evidence carries a warning.
   - Progress is streamed: while it works, the chat shows one line per tool ("Reading every campaign's funnel and costs…").

### Setup

```bash
cd growth-center
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt   # or: python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # then put your OpenAI API key in .env
.venv/bin/uvicorn app:app --port 8000
```

Open http://localhost:8000. At start it builds `data/template.db` from `seed/Attendee Dataset.xlsx` (plus the plan tasks) and keeps an untouched copy as `data/original.xlsx`; visitors' workspaces go to `data/visitors/`. The dashboard works without a key; the chat panel says it isn't connected.

Settings (environment or `.env`): `OPENAI_API_KEY`, `OPENAI_MODEL` (default `gpt-5-mini`), `OPENAI_REASONING_EFFORT` (default `low`), `GC_DATA_DIR` (where databases live; `/data` in the container), `GC_ISOLATE` (`1` = a workspace per browser, `0` = one shared database), `GC_MAX_VISITORS` (default 300; the least recently used workspaces beyond this are deleted).

### Testing

Full results, failures and limitations: **[growth-center/tests/TEST_REPORT.md](growth-center/tests/TEST_REPORT.md)**.

- **Offline suite** (`.venv/bin/python -m pytest -q tests`, about 10 minutes, no API calls): golden slide numbers; Codex's audited findings as regression tests; 9 changed workbooks (new campaign, campaign removed from the sheet only, overflow and referral campaigns removed, dates shifted a year, zero spend, no check-ins, new targets, 10× volume) each compared with an **independent oracle** that reads the raw workbook with plain openpyxl; every assumption changed; zero denominators; strict JSON (no NaN); confirmations (no, maybe, yes-with-changes, stale yes, two drafts, the second one, cancel, cross-conversation); stale evidence; per-visitor isolation, refresh and restart persistence.
- **Live check** (`tests/live_check.py`): one scripted conversation against the real API: answer, edit, re-answer, definitions, refusal, draft → unrelated message → confirm.
- **Live evaluation** (`tests/live_eval.py --runs 3`): 22 scenarios, 21 written for the evaluation, each run 3 times in fresh conversations; expected numbers from the oracle; latency, OpenAI calls, retries and tokens reported. The first run on new questions is the unbiased score (56/60); three of them then exposed bugs that were fixed, so later scores are after fixes.

### Deployment

The container keeps every database under `/data`, so **a persistent disk must be mounted there** (a host that wipes the disk restarts everyone from the seed). One process only.

- **Railway:** new project → deploy from the GitHub repo → set the service's root directory to `growth-center` (it reads `railway.json` and the `Dockerfile`) → add a volume mounted at `/data` → set `OPENAI_API_KEY` in Variables → generate a domain. Health check: `/api/health`.
- **Render:** New → Blueprint → pick the repo; `render.yaml` defines a Starter web service with a 1 GB disk at `/data`. Paste `OPENAI_API_KEY` when asked.
- Verified locally with Docker: an edit and a new task survived `docker restart` and a fresh container on the same volume; a second browser kept the original numbers; the plan tasks were not duplicated.
- No login: anyone with the link can use the analyst, so keep a spending limit on the OpenAI project.

### Demo workflow (one complete insight → action loop)

1. **"Which campaigns should we scale or cut, and why?"** The analyst calls the verdict and funnel tools. It names Paid Social and Creators as cut candidates (₹274 and ₹337 per attendee, 2.0× and 2.5× the blended ₹134, fact) and says the threshold is an assumption.
2. **"Is Paid Social's low show rate about timing?"** This is a follow-up. It answers from the lead-time table: 57–62% in every bucket, so it's the channel.
3. **"Which age group attends most?"** It answers that the data has no age field, and offers what exists.
4. **"Create a task for Arjun to move Paid Social to retargeting only, due next Friday."** It drafts a proposal and a card appears with the evidence.
5. **Click Confirm.** The task appears on the Tasks board as AI-sourced.
6. **Data → daily_marketing:** double a Paid Social spend row. Then ask again: the answer and the signals change.

## 8. Tools used

- **Claude Code** (Anthropic, Claude Opus 5.5): analysis, model code, app code, tests, slide drafting. ⟨plan⟩
- **Codex** (OpenAI): an independent review of the A vs B choice (see [`debate/`](debate/)). ⟨plan⟩
- **OpenAI API:** the model behind the embedded analyst, set by `OPENAI_MODEL`. Pay-as-you-go.
- **Python 3.13:** openpyxl, FastAPI, Uvicorn, SQLite, pytest.
- **Front end:** Chart.js 4.4.1, marked 12, DOMPurify 3.1 (CDN).

**Reused:** the dataset and the public sources above. **Written for this project:** everything else.

**Verified:** see [Testing](#testing) and the [test report](growth-center/tests/TEST_REPORT.md). Codex's findings in [`debate/`](debate/) (row counts after dedup, the 3,310 → 3,290 → 2,090 → 2,050 attendance chain, spend before and after post-event credits, 1,925 of 2,800 registered attendees, cost per attendee by campaign) are regression tests.

## 9. Known limitations

- **Placeholders:** the budget, channel ceilings and venue inputs are placeholders. The ceilings move the stretch the most after cost escalation.
- **Cost escalation (e)** isn't evidenced. The downside case covers it, and the cost index reads it live.
- **Historical replay only:** signals compare the loaded records with the original 2025 records. There are no 2026 actuals, so pace lines are projections only.
- **Attribution** is first touch (the campaign that first identified a person), as in the dataset.
- **Bet 3's test** ignores clustering by ambassador, so its true detectable gap is larger than stated.
- **No login or roles.** Each browser has a private workspace, but anyone with the link can use it (and the analyst). Clearing cookies starts a new workspace.
- **Hosting:** SQLite needs a persistent disk and a single process. On hosts that wipe the disk, everyone restarts from the seed.
- **The AI analyst's answers depend on the OpenAI model.** Numbers come from tools, but tool choice varies run to run; the live evaluation measures a pass rate, not a guarantee (see the test report).
- **`gpt-5-mini` is marked deprecated by OpenAI** (still served and listed at $0.25 / $2.00 per million input / output tokens). Switching `OPENAI_MODEL` to a newer mini model should be re-checked with `tests/live_eval.py`.
- **Confirmation checks are English keyword and structure rules.** They fail closed: an unusual phrasing of "yes" may be refused, and the analyst then asks again; the Confirm button always works.
- **Workspaces are pruned** beyond `GC_MAX_VISITORS` (least recently used first).
