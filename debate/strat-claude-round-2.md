# Round 2: Claude

Rechecks: `strat_work/f.py`, same dedupe and latest-version rules as Round 1.

## 1. Attack on the current slides

**A. Most of the headline comes from the budget, not the strategy.**
- At 2025's ₹3L the base is 2,719 (`slide1_model_output.txt`, budget sweep).
- At ₹6L it is 4,175. So 1,456 of the base's 2,125-attendee gain comes from doubling money that is assumed to be "sponsor-funded" (`slide1_model.py:67`, `slides.html:45`).
- The four bets add only 557. The stretch is just +13% over base, which is weak "stretch potential" for the ambition row.

**B. The ₹6L hides a contradiction.**
- The base spends **₹1,77,955 on Paid Social for 553 attendees at ₹322 each**. That is more than 2025's ₹93k (output, BASE table) and comes from a ₹1.28L spill (`slide1_model.py:72`).
- Slide 1 lists cold paid as "fill only · ceiling none" and calls it the costliest channel. Yet the sixth lakh is bought at ₹271 per extra attendee (`slides.html:70-74`).
- So the budget is set where the marginal rupee costs about as much as the worst channel (₹274).

**C. Bet 3's premise is mostly a gate failure, not ambassador motivation.**
- `slides.html:104` justifies "pay ambassadors per check-in" because "19% of ambassadors' confirmed registrants didn't come" (90/480).
- **All 60 confirmed registrants who reached the gate and were never admitted are Campus Ambassadors (C01)** [D, see §3].
- So 60 of the 90 Ambassador no-shows were scanner failures. The no-show rate left once the gate is fixed is 30/480 = 6%.
- The modelled +7pp (`slide2_ideas.py:27`) is real, but the lever is the gate, not pay, and the pay-split test cannot detect it.

**D. The bets are mostly optimisations.**
- Bets 2–4 (retargeting, pay scheme, SMS reconfirm) tune existing channels.
- Bet 5 is uncounted. Its negative result comes from the model construction: the referral ceiling is fixed at 0.17 per registrant (`slide1_model.py:80`), so the model cannot reward growing the cheapest channel (₹69).
- No bet would be remembered as creative. "Club Captains: buy group tickets" is the nearest, and it has no hook.

