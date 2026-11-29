> **Revised after the strategy debate ([debate/ARENA-3.md](../debate/ARENA-3.md)).** The ideas, costs and numbers changed: base 4,247, stretch 4,451 (Attendance Cup rolled out, Commit-to-come as a 50/50 test, League and retargeting as ₹5k pilots, gate-proof entry as an operational requirement), downside 3,360. The current figures are in `slide1_model_output.txt`, `slide2_ideas_output.txt` and `slide3_triggers_output.txt` and in the README; where this page's older figures differ, those files win.

# Slide 3: How will we know what's working?

> Source of truth: [slide3_triggers.py](slide3_triggers.py) → [slide3_triggers_output.txt](slide3_triggers_output.txt). The pace and cost lines are computed from the 2025 data and the Slide 1/2 model. Gates tagged **[A]** are our choices.
> Tags: **[D]** dataset · **[A]** assumption. "Weeks to go" = weeks before festival day.
> **Part 1** goes on the slide. **Part 2** is the backup, which moves to the README.

---

## PART 1: Slide content

### Attendance only exists on festival day, so every decision runs on signals that arrive earlier
- **Are we on track?** Read from **expected attendees to date**: registrations × each channel's registration-to-attendance rate. It separates the stretch from the downside from **8 weeks to go** (before that the gap is 37 attendees, which is too small to read).
- **Where does the next rupee go?** Read from each channel's **cost index**: cumulative ₹ per registration ÷ 2025's at the same campaign week. Channels start expensive (College: ₹197 in week 2, ₹69 by the end), so we always compare week for week.
- **No rule fires on fewer than 30 registrations, or on a single week's read** [A].

| Idea | Critical variable · biggest risk | Early signal (from when) | 🟢 Scale | 🟡 Change | 🔴 Stop |
|---|---|---|---|---|---|
| **Whole plan** | Which scenario we're in | Expected attendees to date vs 2025's timing (from 8 weeks to go) | ≥ stretch line (855 at 8 weeks, 1,768 at 6, 2,390 at 4) → book 4 entry lanes and ≥ 3,300 per day | Between the lines → move money to 🟢 channels | ≤ downside line (648 / 1,339 / 1,810) → reset the target to ~3,600, stop the Paid spill, size the venue for ~2,500 per day |
| **0 Reallocation** | Cost escalation as warm channels scale: **−1,148**, the biggest swing | Channel cost index, weeks 2–4 | ≤ plan index (College 1.59, Ambassadors 1.40) and room under the ceiling → add budget | Between → change the offer or creative, hold budget | An expected attendee here costs ≥ the next rupee in Paid Social (College index 3.12, Ambassadors 2.54) → move the money |
| **1 Club Captains** | How many colleges sign (−522 if ceilings are ⅔ of the placeholder). Worth 0 in the downside | 5-college pilot: colleges whose captain lists ≥ 30 names [A] (2 weeks) | ≥ 4 of 5 → sign 25 more colleges | 3 of 5 → change the group offer, pilot 5 more for 2 weeks | ≤ 2 of 5 → keep College at the base ceiling; its extra ₹66k goes back to the fill |
| **2 Paid retargeting** | Retargeting cost (−109). The pool is small: only 275 identified people left registration unfinished | Cost per identified person vs a 10% holdout (weekly, from week 2) | ≤ ₹78 → keep the extra budget there | ₹78–97 → narrow the audience | ≥ ₹97, no better than 2025's broad targeting → cut Paid to its ₹50k floor |
| **3 Pay per check-in** | Ambassadors recruiting fewer people: the break-even is 7.2% fewer, too small to detect in time | Registrations per ambassador, new pay arm ÷ old (at 6 weeks to go, when a 15% gap is detectable) | ≥ 93% (above the 7.2% break-even) → roll out to every ambassador as hybrid pay (the flat fee stays). Check-in pay covers everyone they registered | 85–93% → keep the split 2 more weeks (detects 13% at 4 weeks to go); roll out only if it reaches 93% | ≤ 85% [A] → back to the old pay |
| **4 Commit-to-come** | Show-rate lift for cold registrants (−195 with Bet 3). The result only shows on the day | Reconfirm rate 3 days out (proxy); show rate on the day, in an 80/20 A/B of everyone originally confirmed | Observed lift ≥ +7.9pp → keep for 2027 | 0 to +7.9pp → inconclusive; rerun next year 50/50 | No lift → drop the ₹10k SMS |
| **5 Squad Referral (non-cash)** | Referral rate (−84 at 0.12). A reward can raise cost without raising the rate | Referred people per registrant vs 2025's 0.17 (A/B from launch, read at 8 weeks to go) | ≥ 0.25 [A] at ≤ 1.1× cost → scale (+141) | 0.17–0.25 → keep, no extra budget | ≤ 0.17 → stop |

