# ⚔️ THE ARENA, Round 3: Is the strategy itself the strongest? (Part 1: slides)

> 🟥 **Codex** (GPT-6 Astra, extra-high effort, read-only) · 🟦 **Claude** (a fresh agent that had never seen the slides) · ⚖️ **Judge**: you
> ARENA-2 checked whether the slides were *correct*. This round asks whether the *strategy* is the best one.

| Round | 🟦 Claude (fresh) | 🟥 Codex |
|---|---|---|
| 1. Independent strategy from only the brief and the data (slides, model and README hidden) | [strat-claude-round-1.md](strat-claude-round-1.md) | [strat-codex-round-1.md](strat-codex-round-1.md) |
| 2. Read everything; attack the current slides and the other side | [strat-claude-round-2.md](strat-claude-round-2.md) | [strat-codex-round-2.md](strat-codex-round-2.md) |

## Round 1 in one table

| | Current slides | 🟥 Codex R1 | 🟦 Claude R1 |
|---|---|---|---|
| Base / stretch | 4,175 / 4,733 | 2,989 / 4,040 | 3,090 / 4,455 |
| Budget | ₹6L (assumed) | ₹3L / ₹3.6L | ₹3L / ₹4.5L (released by gates) |
| Memorable idea | none stands out | **Show-Up League**: your college earns a stage slot when your friends actually arrive | **Attendance Cup**: colleges compete on verified check-ins per 100 students; the winner opens the main stage |

**Both independent sides invented the same creative mechanic** (an inter-college competition scored on verified arrivals) and both kept the base on 2025's ₹3L.

## Round 2 verdicts: both sides rank the current slides first

| Rubric row | Current slides | Codex R1 | Claude R1 | Scored by |
|---|---|---|---|---|
| Ambition /20 | 15 · 15 | 14 · 11 | 12 · 13 | Codex · Claude |
| Ideas & trade-offs /20 | 13 · 13 | 15 · 12 | 16 · 15 | |
| Experimentation /15 | 12 · 13 | 10 · 11 | 9 · 11 | |
| **Total /55** | **40 · 41** | 39 · 34 | 37 · 39 | |

Both sides conceded that the current deck's model is the most rigorous (diminishing returns, ceilings, downside case, leave-one-out, power checks). Its weak spots are creativity and the budget framing.

## 📊 Findings rechecked against the data and model

| # | Finding | Raised by | Recheck | Status |
|---|---|---|---|---|
| S1 | **60 confirmed registrants reached the gate and were never admitted**: 50 denied at 10:00 on day 1, 30 left "pending" at 16:00 on day 2 | Claude R1 | Check-ins × Registration History: 30 + 30 = 60, all confirmed before opening | ✅ Both one-hour bursts. Codex: the data has no reason field, so "scanner failure" is an inference, labelled A |
| S2 | **All 60 are Campus Ambassadors' registrants.** Ambassadors' show rate is 81% (390/480), but 92.9% (390/420) without them | Claude R2 | `Counter({'C01': 60})` | ✅ **Slide 2's reason for Bet 3** ("19% of ambassadors' confirmed registrants didn't come", so pay per check-in) **is mostly a gate problem, not motivation** |
| S3 | Most of the base comes from money: ₹3L → 2,719, ₹6L → 4,175; the bets add 557 | Both | `slide1_model_output.txt` budget sweep | ✅ |
| S4 | The ₹6L base spends ₹1,77,955 on Paid Social for 553 attendees (₹322 each), while slide 1 calls cold paid "fill only" | Claude R2 | Output, BASE table | ✅ |
| S5 | The stretch has Paid "retargeting only" buying 1,232 identified people; 2025 left about 540 warm, non-opted-out leads to retarget | Codex R2 | Output, STRETCH table: ₹96,348 → 1,232 | ✅ The retargeting audience is finite; the model gives Paid no ceiling |
| S6 | Moving ₹21,723 from Paid to Ambassadors raises the base from 4,175 to 4,247 at no extra cost | Codex R2 | Model rerun: 4,247 | ✅ The fixed allocation is not optimal (+72) |
| S7 | Bet 5's non-cash variant: +141 alone | Codex R2 | `slide2_ideas_output.txt:27` | ✅ It is a tested-positive idea shown under a "deprioritise" headline |
| S8 | Codex R1: zero cost escalation at 2–4× scale; stretch implies ≤₹57 per extra attendee | Claude R2 | Codex conceded | ✅ Codex R1's numbers were optimistic |
| S9 | Claude R1's Cup bounty: ₹100 per claimed attendee all-in, ₹200 if half would have come anyway; no college field to set floors | Codex R2 | Arithmetic | ✅ Claude R1's economics were optimistic |

## 🛠️ Merged recommendation (both sides agree on 1–4)

