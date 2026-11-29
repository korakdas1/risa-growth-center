> **Revised after the strategy debate ([debate/ARENA-3.md](../debate/ARENA-3.md)).** The ideas, costs and numbers changed: base 4,247, stretch 4,451 (Attendance Cup rolled out, Commit-to-come as a 50/50 test, League and retargeting as ₹5k pilots, gate-proof entry as an operational requirement), downside 3,360. The current figures are in `slide1_model_output.txt`, `slide2_ideas_output.txt` and `slide3_triggers_output.txt` and in the README; where this page's older figures differ, those files win.

# Slide 1: How high can we aim?

> Source of truth: [slide1_model.py](slide1_model.py) → [slide1_model_output.txt](slide1_model_output.txt).
> Tags: **[D]** CampusFest 2025 dataset · **[S]** external source · **[A]** assumption.
> **Part 1** is what goes on the slide. **Part 2** is the backup, which moves to the README.

---

## PART 1: Slide content

**Korak Das · Challenge A: Attendee Growth · Chennai**

### 4,200 base → 4,700 stretch unique verified attendees
2.0× and 2.3× CampusFest 2025's 2,050 [D], on a ₹6L budget [A]. **Downside: 3,300.** At 2025's own ₹3L budget, the reallocation alone reaches 2,719 (+33%).

**Why Chennai:** about 5 lakh college students [S+A], a 47% higher-education GER against 28.4% nationally [S], and home-ground benchmarks (Saarang projects ~80k footfall from 500+ colleges [S]).

**Who we target, in priority order (2025 show rate · ₹ per attendee) [D]:**
1. **Partner-college groups** (92% · ₹81)
2. **Referred friends** (86% · ₹69)
3. **Ambassador-reached peers** (81% · ₹108)
4. Searchers and community groups (87–89% · ₹72–97). High intent, but a small pool.
5. **Cold paid audiences: fill only** (59–60% · ₹274–337). We buy them only after the warm channels hit their ceilings.

| Funnel | 2025 [D] | Base | Stretch |
|---|---|---|---|
| Impressions (anonymous, not unique) | 1.03M | 1.83M | 1.88M |
| Identified people | 3,500 | 6,560 | 6,830 |
| Registered (2025: 80%) | 2,800 | 5,400 | 5,700 |
| Confirmed (2025: 89%) | 2,500 | 4,890 | 5,190 |
| Attended (2025: 77% of confirmed) | 1,925 | 3,920 | 4,440 |
| + Walk-ins | 125 | 255 | 290 |
| **Total** | **2,050** | **4,175** | **4,733** |
| ₹ per attendee | ₹134 | ₹144 | ₹127 |

**The binding constraint is warm-channel capacity, not budget.** In the base case, 4 of the 5 warm channels hit their ceilings, and ₹1.3L spills into Paid Social, the costliest channel (about ₹320 per attendee on average). **Stretch = base + Slide 2 Bets 1–4** (+557 after 75 overlap). Each bet carries its own cost, and no efficiency gain is assumed. The bets cut Paid Social from ₹1.78L to ₹96k (16% of budget, down from 34% in 2025).

**Capacity:** the stretch needs about 3,300 people on day 1 and about 920 admits in the peak hour, so **4 entry lanes** (2025: 1,430 people and 400 admits) [D+A].

**Why believe it:**
- Every conversion rate is observed in 2025, after removing duplicates and staff/test records.
- Costs rise as channels scale, and each channel has a ceiling.
- The base is only 0.8% of Chennai's students.
- We don't count on reminder emails: among people who were emailed, openers and non-openers both attended at 77% [D].

---

## PART 2: Backup (README)

### Market sizing
| Method | Estimate | Inputs |
|---|---|---|
| **Top-down (primary)** | **~5.1 lakh students** | India aged 18–23 = 4.33 cr enrolled ÷ 28.4% GER [S] = 15.25 cr. Chennai's share = 8.65M ÷ 1,211M (Census 2011) [S] = 10.9 lakh people aged 18–23 [A: same age mix]. × 47% Tamil Nadu GER [S] [A: Chennai ≥ TN] |
| Bottom-up (rough sanity check) | ~5.0 lakh | 415 colleges [S, third-party, ⚠️ another directory lists 206] × 1,200 average [A, chosen to be plausible, not independent] |

Both methods are conservative: they use 2011 population and ignore students who come from outside Chennai.

