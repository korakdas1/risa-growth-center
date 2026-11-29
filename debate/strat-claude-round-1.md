# Challenge A: Attendee Growth, Chennai

Labels: **D** = data (sheet named), **S** = outside source, **A** = assumption, **P** = projection. No outside sources were fetched, so Chennai figures are A. Unmarked idea parameters, costs and thresholds are A; 2026 outcomes are P.
Method: dedupe by stable ID (Daily Marketing 483→481, Registration History 5,911→5,907, Check-ins 3,390→3,370); latest history version per registration_id; attendee = distinct external person with an admitted+verified check-in.

**Why Chennai (A):** a dense college belt (OMR, Tambaram, Poonamallee, Avadi) on suburban rail and metro, with a strong inter-college club and fest culture. My plan runs on exactly those.

---

## Slide 1: How high can you aim? Base 3,090, stretch 4,455 verified attendees (P)

That is 1.5× and 2.2× the 2025 actual of 2,050 [D: Check-ins]; the 2025 revised goal was 2,200 [D: Targets].

Funnel uses identified people; impressions (1,029,015) and summed reach (666,297) are events, not people [D: Daily Marketing].

| Stage | 2025 (D) | Rate (D) | Base (P) | Stretch (P) |
|---|---|---|---|---|
| Identified external campaign leads [People] | 3,500 | – | 5,000 | 7,130 |
| Registered [Registrations] | 2,800 | 80.0% of leads | 4,000 | 5,705 |
| Confirmed, latest status [Reg History] | 2,500 | 89.3% of regs | 3,570 | 5,095 |
| Attended, registered [Check-ins] | 1,925 | 77.0% of confirmed | 2,965 (83%, A) | 4,330 (85%, A) |
| Walk-ins [People: walk_in] | 125 | 6.1% of attendees | 125 | 125 |
| **Unique verified attendees** | **2,050** | | **3,090** | **4,455** |
| Spend / ₹ per attendee | ₹2.74L / ₹134 | | ₹3.0L / ₹97 | ₹4.5L / ₹101 |

Confirmed-to-attended rises to 83–85% from mix alone. Peer channels convert 86.5% of confirmations (1,410/1,630); Paid Social and Creators convert 59.2% (515/870) [D].

**Audiences, ranked by confirmed-to-attended [D: Reg History × Check-ins]:**
1. **Partner-college students:** College Partnerships 92% at ₹81/attendee, Ambassadors 81% at ₹108. About 1.8 lakh reachable (60 colleges × ~3,000, A).
2. **Friends of registrants:** Referrals 86%, ₹69.
3. **Clubs and communities:** Community Groups 89%, ₹97.
4. **Active searchers:** Organic Search 87%, ₹72.
5. **Cold social audiences, deprioritised:** Paid Social 59% at ₹274, Creators 60% at ₹337.

Metro student pool ≈ 5–8 lakh (A; verify via AISHE); 7,130 stretch leads is ~1–1.5% of it.

**Budget.**
- Base ₹3.0L = the 2025 approved budget [D: Targets]: the gain comes from allocation, not money.
- Stretch is ₹4.5L. The extra ₹1.5L is released only on Slide 3 scale thresholds: ₹45k at the week-2 Squad gate, then ₹105k at the week-5 Cup gate.
- Paid Social and Creators drop from ₹1.52L (55% of spend, 25% of attendees [D]) to ₹40k of warm retargeting. I assume they keep 200 of their 515 attendees (A), leaving 1,735 retained attendees on ₹1.62L.
- The stretch's marginal cost (₹110/attendee) is above the base average (₹97), so diminishing returns are priced in.

**Capacity (not in the data, so A):**
- Stretch ≈ 6,030 person-days (35% came both days, 725/2,050 [D]); Day 1 ≈ 3,110 unique (51.5% share [D]).
- Peak scan hour is re-entry: 400 admits at 18:00 on Day 1 [D: Check-ins] scales to ~870/hour, needing 4 lanes plus a manual desk at 250 scans/lane/hour (A).
- An assumed Day-1 ceiling of ~3,500 (A) binds at the stretch, so the Cup scores Day-2 check-ins at 1.5×.

---

## Slide 2: Where to bet?

