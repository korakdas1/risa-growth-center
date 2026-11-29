> **Revised after the strategy debate ([debate/ARENA-3.md](../debate/ARENA-3.md)).** The ideas, costs and numbers changed: base 4,247, stretch 4,451 (Attendance Cup rolled out, Commit-to-come as a 50/50 test, League and retargeting as ₹5k pilots, gate-proof entry as an operational requirement), downside 3,360. The current figures are in `slide1_model_output.txt`, `slide2_ideas_output.txt` and `slide3_triggers_output.txt` and in the README; where this page's older figures differ, those files win.

# Slide 2: Where will we place our bets?

> Source of truth: [slide2_ideas.py](slide2_ideas.py) → [slide2_ideas_output.txt](slide2_ideas_output.txt). Each bet is a change to the Slide 1 **base** plan (4,175) and **carries its own cost**. The script asserts that base + the four counted bets = the Slide 1 stretch (4,733).
> Tags: **[D]** dataset · **[A]** assumption. T = festival day.
> **Part 1** goes on the slide. **Part 2** is the backup, which moves to the README.

---

## PART 1: Slide content

### Bet zero, before any idea: reallocate
**At 2025's own ₹3L budget, moving money from Paid Social and Creators to warm channels gives 2,719 attendees vs 2,050 (+33%)** [D-based model]. Every bet below comes on top of this.

### Framework: confidence-weighted value inside the plan
- **In-plan value:** the attendees a bet adds *given the other bets*. We remove it from the full plan and see what's lost.
- **EV = in-plan value × confidence.** Confidence is 0.7 if the bet scales a pattern seen in 2025, and 0.4 if it's a new mechanism.
- **Robustness:** we re-run every bet under the downside case.

| Rank | Bet | Why it could work [D] | +Attendees in plan (base / downside) | EV | Budget · effort · timeline | Test → KPI (read before the festival) |
|---|---|---|---|---|---|---|
| **1** | **Club Captains**: partner-college clubs buy group tickets | College channel shows 92% at ₹81 per attendee, and it hits its ceiling in the base case | **+205 / 0** | **143** | ₹2.0L College budget · 6 people-weeks · from T-12 | Pilot 5 colleges → **≥ 4 of 5 sign a captain who lists ≥ 30 names** within 2 weeks; then College ₹ per registration vs 2025 at the same campaign week |
| **2** | **Paid Social, retargeting only**, with a stop rule | 51% of opt-outs came from Paid Social, which has a 59% show rate | **+109 / +106** | 44 | ₹96k (34% → 16% of budget) · 1 people-week · from T-10 | 10% holdout → **cost per identified person ≤ ₹78** (2025: ₹97) |
| **3** | **Pay ambassadors per check-in** | 19% of ambassadors' confirmed registrants didn't come | **+98 / +70** | 39 | Same ₹1.6L · 1 people-week · at onboarding, T-12 | Randomised split by pay scheme → **registrations per ambassador, new pay arm vs old**: stop if ≤ 85% of the control arm; show rate on the day |
| 4 | **Commit-to-come**: plus-one sign-up + "tap to confirm" 3 days before | 40% of confirmed Paid / Creator registrants didn't come. Openers of reminder emails attended no more often than non-openers (0pp; observational) | +62 / +75 | 25 | ₹10k SMS · 2 people-weeks · 80/20 A/B from T-8 | Reconfirm rate (an untested proxy); show rate on the day: keep if the lift is ≥ +7.9pp |
| 5 | **Squad Referral**: double-sided reward | Referrals are the cheapest channel (₹69, 86% show) | **−27 / −77** with a cash reward | −19 | ₹80k referral budget · 2 people-weeks | **Test only a non-cash reward** (cost ≤ 1.1× 2025: +141 alone). Not counted in the stretch |
| | **Bets 1–4 together** | Run as one plan: the in-plan column sums to 474, alone to 632 | **+557 → 4,733** | | **₹6.0L total** | |

### The bets
- **Double down on #1, but behind a gate.** It's the biggest bet, but it's worth 0 in the downside case and its size depends on the placeholder college ceiling. We scale it only if at least 4 of the 5 pilot colleges sign a captain who lists 30+ names (Slide 3).
- **Do #2 and #3 by default.** They take one people-week each, need no new money, and hold up in the downside case. #3 has a risk: if per-check-in pay makes ambassadors recruit 13% fewer people, it turns **−80**. So it's a randomised split, and we stop it if recruiting drops.
- **Give #4 a small test.** Its result can't be seen until the festival.
- **Deprioritise #5 in its cash form.** A cash reward costs 30% more per referred person, and that money does better elsewhere (−27). Only a non-cash version is worth testing.

### What we reject
| Idea | Decision | Evidence [D] |
|---|---|---|
| More creator spend | **Cut** ₹59k → ₹30k, as a test with a kill rule | ₹337 per attendee (the worst), 60% show, 43 opt-outs. Even at the cut, Creators only just beat the next rupee in Paid Social, so the ₹30k moves to the fill at week 4 unless its cost index is ≤ 0.75, a clear margin below the 0.87 break-even (Slide 3) |
| Reminder / nurture email campaigns | **Reject** as a way to raise attendance | Among people emailed, openers and non-openers both attended at 77% (n = 416 and 210) |
| Broad paid awareness | **Reject** | Paid Social had the most impressions (326k) and the worst show rate |
| On-ground walk-in drive | **Deprioritise** | At most about +100 (walk-ins were 6.1%), and it adds risk on the day |

---

