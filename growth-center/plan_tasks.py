"""The Slide 2 / Slide 3 action plan, seeded into every new workspace as PROPOSED tasks (status 'proposed', source 'plan').
They are suggestions from the strategy, not accepted work: a person moves one to 'To do' to accept it.
No due dates: the 2026 festival date is not in the data, so timing is given relative to the festival (T-12 = 12 weeks before).
Owners are the 2025 campaign owners from the dataset. [D] = from the original 2025 dataset (as loaded at seeding; it does not
update after data edits), [A] = assumption, [P] = projection."""


PLAN_TASKS = [
    dict(title="Bet 1 · Pilot Club Captains at 5 partner colleges", owner_id="T03", campaign_id="C04", priority="high",
         when="T-12", description="Recruit a club captain at each of 5 partner colleges to sell group tickets. Gate at T-10.",
         evidence="College Partnerships: 92% show rate and Rs 81 per attendee in 2025 [D]; it reaches its audience ceiling in the base plan [P]. "
                  "In-plan value +205 attendees in the base case [P]."),
    dict(title="Bet 1 · Scale or stop Club Captains on the pilot gate", owner_id="T03", campaign_id="C04", priority="high",
         when="T-10", description="Scale if at least 4 of 5 pilot colleges sign a captain who lists 30 or more names within 2 weeks; otherwise stop.",
         evidence="Gate: >= 4 of 5 colleges, >= 30 names each [A]."),
    dict(title="Bet 2 · Switch Paid Social to retargeting only, with a 10% holdout", owner_id="T04", campaign_id="C02", priority="high",
         when="T-10", description="Paid Social budget Rs 96k (34% -> 16% of spend) [A]. Keep a 10% holdout to measure the effect.",
         evidence="51% of 2025 opt-outs came from Paid Social, which had a 59% show rate [D]. KPI: cost per identified person <= Rs 78 [A] (2025: Rs 97 [D])."),
    dict(title="Bet 2 · Weekly Paid Social cost check", owner_id="T04", campaign_id="C02", priority="medium",
         when="Every week from T-8", description="Read cost per identified person against the holdout. Rs 78 or less: keep the extra budget. "
                                                  "Rs 78-97: narrow the audience. Rs 97 or more (no better than broad targeting): cut Paid Social to its Rs 50k floor.",
         evidence="Bands: plan Rs 78 [A], 2025 Rs 97 [D]. A band counts only after 2 weekly reads in a row in it [A]; the Decide & plan signal uses the same rule."),
    dict(title="Bet 3 · Onboard ambassadors on a randomised pay-per-check-in split", owner_id="T03", campaign_id="C01", priority="high",
         when="T-12", description="Randomise ambassadors between the old pay scheme and pay per verified check-in. Same Rs 1.6L budget [A].",
         evidence="19% of ambassadors' confirmed registrants did not come in 2025 [D]. In-plan value +98 attendees [P]; turns negative if recruiting drops 7.2% or more [P]."),
    dict(title="Bet 3 · Roll out hybrid pay or stop", owner_id="T03", campaign_id="C01", priority="high",
         when="T-6", description="Registrations per ambassador, new arm vs control: 93% or more (above break-even) -> roll out hybrid pay. "
                                   "85-93% -> keep the split 2 more weeks and roll out only if it reaches 93%. 85% or less -> back to the old pay.",
         evidence="Break-even: 7.2% fewer recruits [P], so roll-out needs >= 93% [A]. Smallest detectable drop at T-6 is about 15% [P]."),
    dict(title="Bet 4 · Start the Commit-to-come 80/20 A/B", owner_id="T04", campaign_id="C02", priority="medium",
         when="T-8", description="Plus-one sign-up and a 'tap to confirm' 3 days before, for confirmed Paid Social and Creator registrants; 20% control.",
         evidence="40% of confirmed Paid/Creator registrants did not come in 2025 [D]; reminder emails showed no lift (0pp, correlation) [D]. Keep if the observed lift is >= +7.9pp [A]."),
    dict(title="Bet 4 · Send 'tap to confirm' 3 days before the festival", owner_id="T04", campaign_id="C02", priority="medium",
         when="T-3 days", description="Send to the treatment arm only. Measure show rate on the day against the 20% control.",
         evidence="Budget Rs 10k SMS [A]."),
    dict(title="Bet 5 · Launch a non-cash Squad Referral A/B", owner_id="T06", campaign_id="C05", priority="medium",
         when="T-11", description="Test a non-cash reward only. Read at T-8: scale if referred people per registrant >= 0.25 at <= 1.1x cost; stop if <= 0.17.",
         evidence="Referrals are the cheapest channel: Rs 69 per attendee, 86% show [D]. A cash reward loses attendees in the plan (-27) [P]."),
    dict(title="Creators · Cut to a Rs 30k test with a kill rule", owner_id="T05", campaign_id="C03", priority="high",
         when="Campaign week 4", description="Move the Rs 30k to the fill at week 4 unless the cost index is <= 0.75.",
         evidence="Creator Partners: Rs 337 per attendee (the worst) and a 60% show rate in 2025 [D]. Kill line 0.75 [A], below the 0.87 break-even with Paid Social [P]."),
    dict(title="Every Monday · Read the signals and assign decisions", owner_id=None, campaign_id=None, priority="medium",
         when="Weekly from T-12", description="Open Decide & plan > signals. For each campaign that fired, create or update the owner's task.",
         evidence="Signals need >= 30 registrations [A] and 2 consecutive weekly reads [A] before they fire."),
    dict(title="Guardrail · Pause any creative whose opt-outs exceed 2025's level", owner_id=None, campaign_id=None, priority="medium",
         when="Weekly", description="Applies to every channel, whatever its cost.",
         evidence="2025 opt-outs per identified person: Paid Social 12.2%, warm channels 3-4% [D]."),
    dict(title="Venue · Confirm day capacity and entry lanes", owner_id=None, campaign_id=None, priority="high",
         when="T-8", description="Capacity and lanes are placeholders in the model. The stretch plan needs about 3,300 people on day 1 and 4 entry lanes.",
         evidence="Venue capacity is not in the data [A]; day-1 share and peak-hour admits from 2025 [D] give the 3,300 / 4-lane estimate [P]."),
]
