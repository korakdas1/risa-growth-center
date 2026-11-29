🟥 **Codex’s independent review**

**The likeliest mark losses are inconsistent decision rules, an experiment gate that permits a losing rollout, and chatbot context that diverges from the task board.** The data cleaning, reproducible calculations, and explicit tradeoffs are strong.

I read the complete brief, inspected the exported slides, reran the models and in-memory calculation checks, and reviewed the code and screenshots. No files changed. Network access failed; current live availability and deployment persistence remain **⚠️ unverified independently**.

## A. Part 1 — slides

**Slide 1: substantially answers the brief; audience sizing is the weak link.**

City rationale, audience priorities, funnel, costs, capacity requirements, base and stretch are present. The reproduced totals match: **2,050 historical attendees; 4,175 base; 4,733 stretch**. Cleaning distinguishes verified external attendees, repeat admissions and walk-ins. [Model output](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide1_model_output.txt:10>)

But audience categories are mainly acquisition channels. There is no operational bridge from the citywide student estimate to reachable groups, signed colleges and incremental people. Channel ceilings remain multiples of historical volume; venue capacity is a requirement rather than a secured constraint. These are credible **conditional scenarios**, not yet a defensible delivery commitment. [Assumptions](</media/korak/workspace/5. HACKATHON/RISA Labs/README.md:58>)

The headline hierarchy works, but the slide packs market research, scenarios, capacity, evidence and an equation into competing panels. Move derivations into the backup. [Layout](</media/korak/workspace/5. HACKATHON/RISA Labs/slides/slides.html:42>)

**Slide 2: differentiated bets, strong tradeoffs, incomplete presentation of execution.**

Group sales, retargeting, ambassador compensation, attendance commitment and referral rewards are distinct mechanisms. Confidence-weighted contribution is stated; budgets, effort and KPIs appear; the explicit reject list earns credit. Rejecting the cash referral idea despite proposing it shows judgment. Some start dates require the backup timeline. [Bets](</media/korak/workspace/5. HACKATHON/RISA Labs/slides/slides.html:93>), [timeline](</media/korak/workspace/5. HACKATHON/RISA Labs/model/SLIDE2.md:104>)

Contribution calculations reproduce. However, the displayed leave-one-out contributions are **not additive**; say that beside the total. The opening reference to the historical-budget scenario also makes the contribution baseline harder to follow. [Calculation definition](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide2_ideas.py:55>)

Retargeting deserves a capacity constraint: the strategy calls its pool small, while the model makes Paid Social the uncapped overflow destination. [Slide](</media/korak/workspace/5. HACKATHON/RISA Labs/slides/slides.html:132>), [model](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide1_model.py:72>)

**Slide 3: measurable thresholds, but not consistently sensible or implemented.**

Risks, signals and actions are largely covered. The ambassador experiment breaks even at a **7.2% recruiting decline**, yet rollout is allowed above **85% of control**. That permits a losing interval. “Hybrid pay caps the risk” supplies neither a quantified cap nor revised economics. [Gate](</media/korak/workspace/5. HACKATHON/RISA Labs/slides/slides.html:133>)

Commit-to-come honestly postpones its verdict until festival day, but its reconfirmation signal has no actionable pre-event threshold. Its **20% control arm costs approximately 20 attendees**, calculated in the backup but omitted from the stretch headline. [Power calculation](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide3_triggers_output.txt:36>)

The matrix is readable when studied, not quickly scanned. Prioritize the decision and trigger; shorten the supporting prose.

Scores below are my judgments using the [brief’s rubric, page 4](</media/korak/workspace/5. HACKATHON/RISA Labs/IIT Madras - RISA Labs Growth APM Assignment.pdf>).

| Rubric row | Weight | Score | Deciding reason |
|---|---:|---:|---|
| Ambition and quantitative reasoning | 20% | 4/5 | Reproducible scenarios; reachable audience ceilings remain weakly justified. |
| Ideas, prioritization and tradeoffs | 20% | 4/5 | Distinct mechanisms and explicit rejection, with costed contribution estimates. |
| Experimentation and adaptability | 15% | 3/5 | Numeric gates exist, but the ambassador rollout does not protect break-even. |
| Dashboard and management | 20% | 4/5 | Broad working coverage; editable decision constraints are unreliable. |
| Embedded chatbot | 20% | 4/5 | Strong grounding architecture; execution and date context can become inconsistent. |
| Ownership and communication | 5% | 4/5 | Thorough provenance and candid limitations; slides demand too much reading. |

