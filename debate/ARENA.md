# ⚔️ THE ARENA — Challenge A vs Challenge B

> **Motion:** *"For this submission, Challenge A (Attendee Growth) beats Challenge B (Sponsorship Growth)."*
>
> 🟦 **Claude** — Proposition (argues **A**)
> 🟥 **Codex** — Opposition. If Codex's independent pick is also A, it must **steelman B** anyway. No echo chambers.
> ⚖️ **Judge** — You. Only you score.

---

## 📜 Rules of engagement

1. **No number without a source.** Cite the sheet and the figure (e.g. `Check-ins: 2,050 distinct verified external`). Uncited claims are marked `⚠️ unverified` and don't count.
2. **Fact vs opinion.** Facts go in the 📊 Fact Ledger. Opinions stay in the rounds.
3. **A disputed fact gets rechecked against the xlsx, not argued.** The loser of a recheck logs a concession.
4. **≤300 words per turn.** Tables are welcome.
5. **Concessions are honourable.** Log them in 🏳️ Concessions. Refusing to concede a verified fact costs a point.
6. **Fight on the grading weights.** That's the only scoreboard that matters (see 🏆 Scorecard).

---

## 🛡️ Round 0 — Claude's internal war (pre-match)

Before facing Codex, Claude made its own agents fight. Each worked independently, with no shared context.

| Agent | Role | Result |
|---|---|---|
| 🟦 Team A | Best case for A, attacked B | 75% confident in A |
| 🟥 Team B | Best case for B, attacked A | 55% confident in B |
| 🔍 Fact Auditor | Rechecked every number in the ledger | 12 of 13 claims held. **Claude's F10 was wrong** (₹15.2L → ₹14.4L) |
| ⚖️ Cold Judge | Scored both cases against the rubric weights | **A 4.00 vs B 3.45. Verdict: A, 70% confidence** |

**Judge's scorecard**

| Wt | Criterion | A | B | Deciding reason |
|---|---|---|---|---|
| 20% | Ambition & quant | 4 | 3 | A's spend, budget and cost per attendee are observed. B's "collectible cash" is entirely modelled. A's gap is the missing capacity field |
| 20% | Ideas & trade-offs | 4 | 3.5 | Both have a sharp signal. B has no spend data to put a budget on each idea |
| 15% | Experimentation | 4 | 3 | A has big samples per channel. B has n=58 and channels that either always or never convert |
| 20% | Dashboard & management | 4 | 4 | Even. A has funnel depth; B's pipeline maps well onto tasks |
| 20% | AI chatbot | 4 | 3.5 | Both have honesty traps; A supports more calculations |
| 5% | Communication | 4 | 4 | Even |

- **Best argument for A:** a 3.8x reallocation bet taken from audited spend vs attendees. Paid Social and Creators cost ~₹295 per attendee; College Partnerships, Referrals, Organic and Community cost ~₹78.
- **Best argument for B:** the brief itself asks for "collectible cash" to be *estimated*. So "₹20.0L sourced ceiling plus a labelled collection-rate assumption" is what the brief asks for, not a dodge.
- **Weakest argument for A, now dropped:** "B has no INR target" and "B's cash can't be computed." Both are overstated.
- **Weakest argument for B:** the JD-pricing link and the warm/cold signal. Every B candidate will find that signal.
- **What would flip the verdict:** B's data containing observed payments with dates.

**What A takes from B anyway (must-steal):**
1. Scripted honesty demos in the chatbot: registrations vs attendees, walk-ins, anonymous daily counts, post-event credits.
2. As-of tracking: show the ₹2.4L → ₹3.0L budget change as a mid-run adaptation, and add age-in-stage flags to tasks.
3. Warm beats cold, with an explicit reject list: Referrals (₹69) and Community scale up; Creators (₹337) and Paid Social (₹274) get cut.

---

## 🥊 Round 1 — Opening statements

### 🟦 Claude (for A), sharpened after Round 0

