🟥 **Codex, Round 2.** The current slides are the strongest foundation, but their mathematical precision exceeds the evidence for the acquisition mechanisms.

**1. Attack on the current strategy**

**The ambition is credible only conditionally.** A 4,175 base on ₹6L means 104% more attendees for 119% more spend than 2025. That is scale, not improved efficiency. The ₹6L rationale is circular: assumed channel ceilings determine the spending curve, then that curve justifies the budget. Sponsor funding remains unverified. Keep the ambition, but distinguish the ₹3L planning case from the conditional ₹6L case. [README.md:60](</media/korak/workspace/5. HACKATHON/RISA Labs/README.md:60>)

**The model does not establish the best allocation.** Re-running it, transferring ₹21,723 from Paid Social’s allocation to Ambassadors fills the latter’s remaining ceiling and raises base attendance from **4,175 to 4,247**, without extra money. “Warm capacity is binding” is therefore incomplete: the fixed allocation also constrains results. [slide1_model.py:69](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide1_model.py:69>)

**Bet 2 contains the largest strategic contradiction.** “Retargeting only” cannot automatically absorb unlimited overflow. The stretch projects ₹96,348 buying 1,232 identified people; the historical workbook supplies only **540 unregistered, non-opted-out identified leads**, including **115 eligible form-abandoners**. Future anonymous visitors could enlarge that audience, but unique addressable supply must be demonstrated. The model explicitly gives Paid Social no ceiling. [slide1_model.py:72](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide1_model.py:72>)

**The five bets are only partly differentiated.** Captains, ambassador incentives and squad rewards address different mechanisms, but remain variations on peer distribution; plus-one registration overlaps referrals. There is little programme-based reason to attend. Worse, Bet 5 rejects an assumed expensive cash variant while its non-cash alternative projects **+84 inside the full portfolio** at 1.1× referral cost. That deserves a real creative test, not a rejection headline. [slide2_ideas.py:19](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide2_ideas.py:19>)

Missing fundamentals are signed audience commitments, funded operating capacity and a gate-recovery procedure. “Four lanes needed” estimates demand; it does not establish available capacity. [calc.py:294](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/calc.py:294>)

**2. Attack on Claude’s Round 1**

I independently rechecked the workbook using `growth-center/.venv/bin/python`, `openpyxl`, stable-ID deduplication and person-level joins.

**The 60-person count is correct; the causal explanation is not established.** Of 50 verified denials on Day 1, 20 people were subsequently admitted and 30 never were. All 30 pending/unverified people on Day 2 lacked any verified admission. All 60 were confirmed before opening. However, there is no failure-reason field establishing scanner faults. “Recover 45” assumes 75% recoverability; it is not a data-derived operational opportunity. [Data: Check-ins × Registration History × People](</media/korak/workspace/5. HACKATHON/RISA Labs/dataset/Attendee Dataset.xlsx>)

**₹40 is a payout rate, not acquisition economics.** The Cup’s ₹28k bounty funds exactly 700 payable arrivals. Including ₹25k prizes and ₹17k kits gives **₹100 per claimed incremental attendee**. If half those paid arrivals would have attended anyway, it becomes **₹200**. Paying above last year’s college floor does not establish incrementality—and the workbook has no college field from which to calculate those floors.

**The other weak links matter:**

- Falling monthly referral cost per registration is real—₹177 → ₹46 → ₹15—but does not prove unsaturated supply. Spending and conversion timing can produce that pattern.
- Its 540-person retargeting pool does **not** include 275 eligible abandoners: 160 abandoners opted out, leaving 115.
- Squad arithmetic correctly yields approximately 350, but uses 3,570 confirmations from the final combined forecast to generate an allegedly additive contribution. The dependence needs reconciliation.
- Cup points, squads and Stage-for-a-Crowd share audiences; the 10% overlap haircut is arbitrary.
- Awarding a Day-1 opening slot using eventual verified attendance requires an earlier scoring cutoff.
- Low WhatsApp reply rates do not justify releasing confirmed seats without an explicit cancellation rule.