## PART 2: Backup (README)

### Model results ([slide2_ideas_output.txt](slide2_ideas_output.txt))
| Bet | Alone vs base | In plan (base) | In plan (downside) | Notes |
|---|---|---|---|---|
| 1 Club Captains | +297 | +205 | 0 | College doesn't reach its ceiling in downside |
| 2 Paid retargeting | +147 | +109 | +106 | Alone, it still averages ₹257 per attendee; it gets cheaper only alongside Bet 1 |
| 3 Pay per check-in | +98 | +98 | +70 | Turns −80 if recruiting drops 13% |
| 4 Commit-to-come | +90 | +62 | +75 | Includes the ₹10k SMS cost |
| 5 Squad Referral (cash) | +94 | **−27** | **−77** | Not counted |
| **Counted bets 1–4** | sum +632 | **+557** (overlap 75) | +240 | |

### Sensitivity
| What changes | Result |
|---|---|
| Base college ceiling 2× / 3× / 4× of 2025 | Bet 1 alone: +317 / +297 / **+13**. If 2025's colleges already allow 4×, Bet 1 adds almost nothing, so the pilot decides. |
| Bet 5 (Squad Referral) cost per referred person 1.0× / 1.1× / 1.3× / 1.5× | +162 / +141 / +94 / +6 (alone). From 1.3×, the ₹80k budget is the limit. |
| Bet 3: pay per check-in raises cost per recruit 5% / 15% (≈5% / 13% fewer recruits) | +33 / −80. Break-even at 7.2% fewer recruits |
| Same ₹3L budget as 2025 | Base plan 2,719; with the counted bets 2,831 (2025: 2,050) |

### Budget (stretch plan, adds up to ₹6.0L)
| Budget line | ₹ | Bet |
|---|---|---|
| College Partnerships | 2,00,000 | 1 |
| Campus Ambassadors | 1,60,000 | 3 |
| Paid Social (₹50k planned + ₹46k the warm channels can't absorb) | 96,348 | 2 |
| Community Groups | 40,317 | maintain |
| Student Referrals (codes, no cash reward) | 39,296 | maintain; non-cash test |
| Creator Partners | 30,000 | cut |
| Organic Search | 24,039 | maintain |
| Commit-to-come SMS | 10,000 | 4 |

### What each bet changes in the model [A]
| Bet | Model change | Upper limit from 2025 [D] |
|---|---|---|
| 1 | College ceiling 1,500 → 2,250 identified people (~25 more colleges × 30). The ceiling is a placeholder | — |
| 2 | Paid Social cost per identified person −20% (retargeting landing-page visitors who didn't register) | 24,645 landing sessions (anonymous); only 275 identified people started registering without finishing |
| 3 | Ambassador show rate 81% → 88% | 90 confirmed no-shows |
| 4 | Paid Social / Creators show rate +10pp; ₹10k cost | 355 confirmed no-shows |
| 5 | Referred people per registrant 0.17 → 0.25; cost per person ×1.3 (cash) | 2025: 0.17 |

### Reading the triggers before the festival
Attendance only exists on festival day, so **channel triggers use ₹ per registration** (or cost per identified person), compared with **2025 at the same campaign week**. Bet gates use the earliest measure each test has (Slide 3). Channels start expensive: College was ₹197 per registration in week 2 and ₹69 by the end. Comparing early weeks against the campaign average would have stopped 2025's best channel.

| 2025 cumulative ₹ per registration [D] | Week 2 | Week 4 | Week 6 | Week 8 | Final |
|---|---|---|---|---|---|
| College Partnerships | 197 | 92 | 137 | 90 | 69 |
| Campus Ambassadors | 118 | 92 | 110 | 93 | 81 |
| Student Referrals | 139 | 121 | 77 | 53 | 54 |
| Organic Search | 73 | 60 | 56 | 66 | 56 |
| Community Groups | 136 | 96 | 83 | 80 | 80 |
| Paid Social | 108 | 113 | 124 | 124 | 137 |
| Creator Partners | 201 | 230 | 218 | 170 | 169 |

### Pre-event signals in 2025 (checked to see whether Bets 3 and 4 can be tested before the event)
- **Brochure download:** 82% vs 71% attended, but within each channel the gap ranges from −6 to +9pp, so it's mostly channel mix.
- **Days taken to confirm:** 78% vs 76%, no signal.
- **Email:** no effect.
- **Conclusion:** there's no strong pre-event predictor, so Bets 3 and 4 keep 0.4 confidence.

### Timeline (2025 registrations ran for about 11 weeks)
| Week | Bet 1 Club Captains | Bet 2 Paid retargeting | Bet 3 Pay per check-in | Bet 4 Commit-to-come | Bet 5 Referral (non-cash) |
|---|---|---|---|---|---|
| T-12 | Pilot 5 colleges | — | Onboard on the split pay scheme | — | — |
| T-11 | Pilot | — | Recruiting read, weekly | — | Live with registration (A/B) |
| T-10 | **Scale or stop** on the pilot gate (≥ 4 of 5 colleges) | On, with holdout | — | — | — |
| T-8 | Scale | Weekly cost check | — | A/B starts | Read: rate ≥ 0.25 at cost ≤ 1.1×? |
| T-6 | College cost index | — | **Roll out (hybrid) or stop**: new arm ≥ 93% of old (break-even)? 85–93%: 2 more weeks | — | — |
| T-3 days | — | — | — | "Tap to confirm" sent | — |
| T | Check-in by group | — | Pay out per check-in | Show rate read | — |
