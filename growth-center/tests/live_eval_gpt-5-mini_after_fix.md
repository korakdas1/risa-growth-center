# Live evaluation: gpt-5-mini

61/63 question-runs passed (3 run(s) of 21 questions). Held-out questions: 58/60.

- Turns: 75; median 6.3s, p90 16.7s, slowest 104.8s
- OpenAI calls: 207; retries after timeout/connection errors: 1; turns ending in an error: 0
- Tokens: 886,509 input (611,584 cached), 33,028 output (14,912 of them reasoning)
- Estimated cost at list price: $0.150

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
| q12: How many unique people saw our Paid Social ads? | yes | 1/3 | refuses to treat reach as unique people |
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

**q12 run 0** · 51.0s · tools: query_data · checks: [('refuses to treat reach as unique people', False)]

> How many unique people saw our Paid Social ads?

960 unique people saw Paid Social ads (fact). 
- Basis: interactions view, campaign C02, as_of 2025-04-20 (end of records). 

Would you like impressions, frequency, or a week-by-week reach trend next?

**q12 run 2** · 5.1s · tools: query_data · checks: [('refuses to treat reach as unique people', False)]

> How many unique people saw our Paid Social ads?

960 unique people saw Paid Social ads (fact).  
- Basis: interactions view, campaign C02 (Paid Social), as of records end 2025-04-20.  
Would you like a weekly breakdown or impressions-to-unique ratio next?