**Framework:** score = base Δattendees × confidence ÷ base cost (₹k). Ties break on time-to-signal. Overlap between Cup and Squad is haircut by 10% (−105 base, −220 stretch, A).

| Rank | Idea | Base / stretch Δ (P) | Cost base / stretch | Conf. (A) | Score | Call |
|---|---|---|---|---|---|---|
| 1 | Squad Passes | +350 / +700 | ₹25k / ₹65k | 0.7 | 9.8 | **Double down** |
| 2 | **The Attendance Cup** | +700 / +1,500 | ₹70k / ₹150k | 0.7 | 7.0 | **Double down** (largest ceiling) |
| 3 | Show-up Engine | +170 / +260 | ₹20k / ₹25k | 0.65 | 5.5 | Do (protects all others) |
| 4 | Stage-for-a-Crowd | +240 / +480 | ₹23k / ₹48k | 0.5 | 5.2 | Test, scale on signal |
| 5 | Paid/Creators → warm retarget only | keeps 200 of 515 | ₹40k (was ₹152k) | 0.4 | 2.0 | **Deprioritise** |

**Reconciliation:**
- Base attendees: 1,735 + 350 + 700 + 170 + 240 − 105 = **3,090**.
- Stretch attendees: 1,735 + 700 + 1,500 + 260 + 480 − 220 = **4,455**.
- Budget: ₹162k + 25 + 70 + 20 + 23 = **₹300k**, and ₹162k + 65 + 150 + 25 + 48 = **₹450k**.

**1. Squad Passes.**
- **Concept:** every confirmed registrant gets a 4-person squad link. A full squad earns a fast lane, merch and Cup points for its college.
- **Evidence:** Referrals show 86% at ₹69/attendee. Their cost per registration fell ₹177 → ₹46 → ₹15 (Feb → Mar → Apr) [D: Daily Marketing ÷ Registrations], so the channel is unsaturated.
- **Math:** 8% of 3,570 confirmed start a squad × 1.6 registrations × 89% × 86% ≈ 350.
- **Resources:** 1 developer-week; live week 2.
- **Test:** random 50% exposure for 2 weeks. KPI: squads per 100 confirmations, registrations per squad.

**2. The Attendance Cup (the creative bet).**
- **Concept:** colleges compete on *verified check-ins per 100 students* on a live public leaderboard.
  - The winner's band opens the main stage on Day 1.
  - Club funds earn ₹40 per unique verified attendee above a per-college floor set from 2025 levels (A), paid after the event from scan data.
  - We pay for bodies at the gate, not for registrations or reach.
- **Evidence:** College Partnerships has the best show rate (92%), and its cost per registration fell ₹114 → ₹53 → ₹48 [D]. Pride recruits free.
- **Cost:** bounties ₹28k, prizes ₹25k, ambassador kits ₹17k.
- **Resources:** 2 partnership leads and 60 ambassadors; sign colleges in weeks 1–3, leaderboard from week 4.
- **Test:** 20 Cup colleges vs 20 on the flat 2025 deal. KPI: registrations per college per week, reply rate.

**3. Show-up Engine.**
- **Email is the wrong channel:** registrants show at 69% whether emailed, opened or clicked [D: Interest and Engagement × Check-ins].
- **Lead time is the wrong target:** 31+-day registrations show 65% vs 70–75% later, but within channel it is flat (peer 86% vs 87%, paid 59% vs 60%) [D]: Simpson's paradox, since paid registered earlier.
- **The real leaks:**
  - Two scanner incidents (50 denied on Day 1 at 10:00, 30 pending on Day 2 at 16:00) left **60 confirmed registrants never admitted** [D: Check-ins].
  - 88 waitlisted people and 29 left at "interested" never attended [D].
- **Actions:** WhatsApp reconfirm-or-release at T-72h with backfill from the waitlist; offline-capable scanners plus a manual desk; a dry run at T-7.
- **Math:** 45 gate recoveries + 50 backfills + 2pp on confirmed ≈ 170.
- **Resources:** 1 ops lead, 4 volunteers, weeks 8–12; test/KPI in Slide 3.