**E. Missing:** gate operations (the only show-rate loss with a known cause) and an event-side hook; both other strategies independently chose an inter-college attendance competition (Codex's League, my Cup).

## 2. Attack on Codex Round 1

1. **Zero cost escalation at 2–4× scale.** Codex's budgets are exactly 2025 cost per identified person × volume:
   - ₹124k ÷ 2,000 = ₹62, the same as College's 2025 31,000/500.
   - ₹97k ÷ 1,600 = ₹60.6, the same as the peer pool's ₹60.40.
   - College goes to **4×** its 2025 identified people (2,000 vs 500) with no cost rise; escalation is the biggest swing in the slides' model (−1,148, `slide3_triggers_output.txt`).
2. **The stretch implies increasing returns.**
   - It goes from 2,989 at ₹3.0L to 4,040 at ₹3.6L: +1,051 attendees for ₹60k, of which ₹30k is new spend and the rest is reserve.
   - That is **≤₹57 per extra attendee**, below every 2025 channel's average (cheapest: Referrals ₹69).
   - Most of it is removing its own 10% haircut, which no money buys.
3. **Pools are both tiny and over-converted.**
   - 13,000 total contacts (24×250, 40×100, 12×250) in a city of roughly 5 lakh students.
   - Then 33–40% of contacts become identified interest (2,000/6,000; 1,600/4,000), with no basis in the data.
4. **The 6-week campaign doubles the historical pace.**
   - 2025 got **1,686 external registrations in its final 6 weeks** [D: Registrations].
   - Codex's base needs 3,460 in 6 weeks: 2.05× that pace, undefended.
5. **The −515 is a corner solution.**
   - Paid and creators go to ₹0 while ₹29k idles in contingency.
   - Meanwhile **540 warm leads** sit unregistered and not opted out (700 unregistered minus 160 opt-outs) [D: People, Interest and Engagement].
   - Non-incremental paid means the loss is overstated; incremental paid means a retargeting floor keeps the cheapest part. Untested ₹0 is the worst choice.
6. **ICE throws away its own numbers.**
   - It re-scores its own point estimates as 1–5 and ignores cost.
   - The arrival plan (+50) outranks the matchmaker (+120) on "ease" alone.
7. **It misses the gate leak** inside its own "D575 absent" figure.

## 3. Defend or concede on my Round 1

**The 60-person claim holds, and it got stronger.** Exact query result (deduped Check-ins, persons never in the admitted+verified set):

| result | rows | persons | also admitted | never admitted | status of never | when | campaign |
|---|---|---|---|---|---|---|---|
| denied | 50 | 50 | 20 | **30** | confirmed 30 | 12 Apr 10:00 | C01 30 |
| pending | 30 | 30 | 0 | **30** | confirmed 30 | 13 Apr 16:00 | C01 30 |

All 60 are external, confirmed and Campus Ambassadors. Caveat: "denied" may be legitimate; the data gives no reason, so my 45-recovered (75%) is an A for the T-7 dry run to test.

**What I concede:**
- The slides' model (diminishing returns, ceilings, downside case, leave-one-out, sourced sizing, power checks in `slide3_triggers_output.txt`) is more rigorous than my hand-set increments and arbitrary 10% overlap.
- My Squad Passes implied 0.17 + 0.115 = 0.28 referred per registrant, above the slides' stretch 0.25. Optimistic; its #1 rank does not survive.

**What I defend:** a same-budget headline, the Cup as the creative bet, and gate operations as a ranked bet.

## 4. Recommendation for the submission (5 items)

The same-budget line (2,719 at ₹3L) is already on `slides.html:44`, so no change is needed there.

| # | Slide | Action | Change | Rubric gain | Evidence |
|---|---|---|---|---|---|
| 1 | 2 | **SWAP** Bet 1's framing | "Club Captains" becomes the **Attendance Cup**: colleges ranked on verified check-ins per 100 students, the winner opens the main stage, captains' clubs paid per verified attendee. Same override (College ceiling ×1.5), so the numbers are unchanged. | Ideas +2–3 of 20 | Both independent strategies chose this mechanic; College has the best show rate, 92% |
| 2 | 2 | **SWAP** Bet 3's mechanism | "Pay per check-in" becomes **gate-proof entry**: offline scanners, a manual-verify desk, a T-7 dry run, with pay-per-check-in kept as an option. Same override (+0.07 on Ambassadors). Raise confidence 0.4→0.7, since it is an observed mechanical loss; EV 39→69, ranking above Bet 2. | Ideas +1–2; credibility | 60/60 lost at the gate are C01; 60/480 = 12.5pp, more than the modelled 7pp |
| 3 | 3 | **SWAP** Bet 3's row | Signal: T-7 dry run ≥4 scans/min/lane with <1% false denials on valid QRs. Live rule: denials over 1% in any 15-minute window open the manual desk. Stop the pay split if recruiting is ≤85% (already there). | Experimentation +1–2 of 15 | The 2025 failures were one-hour bursts: 10:00 on Day 1 and 16:00 on Day 2 |
| 4 | 1 | **ADD** one line under the budget table | "₹1.28L of the base is Paid overflow at ₹322/attendee. It is released only while Bet 2's stop rule holds (≤₹78 per identified person); otherwise it is held." | Ambition +1 (pre-empts the obvious attack) | Output BASE table; `slide1_model.py:72` |
| 5 | 2 | **KEEP** | Bet 5 stays deprioritised and the reject list stays. Add 4 words: "ceiling is a 0.17/registrant assumption". | Honesty (5% row) | `slide1_model.py:80` |

All five reuse existing model overrides or add text only, so attendee totals do not move. Swaps 1–3 need label and confidence edits in `slide2_ideas.py`, `slides.html` and the app, plus a golden-test rerun for the EV change.

## 5. Verdict

| Row (weight) | Current slides | Codex R1 | Claude R1 |
|---|---|---|---|
| Ambition (20) | 15 | 11 | 13 |
| Ideas/prioritisation (20) | 13 | 12 | 15 |
| Experimentation (15) | 13 | 11 | 11 |
| **Total (55)** | **41** | **34** | **39** |

**Verdict: the current slides score highest (41/55), ahead of Claude R1 (39) and Codex R1 (34). With swaps 1–3 (the Cup and the gate fix), they would rise to about 45.**