**Guardrails on every channel:** opt-outs per identified person above 2025's level (Paid 12.2%, warm channels 3–4%) pause that creative, whatever its cost. **Creators' ₹30k** moves to the fill at week 4 unless the cost index is ≤ 0.75 [A], a clear margin below its 0.87 break-even with Paid. **Waitlist:** overbook to the expected show rate rather than leave seats empty (2025: 88 waitlisted, none admitted).

### How the Growth Center turns this into decisions
- **Dashboard:** a pace chart against the stretch and downside lines; one tile per channel coloured 🟢🟡🔴 by its cost index, showing n and whether the read held for two weeks; a test panel per bet showing each arm and the gap it can detect; guardrails. It calls the same functions as this slide.
- **AI assistant:** answers "Are we on track?" or "Which channel should we cut?" with the numbers and the rule that fired. It says **"not enough data yet"** below 30 registrations, or before 8 weeks to go. It drafts the task, for example "Move ₹20k from Creators to Paid retargeting · owner Arjun · due Friday", and creates it only after you confirm.
- **Every Monday:** read the signals, make the decision, and the task lands with the channel's owner.

---

## PART 2: Backup (README)

### Critical variables: one-at-a-time swing on the stretch plan (4,733)
| Variable | Change | Attendees | How we learn it early |
|---|---|---|---|
| Cost escalation e | 0.25 → 0.50 | **−1,148** | Channel cost index in weeks 2–4. Downside-world indices: College 2.54, Ambassadors 1.95 |
| Budget | −20% (₹4.8L) | −698 | A decision, not a signal |
| Warm-channel ceilings | every ceiling × ⅔ | −522 | Units signed (colleges, ambassadors) × people per unit replace the placeholder |
| Show lifts from Bets 3 + 4 | zero | −195 | Only on festival day (Bet 4 A/B) |
| Paid retargeting saving | zero | −109 | Cost per identified person, weekly |
| Referral rate | 0.17 → 0.12 | −84 | Referred people per registrant, weekly |
| Warm-channel ceilings | every ceiling × 4⁄3 | +74 | Little upside: past the ceilings, money buys Paid attendees |

### Pace lines: expected campaign attendees needed (2025 timing × target, before walk-ins)
| Weeks to go | 2025 share of registrations in | Downside + bets (3,366) | Stretch (4,440) | Gap |
|---|---|---|---|---|
| 10 | 3% | 115 | 152 | 37 (too small to read) |
| 8 | 19% | 648 | 855 | 208 |
| 6 | 40% | 1,339 | 1,768 | 429 |
| 4 | 54% | 1,810 | 2,390 | 580 |
| 2 | 78% | 2,633 | 3,476 | 843 |
| 1 | 90% | 3,031 | 4,001 | 971 |

- **We track expected attendees, not registrations,** because base and stretch differ by 6% in registrations but 13% in attendees: Bets 3 and 4 move the show rate, not the count.
- **There's no base line:** the bets run either way, so base vs stretch is read from the bet gates.
- **Downside + bets** is the downside case with Bets 1–4 still running (3,585 including walk-ins).
- **2025 had no pace check:** its goal was 3,200 registrations and it ended at 2,800 (88%) [D].
- [A] The 2026 campaign follows 2025's timing. If it starts earlier, the lines shift left.

### Channel cost bands (stretch plan)
- **Index** = cumulative ₹ per registration ÷ 2025's at the same campaign week.
- 🟢 is at or below the plan index.
- 🔴 is at or above the index where a registration buys an expected attendee no cheaper than the **next rupee in Paid Social: ₹251**. That's Paid's average of ₹189 ÷ (1 − e), since cost rises with spend^e.
- 🟡 is in between.

| Channel | 2025 ₹/reg | Plan ₹/reg | 🟢 ≤ | 🔴 ≥ | Reg → attended | Week 2: 2025 ₹ (n) → 🟢 / 🔴 limit | Week 4: 2025 ₹ (n) → 🟢 / 🔴 limit |
|---|---|---|---|---|---|---|---|
| Organic Search (capped) | 56 | 64 | 1.14 | 3.50 | 78% | 73 (48) → 83 / 255 | 60 (94) → 68 / 209 |
| Student Referrals (capped) | 54 | 65 | 1.20 | 3.64 | 79% | 139 (35) → 167 / 507 | 121 (89) → 145 / 439 |
| Community Groups (capped) | 80 | 101 | 1.26 | 2.59 | 82% | 136 (47) → 172 / 353 | 96 (92) → 121 / 248 |
| College Partnerships | 69 | 110 | 1.59 | 3.12 | 86% | 197 (40) → 314 / 615 | 92 (86) → 146 / 286 |
| Campus Ambassadors | 81 | 113 | 1.40 | 2.54 | 81% | 118 (91) → 165 / 300 | 92 (186) → 129 / 235 |
| Creator Partners | 169 | 142 | 0.84 | 0.87 | 58% | 201 (76) → 169 / 174 | 230 (146) → 194 / 200 |
| Paid Social (the fill) | 137 | 110 | 0.81 | — | 59% | Rule: cost per identified person ≤ ₹78 (2025: ₹97) | |

