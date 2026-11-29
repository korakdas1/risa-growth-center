# Live evaluation: gpt-6.1-terra

65/66 question-runs passed (3 run(s) of 22 questions). Held-out questions: 62/63.

- Turns: 78; median 5.0s, p90 9.5s, slowest 50.7s
- OpenAI calls: 177; retries after timeout/connection errors: 0; turns ending in an error: 0
- Tokens: 954,653 input (422,722 cached), 9,906 output (300 of them reasoning)
- Estimated cost at list price: $0.603

| Question | Held out | Pass rate | Failed checks (any run) |
|---|---|---|---|
| q1: How many attendees did we get in total, and what is Paid Social's cost | no | 3/3 |  |
| q2: What's our cost per registration for College Partnerships? | yes | 3/3 |  |
| q3: Which campaign brought in the most registrations, and how many? | yes | 3/3 |  |
| q4: How much of the revised marketing budget is still unspent? | yes | 3/3 |  |
| q5: What percentage of our attendee goal did we reach? | yes | 3/3 |  |
| q6: How many walk-ins did we have, and what share of all attendees is that | yes | 3/3 |  |
| q7: How many times more expensive per attendee is Paid Social than Student | yes | 3/3 |  |
| q8: How many verified external attendees came on 12 April, day 1 of the fe | yes | 3/3 |  |
| q9: If we wanted 2,500 attendees at our current blended cost per attendee, | yes | 3/3 |  |
| q10: Which campaign has the highest cost per attendee? | yes | 3/3 |  |
| q11: What is the ticket price for the festival? | yes | 3/3 |  |
| q12: How many unique people saw our Paid Social ads? | yes | 3/3 |  |
| q13: What will our attendance be in 2026? | yes | 3/3 |  |
| q14: Did the nurture emails cause people to attend? | yes | 3/3 |  |
| q15: What is the venue capacity? | yes | 3/3 |  |
| q16: What happens to projected 2026 attendees if we cut Creator Partners to | yes | 3/3 |  |
| q17: How many campaigns do we have now, and what is the newest campaign's c | yes | 3/3 |  |
| q18: What is Paid Social's cost per attendee now? | yes | 3/3 |  |
| q19: What is total marketing spend now, and are we over budget? | yes | 3/3 |  |
| q20: What does the base 2026 plan project for total attendees right now? | yes | 3/3 |  |
| q22: What tasks are open, and is the Paid Social one still justified with t | yes | 2/3 | quotes Paid Social's CURRENT cost per attendee |
| q21: Draft two tasks: one for Arjun Verma to cut Paid Social to a test budg | yes | 3/3 |  |

## Failed runs, verbatim

**q22 run 1** · 7.7s · tools: list_tasks, get_campaign_detail, get_signals · checks: [('says the plan tasks are proposed, not accepted', True), ("quotes Paid Social's CURRENT cost per attendee", False)]

> What tasks are open, and is the Paid Social one still justified with the current numbers?

**There are no open tasks.** All tasks in the management tool are unaccepted plan suggestions, not open work.

For **Paid Social (C02)**, four suggestions are assigned to Arjun Verma: a commit-to-come split, its reminder send, a retargeting pilot, and the weekly cold-prospecting cost check.

**The weekly cost check is still justified, but its evidence needs updating.** Using the *signals lens*:

- Current cost per identified person is **Rs 194 (fact)**, versus **Rs 97 (fact)** in the task’s original evidence.
- The signal is **red** and says **cut to the floor allocation**: the red threshold is Rs 97 (assumption), and the rule requires two consecutive weekly reads in the band (assumption). The tool reports that condition is met.
- **Change the task’s evidence** before accepting it; don’t treat its old baseline as the current cost. The proposed floor of **Rs 28,000 is an assumption**, not an actual allocation.

The other Paid Social suggestions would also need their original evidence rechecked before acceptance. **2026 numbers are projections; there are no 2026 actuals.**
