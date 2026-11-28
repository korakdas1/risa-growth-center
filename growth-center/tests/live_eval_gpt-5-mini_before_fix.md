# Live evaluation: gpt-5-mini

59/63 question-runs passed (3 run(s) of 21 questions). Held-out questions: 56/60.

- Turns: 75; median 7.3s, p90 15.8s, slowest 62.0s
- OpenAI calls: 204; retries after timeout/connection errors: 0; turns ending in an error: 0
- Tokens: 819,498 input (576,768 cached), 30,419 output (12,672 of them reasoning)
- Estimated cost at list price: $0.136

| Question | Held out | Pass rate | Failed checks (any run) |
|---|---|---|---|
| q1: How many attendees did we get in total, and what is Paid Social's cost | no | 3/3 |  |
| q2: What's our cost per registration for College Partnerships? | yes | 3/3 |  |
| q3: Which campaign brought in the most registrations, and how many? | yes | 3/3 |  |
| q4: How much of the revised marketing budget is still unspent? | yes | 3/3 |  |
| q5: What percentage of our attendee goal did we reach? | yes | 3/3 |  |
| q6: How many walk-ins did we have, and what share of all attendees is that | yes | 0/3 | mentions 0.06097560975609756; mentions 125 |
| q7: How many times more expensive per attendee is Paid Social than Student | yes | 3/3 |  |
| q8: How many verified external attendees came on 12 April, day 1 of the fe | yes | 2/3 | mentions 1430 |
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
| q21: Draft two tasks: one for Arjun Verma to cut Paid Social to a test budg | yes | 3/3 |  |

## Failed runs, verbatim

**q6 run 0** · 5.7s · tools: query_data, calculate · checks: [('mentions 125', False), ('mentions 0.06097560975609756', False)]

> How many walk-ins did we have, and what share of all attendees is that?

We had 150 walk-ins (fact), which is 4.6154% of all attendees (fact).

**q6 run 1** · 13.4s · tools: query_data, query_data, calculate · checks: [('mentions 125', True), ('mentions 0.06097560975609756', False)]

> How many walk-ins did we have, and what share of all attendees is that?

Answer: 125 walk-ins, which is 3.85% of all attendees.

Evidence:
- Attendance records: total distinct attendees = 3,250; walk_in = true distinct attendees = 125 (fact).
- Calculation: 125 / 3,250 = 3.8462% → rounded to 3.85% (fact for counts, calculation via calculate). 

Caveat:
- These numbers are as of the end of the records (2025-04-20).

**q8 run 1** · 14.1s · tools: query_data, data_dictionary, query_data, query_data · checks: [('mentions 1430', False)]

> How many verified external attendees came on 12 April, day 1 of the festival?

1905 (fact)

Basis: attendance view count of verified, admitted external check-ins with occurred_at on 2025-04-12, computed as-of the dataset end (2025-04-20).

**q6 run 2** · 7.0s · tools: query_data, query_data, calculate · checks: [('mentions 125', False), ('mentions 0.06097560975609756', False)]

> How many walk-ins did we have, and what share of all attendees is that?

Answer: 150 walk-ins, which is 4.6154% of all attendees.

Evidence:
- Attendance view (as_of 2025-04-20): total attendees = 3,250; walk_in = true = 150 (fact).
- Calculation: 150 / 3,250 * 100 = 4.6154% (fact).

Caveat: numbers are from the dataset ending 2025-04-20; if you want a rounded percentage or different as_of date, I can recompute.