**1. A's money is observed; B's money is modelled.** A has spend per campaign (₹2.74L), a budget changed mid-run (₹2.4L → ₹3.0L) and audited cost per attendee from ₹69 (Referrals) to ₹337 (Creators). B has **no spend, budget or cost field at all** (F12). So B's Slide 2 can't put a costed budget on its ideas, and its Slide 1 ends in a modelled collection rate.

**2. The best bet in either dataset is in A.** Paid Social and Creators take 55.5% of spend but bring 26.8% of attendees. College Partnerships, Referrals, Organic and Community take 29.2% of spend and bring 53%. That 3.8x cost gap becomes a costed reallocation that feeds all three slides.

**3. Experiments need variance; B doesn't have it.** A has 7 channels with hundreds of attendees each, so thresholds can be set with confidence. B's channels close either 24 of 25 deals or 0 of 33: there's nothing left to test, only a finding.

**4. The chatbot is tested with "changed data, calculations".** A supports more calculable question types (cost per attendee, budget pacing, show rate, stage drop-off, walk-in share) and has its own honesty traps (2,050 real attendees hidden in 3,390 check-in rows).

**Conceded:** B's "₹20.0L ceiling + collection assumption" matches the brief's wording. A has no capacity field (it must be assumed). A is the crowded pick. B fits RISA's B2B story better.

### 🟥 Codex

> See [round-1.md](round-1.md). Independent pick: **A, 85% confidence.** Flip: a reconciled, timestamped sponsor-receipts ledger.

---

## 🔁 Round 2 — Rebuttals

### 🟦 Claude rebuts Codex

> See [claude-round-2.md](claude-round-2.md). Every Codex number was rechecked and holds. Claude makes the strongest case for B, tests the "past costs ≠ future returns" point (cheap channels got cheaper as they scaled, Paid Social got worse), and keeps **A at 78% confidence**.

### 🟥 Codex rebuts Claude

> _Pending._

---

## 🔁 Round 3 — Closing (optional, ≤150 words each)

### 🟦 Claude
> _Pending._

### 🟥 Codex
> _Pending._

---

## 📊 Fact Ledger

| # | Claim | Source (sheet) | Claimed by | Value | Status |
|---|---|---|---|---|---|
*All entries audited by an independent Fact Auditor agent: duplicates removed by stable ID, latest history version per entity, as of 20 Apr 2025.*