**4. Stage-for-a-Crowd.**
- **Concept:** 40 Chennai clubs (dance crews, bands, quiz, coding) get competition or performance slots. In return, each brings 15 verified supporters, tagged at registration.
- **Evidence:** Community Groups show 89% at ₹97/attendee [D].
- **Resources:** 1 coordinator, weeks 2–8.
- **Test:** pilot 10 clubs in weeks 2–4 and scale if ≥10 supporters per club. KPI: supporter registrations per club.

**5. Paid Social and Creators → warm retargeting (deprioritised).**
- **Evidence:** ₹274 and ₹337 per attendee with 59–60% show, and Paid Social's cost per registration rose ₹113 → ₹199 [D].
- **Plan:** ₹40k over weeks 2–10, retargeting only the 540 non-opted-out unregistered leads (700 minus 160 opt-outs; includes 275 form-abandoners) [D: Interest and Engagement]; zero could kill an unmeasured referral feeder.
- **Test and KPI:** a 20% holdout; registrations per ₹1k against holdout.

**Rejected:**
- Scaling cold paid social.
- More email nurture as a show-up lever.
- "Early-bird decay" fixes, since the decay is a mix artefact.
- Celebrity creators.
- Shuttles, since there is no geography data.

---

## Slide 3: How will you know?

| | Squad Passes | Attendance Cup | Show-up Engine |
|---|---|---|---|
| **Critical variable** | Squad start rate × registrations per squad | Colleges activated (≥25 registrations) and their show quality | Reconfirm reply rate; gate failure rate |
| **Early signal (when)** | Week 2 after launch (50/50 exposure) | Week 3 (signed); week 5 (activated) | T-21 pilot reconfirm on a 10% sample; T-7 gate dry run |
| **Scale** | ≥8% start and ≥1.6 registrations per squad → tranche 1: Squad +₹40k, Show-up +₹5k | ≥30 colleges at ≥25 registrations by week 5 and reply ≥85% → tranche 2: Cup +₹80k, Stage +₹25k | Reply ≥80%; dry run ≥4 scans/min/lane with <1% false denials → keep |
| **Change** | 4–8% → swap merch for fast lane plus Cup points; move the link onto the confirmation screen | 15–30 → focus on the top quartile, add ambassador visits | Reply 60–80% → ambassador calls to non-responders; failed dry run → add a lane and a desk |
| **Stop** | <4% after 2 weeks or ₹10k → move budget to Cup | <15 activated → drop bounty and prize, revert to flat deals, move ₹ to Squad | Reply <60% → release extra seats and raise the walk-in allocation |
| **Guardrail** | Squad registrants' reply rate ≥ base | Bounty paid on verified scans only, so a fake registration earns ₹0 | 10% WhatsApp holdout, so the causal lift is measured (email's never was) |

**Dashboard and AI:** channel-month threshold alerts; the copilot drafts reallocation tasks for owner confirmation.

---

## The data's three most decision-relevant facts

1. **Channel decides whether a registration becomes a person at the gate.**
   - Confirmed-to-attended is 81–92% for peer channels and 59–60% for Paid Social and Creators [D: Reg History × Check-ins].
   - Those two took 55% of spend (₹152k/₹274k) for 25% of attendees (515/2,050) [D].
2. **"Register early, no-show later" is a mix artefact; the real leaks are operational.**
   - Within-channel show rate is flat; emails show zero difference (69%) [D].
   - Scanner incidents lost 60 confirmed registrants [D: Check-ins].
3. **Peer channels got cheaper over the season while paid got dearer.**
   - Cost per registration: Referrals ₹177 → ₹46 → ₹15; College Partnerships ₹114 → ₹53 → ₹48; Paid Social ₹113 → ₹199 → ₹150 [D: Daily Marketing ÷ Registrations by month].

## Two things the data cannot tell you

1. **Incrementality.**
   - Attribution is first-touch with no holdout or cross-channel path: peer attendees may have come anyway, and paid may have seeded referrals. Hence randomised holdouts in every test, and paid cut to ₹40k, not zero.
2. **Who each person is (college, location) and venue capacity.**
   - No college field: Cup floors and penetration need a mandatory "college" field at 2026 registration.
   - Without capacity data, the reason for the 88 waitlisted people is unknown [D: Reg History].

---

**My single most memorable idea is the Attendance Cup: Chennai's colleges compete on verified check-ins per 100 students, the winner opens the main stage, and clubs are paid only for people who actually walk through the gate.**