| # | Slide | Change | Why it gains marks | Effort |
|---|---|---|---|---|
| 1 | 2 & 3 | **Reframe Bet 3 as "gate-proof entry"**: dry run at T-7, offline-capable scanners, a manual verify desk, and a live rule (denials > 1% in 15 minutes open the desk). Keep pay-per-check-in only as an optional split. Evidence: S1–S2 | Fixes a premise the data contradicts; the only no-show loss with a visible cause. Ideas +1–2, experimentation +1 | M: bet name, reason, confidence and EV in `model/slide2_ideas.py`, app bets and seeded tasks, golden tests |
| 2 | 2 | **Give Bet 1 a hook: the Attendance Cup.** Partner-college clubs compete on verified arrivals per 100 students; the winner opens the main stage; captains still sell group tickets. Same model override (College ceiling ×1.5), so the numbers don't move | Both independent sides found this mechanic. Creativity +2–3/20 | S: labels and text |
| 3 | 1 | **Separate the plan from the money.** "₹3L planning case 2,719; 4,175 if ₹6L is secured, released in tranches when gates pass." Name the Paid overflow (S4) and hold it unless Bet 2's ₹78 rule holds | Pre-empts the obvious "it's just more budget" attack. Ambition +1 | S: text, numbers already modelled |
| 4 | 2 | **Cap Bet 2 at its real audience (S5)**: retargeting spend limited to the eligible pool; any unused overflow is held, not spent. Optionally move ₹21.7k to Ambassadors (S6, +72) | Removes a contradiction a reviewer could find. Prioritisation +1 | M: model ceiling for Paid, re-run all three slides' numbers, app assumptions |
| 5 | 2 | **Bet 5: lead with the non-cash Show-Up League** (squads earn programme rewards), uncounted until tested; the cash version stays rejected (S7) | Turns a rejection into a creative, tested idea | S |
| 6 | 3 | **Sharper causal tests** (Codex): randomisation units and incremental outcomes per assigned person for retargeting and the League; the 93% ambassador gate called a guardrail, not proof | Experimentation +1 | S–M |

**Changes 1, 2, 3 and 5 are text and labels and keep every attendee total.** Change 4 (and the +72) moves the model numbers, so slides, README, app projections and tests all change.

## ⚖️ Judge

- **Apply:**
- **Decided on:**

---

## 🔬 Model revision (judge: "apply all six"), model only, not yet in the slides or app

Parameters were fixed before any total was computed. Files: `model/slide1_model.py`, `slide2_ideas.py`, `slide3_triggers.py` and their `*_output.txt`.

### Assumptions, before → after

| Item | Before | After |
|---|---|---|
| Allocation | Ambassadors ₹1.60L, Paid ₹50k | Ambassadors ₹1.82L, Paid ₹28k (its floor) [A]; the only single move that raised the base (searched Paid → every channel) |
| Bet 1 | Club Captains: College ceiling ×1.5, no cost | **Attendance Cup**: same ceiling ×1.5, plus ₹15k leaderboard, trophy and Day-2 stage slot [A]. Scored on Day-1 verified arrivals, so the winner is known before Day 2 |
| Bet 2 | Paid cost per identified person ×0.8 [A], no audience limit | Paid's money first re-engages identified, unregistered, not-opted-out leads: 540/700 of them in 2025 [D]; 70% reachable [A]; 20% register vs a holdout [A]; ₹40 per person reached [A]; 89% confirm, 77% show [D]. Adds registrations only (they are already counted as identified) and is capped at the pool |
| Bet 3 | Pay per check-in: Ambassadors' show rate +7pp [A] | **Gate-proof entry**: 60 of 2,500 confirmed (2.4%) were never admitted, cause unknown [D]; half recovered [A] for ₹20k [A]; its own term, not capped by the 92% show cap. Ambassadors' observed 390/480 stays the baseline. Pay per check-in is now an optional, uncounted split |
| Bet 4 | +10pp show for Paid and Creators, ₹10k | Unchanged |
| Bet 5 | Cash Squad Referral, rejected | **Show-Up League** (non-cash): friend squads from referrals unlock Day-2 perks when all four check in; referral rate 0.25 [A] at 1.1× cost [A]; modelled only, not counted |
| Costs | One scalar, so a second bet's cost overwrote the first | Added per bet |

### Numbers, before → after

| | Before | After |
|---|---|---|
| Downside / base / stretch | 3,344 / 4,175 / 4,733 | **3,360 / 4,247 / 4,481** |
| Downside + bets | 3,585 | 3,342 |
| ₹3L approved budget (base) | 2,719 | 2,754 (+ bets: 2,637) |
| ₹2.74L actual 2025 spend (base) | not shown | 2,573 (+ bets: 2,463) |
| ₹ per attendee, base / stretch | ₹144 / ₹127 | ₹141 / ₹134 |

| Bet (base case) | Alone, before → after | In-plan, before → after | Conf | EV after |
|---|---|---|---|---|
| 1 Cup | +297 → **+242** | +205 → **+148** | 0.7 | 103 |
| 2 Retargeting | +147 → **+24** | +109 → **−19** | 0.4 | −8 |
| 3 Gate-proof entry | +98 (pay per check-in) → **+10** | +98 → **−29** | 0.4 | −12 |
| 4 Commit-to-come | +90 → **+79** | +62 → **−4** | 0.4 | −2 |
| 5 League (not counted) | +94 (cash, rejected) → **+142** non-cash | −27 → **+60** | 0.4 | 24 |