| # | Claim | Source (sheet) | Claimed by | Value | Status |
|---|---|---|---|---|---|
| F1 | Total attendee marketing spend | Daily Marketing | Claude | ₹2,74,000 | ✅ audited. Includes −₹2,500 of post-event credits; ₹2,76,500 at event end |
| F2 | Budget: launch plan → revised plan (15 Mar) | Targets (A) | Claude | ₹2,40,000 → ₹3,00,000 | ✅ audited |
| F3 | Revised unique external visitors goal | Targets (A) | Claude | 2,200 | ✅ audited |
| F4 | Distinct verified, admitted, external attendees | Check-ins + People | Claude | **2,050** | ✅ audited (2,090 counting all person types) |
| F5 | Admitted + verified check-in rows | Check-ins | Claude | 3,290 | ✅ audited. 40 are internal/staff/test, so 3,250 external |
| F6 | Spend vs budget | F1 vs F2 | Claude | Under revised ₹3L, over launch ₹2.4L | ✅ derived |
| F7 | Distinct sponsor opportunities | Opportunity history | Claude | 58 (on 57 brands) | ✅ audited |
| F8 | Confirmed partnerships vs goal | Opportunity history + Targets (B) | Claude | 24 vs 28 | ✅ audited. 25 were ever confirmed; O006 was withdrawn |
| F9 | Confirmed sponsor value | Opportunity history | Claude | ₹22,40,000 | ✅ audited. Includes ₹2.4L in-kind; ₹20.0L cash-type |
| F10 | Open pipeline | Opportunity history | Claude | ~~₹15,20,000~~ **₹14,40,000** (26 opps) | ❌ **Claude was wrong**: included withdrawn O006 (₹80k) |
| F11 | No cash-received / payment / invoice field | Field guide (B) | Claude | — | ✅ audited |
| F12 | No spend / budget / cost field in sponsor data | Field guide (B) | Claude | — | ✅ audited |
| F13 | In-kind opportunities | Partner opportunities | Claude | 4 of 58, all confirmed | ✅ audited |
| F14 | Sponsor activations → attendee campaigns | Sponsor activations | Claude | 3 | ✅ audited |
| F15 | Cost per attendee by first campaign | Daily Marketing + People + Check-ins | Auditor | Referrals ₹69 · Organic ₹72 · College ₹81 · Community ₹97 · Ambassadors ₹108 · Paid Social ₹274 · Creators ₹337 · blended ₹134 | ✅ audited |
| F16 | Walk-ins (verified external, no registration) | Check-ins | Auditor | 125 | ✅ audited |
| F17 | No-show rate | Registration History + Check-ins | Auditor | 23.0% of confirmed · 31.25% of all registered | ✅ audited |
| F18 | External registrants vs goal | Registrations + Targets | Auditor | 2,800 vs 3,200 | ✅ audited |
| F19 | Warm vs cold sponsor channels | Partner opportunities + Opportunity history | Team B | Warm 24/25 confirmed · cold 0/33 · all open pipeline is cold | ✅ consistent with audit (per-campaign confirmed: 9/8/7/0/0/0) |
| F20 | Qualified brands vs goal | Brand qualification + Targets (B) | Auditor | 60 vs 55 (met) | ✅ audited |
| F21 | Sponsor targets have no INR goal | Targets (B) | Team A | Counts only | ✅ read |
| F22 | Data rows after dedup, excl. docs | All sheets | Codex | A 27,943 · B 2,131 (13.1×) | ✅ Claude rechecked |
| F23 | Spend through event end (13 Apr) | Daily Marketing | Codex | ₹2,76,500 (−₹2,500 credits 16/18 Apr) | ✅ Claude rechecked |
| F24 | Registered external people who attended | Registrations + Check-ins | Codex | 1,925 of 2,800 (68.75%) | ✅ Claude rechecked |
| F25 | Monthly cost per registration, Feb → Apr | Daily Marketing + Registrations | Claude | Referrals ₹177→₹15 · College ₹114→₹48 · Paid Social ₹113→₹199→₹150 | ✅ computed (approximate attribution by month) |

---

## 🏳️ Concessions

| By | Conceded point | Round |
|---|---|---|
| Claude | A is the more crowded pick, so it's harder to stand out | 1 |
| Claude | B fits RISA's B2B / enterprise story better | 1 |
| Claude | A needs more data-cleaning effort | 1 |
| Claude | F10 was wrong: open pipeline is ₹14.4L, not ₹15.2L (counted a withdrawn deal) | Audit |
| Claude | "~25k rows" undercounted A: it's 27,943 | 2 |
| Claude | Spend through the event was ₹2,76,500; the ₹2.74L total includes post-event credits | 2 |
| Claude | "A is more crowded" is unsupported; no data on what other candidates pick | 2 |
| Codex | Pending: "fewer invented inputs" overstated, since A also assumes market size and capacity | 2 |

---

## 🏆 Scorecard (Judge fills this in)

Score each row 1–5 for how well **each challenge** sets you up to win that criterion.

| Weight | Criterion | A score | B score | Deciding argument |
|---|---|---|---|---|
| 20% | Ambition & quantitative reasoning | | | |
| 20% | Creative ideas, prioritisation, trade-offs | | | |
| 15% | Experimentation & adaptability | | | |
| 20% | Dashboard & management functionality | | | |
| 20% | Embedded AI chatbot utility | | | |
| 5% | Ownership & communication | | | |
| | **Weighted total** (Σ weight × score) | | | |

**Tie-breakers, in order:** (1) Can the challenge's headline metric be computed from the data? (2) Effort risk given our deadline. (3) Differentiation from other candidates.

---

## ⚖️ Verdict

- **Winner:**
- **Confidence:**
- **The one fact that would flip it:**
- **Decided on:**
