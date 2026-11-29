"""The Slide 2 / Slide 3 action plan, seeded into every new workspace as PROPOSED tasks (status 'proposed', source 'plan').
They are suggestions from the strategy, not accepted work: a person moves one to 'To do' to accept it.
No due dates: the 2026 festival date is not in the data, so timing is given relative to the festival (T-12 = 12 weeks before).
Owners are the 2025 campaign owners from the dataset. [D] = from the original 2025 dataset (as loaded at seeding; it does not
update after data edits), [A] = assumption, [P] = projection."""


# inputs: what each task's evidence and rule depend on, so its review flag fires only when those change (workflows.py)
PLAN_TASKS = [
    dict(title="Cup · Pilot the Attendance Cup at 5 partner colleges", inputs=dict(campaigns=['C04'], assumptions=['allocation.C04', 'ceiling_mult.C04', 'bets#1']), owner_id="T03", campaign_id="C04", priority="high",
         when="T-12", description="Each college's club captain sells group tickets; colleges compete on verified Day-1 arrivals per 100 students, "
                                  "and the winner's club opens the Day-2 main stage. Budget Rs 15k for the leaderboard, trophy and stage slot [A]. Gate at T-10.",
         evidence="College Partnerships: 92% show rate and Rs 81 per attendee in 2025 [D]; it reaches its audience ceiling in the base plan [P]. "
                  "In-plan value +207 attendees in the base case [P]; -43 in the downside case, so the pilot gate decides its Rs 15k [P]."),
    dict(title="Cup · Scale or stop on the pilot gate", inputs=dict(campaigns=['C04'], assumptions=['allocation.C04', 'ceiling_mult.C04', 'bets#1']), owner_id="T03", campaign_id="C04", priority="high",
         when="T-10", description="Scale to 25 more colleges if at least 4 of 5 pilot colleges sign a captain who lists 30 or more names within 2 weeks. "
                                  "3 of 5: change the offer and pilot 5 more. 2 or fewer: stop, and the Cup's Rs 15k goes back to the fill.",
         evidence="Gate: >= 4 of 5 colleges, >= 30 names each [A]."),
    dict(title="Cup · Add a required 'college' field to registration", inputs=dict(campaigns=['C04'], assumptions=['bets#1']), owner_id="T03", campaign_id="C04", priority="high",
         when="T-12", description="The Cup is scored per college, and the 2025 records have no college field. Score Day-1 verified arrivals at 18:00.",
         evidence="No college field in the 2025 data [D]."),
    dict(title="Commit-to-come · Start the 50/50 split", inputs=dict(campaigns=['C02', 'C03'], assumptions=['bets#2']), owner_id="T04", campaign_id="C02", priority="medium",
         when="T-8", description="Plus-one sign-up and a 'tap to confirm' 3 days before, for confirmed Paid Social and Creator registrants; half are the control.",
         evidence="40% of confirmed Paid/Creator registrants did not come in 2025 [D]; reminder emails showed no lift (0pp, correlation) [D]. "
                  "Keep if the observed lift is >= +8.4pp [P]. Power is only 65% at a true +10pp lift [P]. The control half costs about 28 attendees this year, "
                  "which the forecast already includes (4,451; 4,479 with everyone treated) [P]."),
    dict(title="Commit-to-come · Send 'tap to confirm' 3 days before the festival", inputs=dict(campaigns=['C02', 'C03'], assumptions=['bets#2']), owner_id="T04", campaign_id="C02", priority="medium",
         when="T-3 days", description="Send to the treatment half only. Measure show rate on the day against the control.",
         evidence="Budget Rs 10k SMS [A]. As a 50/50 test it is worth -6 this year [P] and +6 in the downside case [P]; its result decides 2027."),
    dict(title="League · Pilot the non-cash Show-Up League at 10 colleges", inputs=dict(campaigns=['C05'], assumptions=['allocation.C05', 'bets#3']), owner_id="T06", campaign_id="C05", priority="medium",
         when="T-11", description="Friend squads of 4 unlock Day-2 perks (pit access, artist meet) when all four check in. Pilot budget Rs 5k [A]. "
                                  "Read at T-8: scale if referred people per registrant >= 0.25 at <= 1.1x cost; stop if <= 0.17.",
         evidence="Referrals are the cheapest channel: Rs 69 per attendee, 86% show [D]. If it passes, scaling adds about +89 [P] (modelled, not evidence)."),
    dict(title="Retargeting · Pilot on a random half of eligible leads, with a holdout", inputs=dict(campaigns=['C02'], assumptions=['allocation.C02', 'bets#4']), owner_id="T04", campaign_id="C02", priority="medium",
         when="T-10", description="Re-engage identified, unregistered, not-opted-out leads; keep a holdout. Pilot budget Rs 5k [A]. Read after 2 weeks: "
                                  "incremental registrations per person reached vs the holdout. 27% or more: scale. 20-27%: narrow to form-abandoners. Under 20%: stop.",
         evidence="540 of 700 unregistered 2025 leads had not opted out [D]. 27% at Rs 40 per person reached = Rs 146 per extra registration, "
                  "about Rs 213 per projected attendee, cold prospecting's cost [P]. At the assumed 20% it loses 6 attendees inside the plan [P]."),
    dict(title="Paid Social · Weekly cold-prospecting cost check", inputs=dict(campaigns=['C02'], assumptions=['allocation.C02', 'signals']), owner_id="T04", campaign_id="C02", priority="medium",
         when="Every week from T-8", description="Cost per identified person: Rs 82 or less keep the extra budget; Rs 82-97 narrow the audience; "
                                                  "Rs 97 or more (no better than 2025) cut Paid Social to its Rs 28k floor.",
         evidence="Bands: plan Rs 82 [P], 2025 Rs 97 [D]. A band counts only after 2 weekly reads in a row in it [A]; the Decide & plan signal uses the same rule."),
    dict(title="Gate · Dry run and manual verify desk", inputs=dict(tables=['checkins'], assumptions=['bets#5']), owner_id=None, campaign_id=None, priority="high",
         when="T-7", description="Test every scanner offline and online; staff a manual verify desk both days; open it when denials exceed 1% in any "
                                 "15 minutes. Budget Rs 20k [A]: two spare offline-capable scanners, desk staff both days and the dry run, "
                                 "from the venue operations budget, outside the Rs 6L marketing budget [A].",
         evidence="60 of 2,500 confirmed people were never admitted in 2025: 50 denied at 10:00 on day 1, 30 pending at 16:00 on day 2; cause unknown [D]. "
                  "Not credited in the forecast; recovering half would be about +63 [P]."),
    dict(title="Creators · Cut to a Rs 30k test with a kill rule", inputs=dict(campaigns=['C03'], assumptions=['allocation.C03', 'signals']), owner_id="T05", campaign_id="C03", priority="high",
         when="Campaign week 4", description="Move the Rs 30k to the fill at week 4 unless the cost index is <= 0.75.",
         evidence="Creator Partners: Rs 337 per attendee (the worst) and a 60% show rate in 2025 [D]. Kill line 0.75 [A], below its 0.91 red line [P]."),
    dict(title="Every Monday · Read the signals and assign decisions", inputs=dict(assumptions=['signals']), owner_id=None, campaign_id=None, priority="medium",
         when="Weekly from T-12", description="Open Decide & plan > signals. For each campaign that fired, create or update the owner's task.",
         evidence="Signals need >= 30 registrations [A] and 2 consecutive weekly reads [A] before they fire."),
    dict(title="Guardrail · Pause any creative whose opt-outs exceed 2025's level", inputs=dict(tables=['interest_engagement', 'people']), owner_id=None, campaign_id=None, priority="medium",
         when="Weekly", description="Applies to every channel, whatever its cost.",
         evidence="2025 opt-outs per identified person: Paid Social 12.2%, warm channels 3-4% [D]."),
    dict(title="Venue · Confirm day capacity and entry lanes", inputs=dict(tables=['event', 'checkins'], assumptions=['venue']), owner_id=None, campaign_id=None, priority="high",
         when="T-8", description="Capacity and lanes are placeholders in the model. The stretch plan needs about 3,100 people on day 1 and 4 entry lanes.",
         evidence="Venue capacity is not in the data [A]; day-1 share and peak-hour admits from 2025 [D] give the 3,100 / 4-lane estimate [P]."),
]