- **The ₹251 is live.** It assumes Bets 2 and 4 work (−20% cost, +10pp show). The dashboard recomputes it every week from Paid's actual cost per identified person and show rate, and the 🔴 lines move with it.
- **"Scale" on a capped channel means adding units** (colleges, groups), not money, because the money has nowhere to go.
- **Red decides reallocation; pace decides the scenario.** Even in the downside world, College (2.54) and Ambassadors (1.95) stay 🟡, because their registrations still beat the next rupee in Paid. A bad year shows up in the pace line first.
- **Early reads are noisy.** Week-2 cells sat on 35–91 registrations in 2025, and College's curve bounced 197 → 92 → 137. Hence the 30-registration minimum and the two-reads rule.
- **Creators' bands (0.84 vs 0.87) are closer than the noise** at ~146 registrations. So we pre-commit to keeping them only at ≤ 0.75 (week 4: ≤ ₹173 per registration vs 2025's ₹230). Getting it wrong costs at most ₹30k.

### Can each test see its result in time?
| Bet | Test | What it can detect | Consequence |
|---|---|---|---|
| 1 Club Captains | 5-college pilot, gate at ≥ 30 names per college (the model's assumption) | Sign-ups within 2 weeks. Registrations would come too late: only 3% of registrations are in by 10 weeks to go, and all of College had 40 by its week 2 | The gate uses sign-ups, and the College cost index takes over from week 4 |
| 2 Paid retargeting | 10% holdout | Paid had 222 registrations by week 2 and 467 by week 4 in 2025, the most of any channel | Readable from week 2. The holdout is small, so the effect is confirmed by week 4 |
| 3 Pay per check-in | 50/50 split of ambassadors | Smallest detectable recruiting drop: 21% at 8 weeks to go, **15% at 6**, 13% at 4, 10% at the end. Ignoring clustering by ambassador, so the true gap is larger | The 7.2% break-even **can't be seen before the event**. So one stop line (85%) and a hybrid-pay roll-out cap the risk |
| 4 Commit-to-come | 80/20 A/B on Paid + Creator confirmed registrants, measured on everyone originally confirmed | 919 confirmed, control show 59%. Keep if the **observed** lift is ≥ 7.9pp. A true +10pp lift is caught 69% of the time | The 20% control costs ~20 attendees vs the stretch's 4,733 (inside the 4,700 headline). A 50/50 split would catch +10pp 87% of the time but cost 49 |
| 5 Non-cash referral | A/B at registration | Referred people per registrant vs 0.17 (2025) | 🟢 ≥ 0.25 at ≤ 1.1× cost (+141); 🔴 ≤ 0.17 |

**We don't cancel the seats of people who don't reconfirm.** It would break the Bet 4 measurement, and the 2025 email data shows quiet registrants still come: non-openers attended at 77%.

### Guardrails, 2025 by channel [D]
| Channel | Opt-outs per identified person | Cancellations per registrant |
|---|---|---|
| Paid Social | 12.2% | 8.8% |
| Creator Partners | 8.8% | 10.3% |
| Community Groups | 4.0% | 5.5% |
| Organic Search | 3.8% | 6.8% |
| Student Referrals | 3.4% | 5.1% |
| College Partnerships | 3.2% | 4.0% |
| Campus Ambassadors | 3.0% | 4.4% |

### Owners (2025 campaign owners [D], used as task assignees in the Growth Center)
- **Meera Iyer:** College Partnerships, Campus Ambassadors
- **Arjun Verma:** Paid Social, Organic Search
- **Nisha Rao:** Creator Partners, Community Groups
- **Dev Malhotra:** Student Referrals

### Limits we know about
- The pace lines use one timing curve for all channels [A]. A channel mix that registers later than 2025's would look behind when it isn't.
- The cost index compares cumulative averages, while moving money is a decision at the margin [A].
- Part 2 has to remove `slide1_model.py`'s hardcoded 2025 totals check and festival dates before the thresholds can recompute on changed data.