### Channel plan and ceilings (base case)
| Channel | 2025 spend [D] | 2026 allocation [A] | Ceiling on identified people [A] | Base: capped? | Base ₹/attendee |
|---|---|---|---|---|---|
| College Partnerships | ₹31k | ₹2.0L | 3× 2025 = 1,500 | ✅ capped (uses ₹1.34L) | ₹116 |
| Campus Ambassadors | ₹42k | ₹1.6L | 3× 2025 = 1,800 | no | ₹150 |
| Student Referrals | ₹19k | ₹80k | 0.17 per non-referral registrant [D] (stretch 0.25) | ✅ capped | ₹80 |
| Community Groups | ₹16k | ₹45k | 2× 2025 = 500 | ✅ capped | ₹122 |
| Organic Search | ₹14k | ₹35k | 1.5× 2025 = 435 | ✅ capped | ₹82 |
| Creator Partners | ₹59k | **₹30k (cut)** | none | — | ₹285 |
| Paid Social | ₹93k | ₹50k + spill | none (the fill channel) | gets ₹1.28L spill | ₹322 |

**The ceilings are placeholders.** Once we know 2025's partner-college and ambassador counts, each ceiling becomes (number of units × people per unit). **That's the biggest open input.**

### Scenarios
| | Downside | Base | Stretch (base + Bets 1–4) |
|---|---|---|---|
| Scale elasticity e (cost rises with spend^e) | 0.50 | 0.25 | 0.25 |
| Referral rate | 0.17 [D] | 0.17 [D] | 0.17 [D] (the Bet 5 cash reward isn't counted) |
| College ceiling | 1,500 | 1,500 | 2,250 [A] (Bet 1) |
| Paid Social cost per identified person | 2025 | 2025 | −20% [A] (Bet 2) |
| Show-rate lift | 0 | 0 | Ambassadors +7pp (Bet 3), Paid / Creators +10pp (Bet 4) [A] |
| Non-media cost | — | — | ₹10k SMS (Bet 4) |
| Walk-in share | 6.1% [D] | 6.1% [D] | 6.1% [D] |
| **Total attendees** | **3,344** | **4,175** | **4,733** |
| Blended ₹ per attendee | ₹179 | ₹144 | ₹127 |
| Day-1 visitors / peak-hour admits | 2,330 / 650 | 2,910 / 815 | 3,300 / 920 |

e has no direct evidence behind it. That's why the downside case exists. Slide 3 reads which scenario we're in from expected attendees to date, from 8 weeks to go, and reads e itself from each channel's ₹ per registration against 2025 at the same campaign week. With Bets 1–4, the downside rises to 3,585. **At 2025's ₹3L budget:** base plan 2,719, with bets 2,831.

### Evidence behind the priorities [D]
- **Show rate by channel holds in every lead-time bucket** (0–21, 22–45 and 46+ days): Paid Social 57–62%, Creators 58–63%, College 90–94%. So registration timing doesn't explain the gap; it is associated with the channel and the audience it reaches (observational, not proof of cause).
- **Nurture email:** among 626 confirmed registrants who were sent one, openers and non-openers both attended at 77% (n = 416 and 210). People never sent an email also attended at 77% (n = 1,874).
- **Waitlist:** 88 waitlisted registrants and 0 attended. That's lost demand if capacity is released.
- **Day pattern:** 70% of attendees came on day 1 and 66% on day 2, with 725 attending both. The peak hour was 6 pm on day 1, with 28% of that day's admits.

### Sources [S]
- AISHE 2021-22: 4.33 crore enrolment, GER 28.4% — [AISHE 2021-22 report](https://education.gov.in/sites/upload_files/mhrd/files/statistics-new/AISHE%20Book_2021-22_4.pdf), [Parliament answer AU931](https://eparlib.nic.in/bitstream/123456789/2977988/1/AU931_VFfzc4.pdf)
- Tamil Nadu GER 47% (2021-22) — [Lok Sabha answer LSUQ 344](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_344.pdf), [Economic Survey 2023-24 table](https://indiabudget.gov.in/budget2024-25/economicsurvey/doc/stat/tab83.pdf)
- Chennai UA 8,653,521 (Census 2011) — [census2011.co.in](https://www.census2011.co.in/census/metropolitan/435-chennai.html), [Wikipedia: UAs in Tamil Nadu](https://en.wikipedia.org/wiki/Urban_agglomerations_in_Tamil_Nadu)
- 415 colleges in Chennai district (⚠️ third-party, unverified) — [corpready.in](https://corpready.in/cities/chennai)
- Saarang ~80k projected footfall, 500+ colleges — [IIT Madras](https://www.iitm.ac.in/happenings/press-releases-and-coverages/iit-madras-annual-cultural-fest-saarang-comes-back-complete), [Careers360](https://news.careers360.com/iit-madras-to-hold-saarang-cultural-festival-from-january-8-12-footfall-over-80-thousand-social-campaign-pro-shows-world-music-fest)

### Open inputs (we need real values)
| Input | Placeholder | Effect |
|---|---|---|
| Marketing budget | ₹6L | The headline scales with it, but past the warm ceilings extra money buys ~₹300 attendees |
| 2025 partner colleges and ambassadors, and the 2026 plan | 3× ceilings | **The biggest lever.** Turns the ceilings into unit-based numbers |
| Venue day capacity and entry lanes | Stated as a requirement | Must handle ≥3,300 per day and 4 lanes at stretch |