## B. Part 2 — app

**Dashboard/management: 4/5.** Funnel, versioned targets, campaign KPIs, diagnosis, projections, editable records, campaign management and task fields are implemented. Dashboard and analyst share calculation services; the in-memory historical and changed-data checks passed. SQLite persistence and visitor isolation are implemented, though I did not independently retest deployment restarts. [Services](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/services.py:38>), [checks](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/tests/test_golden.py:26>), [storage](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/store.py:90>)

The important gaps:

- Slides stop Paid Social at **₹97**, while the seeded task stops above **₹78**. [Slide](</media/korak/workspace/5. HACKATHON/RISA Labs/slides/slides.html:132>), [task](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/plan_tasks.py:19>)
- Paid Social bypasses consecutive-read gating. Changing `reads_in_a_row` from **2 to 5** produced identical output: the setting is accepted but unused. [Validation](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/store.py:454>), [signals](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/calc.py:531>)
- What-if defaults cost escalation to **0.25**, overriding a changed assumption when Run is clicked. [UI](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:266>)
- Strategy tasks lack dates; accepting them does not resolve deadlines. Pace remains a projected table rather than an actual-versus-plan operating view. [Tasks](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:312>), [pace](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:262>)

**Chatbot: 4/5.** Shared tools, arithmetic support, refreshed data, missing-field awareness and server-side confirmation checks are substantial strengths. The supplied walkthrough demonstrates diagnosis, follow-ups, refusal and confirmed task creation. [Tools and rules](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/analyst.py:35>)

But the Tasks screenshot shows a created task followed by “The draft is still waiting for confirmation.” Button execution updates the proposal without appending the result to conversational history; subsequent context supplies only pending proposals. [Execution](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/analyst.py:262>), [context](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/analyst.py:362>)

Also, the dashboard’s selected date never reaches the chat request. An unspecified-date answer defaults to the end of records. [Request](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:445>), [default](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/analyst.py:44>)

## C. First-time reviewer UX

The reviewer needs fast proof of correctness; the festival team needs clear decisions, owners and deadlines.

**Hypothetical first ten minutes:** Overview provides a useful starting strip and visible verdict. Campaigns exposes supporting metrics, but horizontal scrolling hides decisions. Asking the analyst works naturally until wide answer tables require sideways reading. “Change a number” then opens database-shaped records; planning assumptions expose JSON. Finally, accepting a strategy task leaves scheduling unresolved. [Campaign table](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:163>), [editing](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:328>), [assumptions](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:267>)

Suggested replacements:

| Existing string | Replacement |
|---|---|
| “Reg/ident” | “Registration rate” |
| “keep the spill” | “Keep the remaining budget here” |
| “daily_marketing” | “Daily campaign spend and activity” |
| “Cost escalation e” | “How quickly acquisition costs rise” |
| “whether the cause is the channel or the timing” | “Compare attendance by campaign and registration timing” |

The last replacement removes a causal promise the observational data cannot support. [Current diagnosis copy](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/static/app.js:218>)

## D. Ranked fixes

Ordered by expected rubric gain relative to effort:

| Rank | What and where | Why it gains marks | Effort |
|---:|---|---|:---:|
| 1 | Synchronize confirmed/cancelled task state into `analyst.py` context. | Repairs a visible execution-follow-up failure. | S |
| 2 | Pass selected date through `static/app.js`, `app.py`, `analyst.py`. | Keeps chatbot answers aligned with dashboard evidence. | S |
| 3 | Initialize what-if from saved assumptions in `static/app.js`. | Makes changed-constraint testing trustworthy. | S |
| 4 | Unify thresholds and enforce configured gates in `calc.py`, `plan_tasks.py`, slides. | Repairs contradictory recommendations across deliverables. | M |
| 5 | Redesign ambassador rollout and deduct experiment holdouts in model/slides. | Connects experiments to economic success rather than detectability alone. | M |
| 6 | Replace ceiling multiples with unit-based audience estimates; cap retargeting. | Strengthens the central growth-target argument. | M |
| 7 | Simplify `slides.html`; clarify nonadditive contributions and baseline. | Makes the reasoning assessable at a glance. | S |
| 8 | Add typed planning controls and resolve owner/deadline when accepting tasks in `static/app.js`. | Turns analyst-oriented tooling into usable team execution. | M |

**Overall: 3.85/5 weighted**

**The one change that matters most:** make the slide thresholds, app signals and resulting tasks use one consistent, tested decision rule.