# 🟦 Claude — Round 1: independent review of Part 1 (slides) and Part 2 (app)

Written before reading Codex's review.

## A. Part 1, the slides

**Slide 1 (How high can we aim?): strong on maths, weak on readability.**
- ✅ The funnel uses 2025's observed rates (80% registered, 89% confirmed, 77% attended, 6.1% walk-ins) and shows base, stretch and downside. A same-budget case (2,719 at ₹3L) separates reallocation from extra money. Capacity is planned (day 1 and peak hour, entry lanes). Facts, sources, assumptions and projections are tagged.
- ⚠️ **The 2× rests mainly on doubling the budget to ₹6L**, an assumption (A). The slide never says why ₹6L. A reviewer will ask "where does the money come from?" and "why not ₹4L?". One line is needed, e.g. "₹6L = the point where every warm channel hits its ceiling; beyond it each rupee goes to Paid Social at ~₹320".
- ⚠️ **"Audiences and their potential size"** (a brief bullet) is only half answered. The 5 lakh students give a total, but the per-segment pool sizes are ceilings set at "1.5–3× 2025 (A)", and the slide calls this "the biggest open input". A small "pool → ceiling" column per segment (e.g. partner colleges × students per college) would close it.
- ⚠️ **The model box is a formula with an exponent `e`.** It's correct, but most reviewers won't read it. Say it in words: "each extra rupee buys a little less than the last".
- Minor: the title says 4,200 / 4,700 but the card says 4,175 / 4,733. Use one pair.

**Slide 2 (Where will we place our bets?): the best of the three.**
- ✅ A stated framework (leave-one-out in-plan value × confidence 0.7 / 0.4). The ranking follows from it (EV 143, 44, 39, 25, −19). Each bet has a downside value, budget, effort, start date and a test with a KPI. There are explicit "double down / do by default / small test / deprioritise" calls and a reject list with data reasons. This is what the 20% row asks for.
- ⚠️ **The biggest idea, reallocation (+669 at the same ₹3L), sits outside the five as "Bet zero"**, while Bet 5 is negative. A reviewer counting "five distinct strategies" sees 4 positive ones plus one rejected. Defensible, but say it in one line ("Bet 5 is ranked last on purpose: we tested it and the cash version loses").
- ⚠️ **"Execution timeline" is only a start date.** The full timeline is in the README. A one-row week strip (12 wks → festival) would answer it on the slide.
- ⚠️ Jargon: "in-plan", "leave-one-out", "fill", "spill", "pp", "people-weeks". APM reviewers know EV and pp; "spill" and "fill" are our own words.

**Slide 3 (How will we know it's working?): rigorous but the densest.**
- ✅ Every idea has a critical variable, an early signal with timing, and numeric scale / change / stop thresholds. Noise guards (≥30 registrations, 2 weekly reads) and power checks ("too small to detect in time") show real experimentation thinking.
- ⚠️ **A 7×5 table in about 9 pt type.** A reviewer will skim it. Make one row the worked example (Whole plan or Paid) and lighten the rest.
- ✅ **The slide's promises match the app**: as-of replay, signal table with "+ Task", what-if, cost index, the n<30 refusal and confirmation-gated tasks all exist (`app.py` /api/signals, /api/whatif; `calc.py` cost index, min-n). Good. Many candidates over-promise here.

**Slide scores (how well each sets us up):** Ambition & quant 4/5 · Ideas & trade-offs 4.5/5 · Experimentation 4.5/5. Readability is the common weakness. The content is there, but a busy reviewer must work for it.

## B. Part 2, the app

**Dashboard & management: 4/5.** Funnel, targets vs actuals, campaign KPIs, diagnosis, the scale/change/stop verdict, tasks with owners and deadlines, edits and uploads that recompute everything, persistence per visitor, change log. All verified live (deploy_check 11/11, upload check). Lost point: **after an edit, nothing tells the reviewer what moved.** The rubric's "changes update the analytics" is true, but the reviewer has to hunt for it.

**Chatbot: 4.5/5.** Grounded in tools over live data, shows its tool calls, labels fact/assumption/projection, handles follow-ups, says "no age field", and won't create a task on a question, only on a confirm (enforced server-side). Lost half point: answers are long and read like an analyst's notes; a reviewer wants the one-line answer first.

## C. UX for a first-time reviewer

The real user is a RISA reviewer with ~10–15 minutes and the rubric open. They will try four things: read the state, ask the bot, change data, turn an insight into a task. The app supports all four, and "Start here" names them. Hesitation points:

| Where | Now | Problem | Change to |
|---|---|---|---|
| Verdict reasons | "Rs 337 per attendee is >= 1.5x blended (Rs 187). Weakest stage: confirmed -> attended (-17pp vs portfolio)." | Code-like symbols and analyst words | "₹337 per attendee, 1.8× the ₹187 average. Most confirmed people didn't come (17 points worse than other campaigns)." |
| Verdict | "scale by adding units" | "units" is unclear | "Scale: add colleges or referrers (it's at its audience limit)" |
| Header | "View as of" | Purpose unclear | "Go back to a date" |
| Edit data | sheet `daily_marketing`, campaign IDs C02 | Feels like a database | "Daily marketing spend", campaign names |
| Nav legend | fact / assumption / projection legend in the sidebar | Abstract | Keep the tags (the brief asks for them) but explain on hover |
| After an edit | header pill says "1 edit to …" | Doesn't say what changed | Banner: "Paid Social spend changed → ₹274 → ₹547 per attendee, verdict now Stop" |
| 1366 px laptop | menu + content + chat = 3 columns | Main area cramped | Chat as a slide-over panel below ~1440 px |

Too technical? Yes in the wording, not in the numbers. Keep the numbers exact. Write the reasons the way a growth lead would say them out loud.

## D. Ranked fix list (score gain ÷ effort)

1. **"What changed" banner after an edit or upload** (`static/app.js` loadMeta/overview): proves the 20% dashboard row's "changes update analytics" in one glance. M.
2. **Plain-language verdict reasons** (`calc.py` verdict reason strings, also used by the chatbot): fixes the most-read text in the app. S.
3. **Slide 1: one line justifying ₹6L + per-segment pool sizes**: the 20% ambition row's most likely challenge. S.
4. **Slide 3: lighter table, one worked example row**: readability of the 15% row. M.
5. **Chatbot: one-line answer first, then evidence** (`analyst.py` system prompt): reviewers test it most. S.
6. **Slide 2: a one-row timeline strip + a line on why Bet 5 is listed**: S.
7. **Readable sheet names and campaign names in Edit data**: S.
8. **Chat as a slide-over on laptops**: M.

**Overall: 4.2/5 weighted.** The thinking is strong everywhere; the main risk is that a time-pressed reviewer doesn't see it.

**The one change that matters most:** make the data-change loop visible. Edit a number → a banner says what moved → the bot's next answer uses it. That is what graders say they will test.