**Why bets 2–4 turned slightly negative:** each rupee they use would otherwise buy Paid Social cold prospecting, which at the plan's low Paid spend costs about ₹184 per attendee (the e = 0.25 curve). The gate (₹345 per recovered attendee at 50% recovery) and retargeting (about ₹292) are dearer. Their old positive values came from the ×0.8 cost saving and the +7pp, which no data supported.

**Bet 3 sensitivity:** recovering 25% / 50% / 75% gives −21 / +10 / +41 alone. If the failures are really Ambassador-specific (60/480 = 12.5%), half-recovery is worth about +96 before its ₹20k cost.

---

## ✅ Final revision (after Codex's correction pass): model, app, slides, README, tasks and tests in sync, not deployed

**Correction pass:**
- **Retargeting is solved by bisection.** It always converges; the old fixed-point loop could stall or stop on a stale value.
- **The budget is conserved in every run:** spend + fixed costs − over-budget = budget. Combinations that overspend report `over_budget` instead of crashing.
- **Inputs are bounded.** The app refuses out-of-range retargeting, gate or cost values with a 400.
- **Tests:** all 32 combinations × 5 settings run in `growth-center/tests/test_bets.py`.

**Choosing the funded plan from all 32 combinations at full scale** (base / downside / ₹3L):

| Combination | Base | Downside | ₹3L |
|---|---|---|---|
| None | 4,247 | 3,360 | 2,754 |
| Cup | 4,489 | 3,327 | 2,693 |
| Commit-to-come | 4,325 | 3,414 | 2,746 |
| **Cup + Commit-to-come** | **4,518** | **3,372** | 2,664 |
| Previous four (Cup, retargeting, gate, commit) | 4,481 | 3,342 | 2,637 |
| Cup + Commit + League | 4,610 | 3,325 | 2,744 |

Cup + Commit-to-come gives the most attendees among plans that don't lower the downside and that rest on observed patterns. The League scores higher on base but lowers the downside, and its effect is modelled only, so it becomes a pilot.

**Roles:**

| # | Idea | Role | In plan base / downside | Cost |
|---|---|---|---|---|
| 1 | Attendance Cup | Roll out (counted) | +185 / −46 | ₹15k |
| 2 | Commit-to-come | Roll out (counted) | +22 / +38 | ₹10k |
| 3 | Show-Up League | Pilot: cost counted, benefit not | +76 / −127 if scaled | ₹5k |
| 4 | Paid retargeting | Pilot: cost counted, benefit not | −12 / 0 if scaled; scale only below ₹198 per extra attendee | ₹5k |
| 5 | Gate-proof entry | Operations requirement, not credited | +63 / +48 if half recovered | Operations budget |

**Headline, before → after:**

| | Before the debate | After |
|---|---|---|
| Base / stretch / downside | 4,175 / 4,733 / 3,344 | **4,247 / 4,479 / 3,360** |
| Downside + plan | 3,585 | 3,341 |
| ₹3L / ₹2.74L | 2,719 / not shown | 2,754 / 2,573 |
| Bets | 4 counted on assumed effects (×0.8 cost, +7pp) | 2 rolled out, 2 pilots, 1 operations requirement; every cost explicit |
| Paid "stop" line | ₹78 / ₹97 | ₹82 / ₹97 (the plan's own cold-prospecting cost) |

## 🔧 Codex's final check: three bounded fixes

1. **Gate recovery is bounded** by confirmed people not already counted as attending. At 100% failure and 100% recovery, attendees reach the 4,940 confirmed, never the 5,447 registrations (before the fix: 8,928). The app refuses any combination with more attendees than registrations. Regression test in `tests/test_bets.py`.
2. **This year's forecast includes the 50/50 Commit-to-come holdout.** The stretch is **4,451**; 4,479 is the full-rollout counterfactual, shown separately in the app. Commit-to-come is worth −6 this year and +6 in the downside: a test at scale whose result decides 2027.
3. **Retargeting's pre-event gate uses incremental registrations** per person reached against a holdout: scale at ≥ 27%, stop below 20%. The ≈ ₹213 per attendee it implies is labelled a projection.

Also: gate operations cost ₹20k [A], funded from the venue operations budget, outside the ₹6L marketing budget. Pace wording is now "registrations × registration-to-attendance rate". Saved plans in existing workspaces still compute (4,175 / 4,733), tested.

| | Previous revision | Now |
|---|---|---|
| Stretch | 4,479 | **4,451** (full rollout 4,479) |
| Downside + plan | 3,341 | 3,308 |
| In-plan base, ideas 1–5 | +185, +22, +76, −12, +63 | +207, −6, +89, −6, +63 |
| Paid's next-rupee red line | ₹264 | ₹285 |