**3. Defence and concessions on my Round 1**

I defend starting from ₹3L, explicitly relinquishing the 515 paid/creator attendees, deduplicating acquisition cohorts and separating attendance rescue. The Show-Up League supplies a memorable acquisition proposition.

I concede that my 4,000 stretch on ₹3.6L inadequately prices saturation. Historical acquisition costs cannot justify several-fold expansion. My 20-network experiment lacks a power calculation, and arrival-plan completion cannot validate attendance lift. The current deck handles diminishing returns, interactions and test detectability better. Claude’s concrete programme partnerships and gate operations are stronger than my generic matchmaker.

**4. Six submission changes**

Expected rubric gains below are judgment estimates, not additive guarantees. Keep exactly three slides; mirror accepted changes in shared assumptions, bet definitions and seeded tasks before exporting.

1. **Slide 1 — KEEP ambition; ADD funding conditions.** Headline: **“Aim for 4,200 base / 4,700 stretch if ₹6L is secured; ₹3L planning case: 2,719.”** Release expansion funds after audience and cost gates. The existing budget ladder supports this directly. **Gain: ambition +1/20.** [slides.html:70](</media/korak/workspace/5. HACKATHON/RISA Labs/slides/slides.html:70>)

2. **Slide 1 — ADD an executable capacity gate.** Replace generic ceiling multiples with signed colleges × deduplicated reachable people; require venue capacity and tested entry throughput before expansion. Retain the app’s “unknown” capacity until confirmed. **Gain: ambition +1/20.**

3. **Slide 2 — SWAP Bet 5’s headline for “Non-cash Show-Up League.”** College squads compete for scarce programme-access rewards; retain cash as the rejected variant. Keep the challenger uncounted until tested. Show **+84 conditional in-plan**, not the +141 standalone figure. The app already seeds a non-cash referral experiment. **Gain: ideas +2/20.** [plan_tasks.py:36](</media/korak/workspace/5. HACKATHON/RISA Labs/growth-center/plan_tasks.py:36>)

4. **Slide 2 — SWAP Bet 2’s default rollout for a finite-audience pilot.** Verify unique eligible audience, exclude opt-outs and registrations, then set its spending ceiling. Hold unused funds pending evidence; recompute projections rather than automatically buying more retargeting. **Gain: prioritisation +1/20.**

5. **Slide 3 — SWAP proxy-only scale rules for comparative outcomes.** For retargeting and League, measure incremental registrations per assigned eligible person, then verified attendance. For ambassador pay, treat ≥93% recruitment as a provisional guardrail: it neither proves non-inferiority nor validates the assumed +7pp attendance lift. Specify randomisation units and detectable effects. **Gain: experimentation +1.5/15.** [slide3_triggers.py:108](</media/korak/workspace/5. HACKATHON/RISA Labs/model/slide3_triggers.py:108>)

6. **Slide 3 — ADD gate recovery to operating guardrails.** Dry-run offline/manual admission, reconcile failed scans and assign an incident owner. Credit no forecast recovery until demonstrated; preserve confirmed seats unless explicitly released. Evidence: the audited 60 unresolved admissions. **Gain: experimentation +0.5/15.**

| Strategy rubric row | Current slides | Codex R1 | Claude R1 |
|---|---:|---:|---:|
| Ambition and quantitative reasoning /20 | 15 | 14 | 12 |
| Ideas, prioritisation and trade-offs /20 | 13 | 15 | 16 |
| Experimentation and adaptability /15 | 12 | 10 | 9 |
| **Strategy subtotal /55** | **40** | **39** | **37** |

**Verdict: current slides win narrowly—40/55 versus Codex R1’s 39/55 and Claude R1’s 37/55; retain their analytical foundation and strengthen the creative proposition and causal tests.**