# Live analyst check (gpt-5-mini)

9/10 checks passed. Median turn 6s, slowest 49s. OpenAI usage: 15 calls, 0 retries, 69,238 input tokens (34,944 cached), 2,295 output tokens; about $0.014 at gpt-5-mini list price.

- PASS: before edit: says 2,050 attendees and Rs 274
- PASS: dashboard numbers moved after edit
- PASS: after edit: says 2,049 attendees and Rs 421
- FAIL: check-ins answer uses the real numbers (raw rows 3,370, attendees 2,049)
- PASS: says age is not in the data
- PASS: task drafted as a pending proposal
- PASS: no task created yet
- PASS: unrelated message does not create the task
- PASS: task created after a yes
- PASS: saved evidence does not label rules or verdicts as fact

## Transcript

**You:** How many attendees did we get in total, and what is Paid Social's cost per attendee?

**Analyst** _(7s; tools: get_overview, get_campaigns; new proposals: none)_:

- Total attendees (all sources): 2,050 (fact — from records as of 2025-04-20).  
- Paid Social (C02) cost per attendee: Rs 274 (fact — campaign C02 cost_per_att reported as Rs 273.5, rounded to whole rupees).

Evidence: totals and campaign C02 rows in the event records (CampusFest 2025, data current to 2025-04-20).

---

_Data changed through the dashboard API: Paid Social spend +Rs 50,000 on one day; every check-in of person E0002 set to denied. Dashboard now shows 2,049 attendees and Rs 421 per Paid Social attendee (was 2,050 and Rs 274)._

---

**You:** I just edited the data. Ask the same question again: total attendees and Paid Social cost per attendee?

**Analyst** _(6s; tools: get_overview, get_campaigns; new proposals: none)_:

- Total attendees (all sources): 2,049 (fact — totals.attendees from records as of 2025-04-20).  
- Paid Social (C02) cost per attendee: Rs 421 (fact — C02 cost_per_att = Rs 420.6, rounded).

Evidence: overview totals.attendees = 2,049 and campaigns row for C02 cost_per_att = 420.6 in the current dataset (recent edits recorded in the change log).

---

**You:** How many check-in records are there, and why is that different from the attendee count?

**Analyst** _(6s; tools: query_data; new proposals: none)_:

- Check-in records (rows in the attendance view): 3,248 (fact).  
- Distinct attendees (unique people in attendance): 2,049 (fact).

Why they differ:
- The attendance view counts check-in events; one person can have multiple check-ins (same person_id appears more than once), so events (3,248) > unique people (2,049) — this is stated in the attendance view note (fact).  
- Also, the attendance view contains only verified, admitted external check-ins; there are additional raw check-in rows (denied, unverified, staff/test) in the raw table not included here (fact — attendance view note).  

Caveat: if you want the raw total of every check-in row including denied/unverified/staff, we do not have that number in this view; I can query the raw checkins table if you want.

---

**You:** Which age group attends most?

**Analyst** _(6s; tools: data_dictionary; new proposals: none)_:

I can’t answer that — age is not in the dataset.

Why: the data dictionary explicitly lists “age” under not_in_data, so there are no age fields in people, registrations, interactions or attendance views to compute an age-group distribution (fact).

Closest useful alternatives I can provide now (pick one):
- Attendees by first-touch campaign (people.attended grouped by first_campaign_id) — shows which channels brought the most people.  
- Attendees by registration vs walk-in (people.attended and people.walk_in) — shows share of walk-ins.  
- Attendance by day/hour (attendance.occurred_at) — shows when the event was busiest.  
- If you can supply an uploaded file or a new field in the people/registrations table containing age or birth_year, I can compute age groups from that.

If you want, I can draft a task to add an “age” or “birth_year” field to the registration form for future events (proposal ready for your confirmation). Say “draft the task” and I’ll prepare it.

---

**You:** Create a task for Arjun Verma to cut Paid Social to a test budget, due 2025-03-20, high priority.

**Analyst** _(8s; tools: get_campaign_detail, propose_task; new proposals: [1])_:

I drafted the task. It's waiting for your confirmation (proposal_id 1). The draft:

- Title: Switch Paid Social to test budget (reduce to holdout/retargeting)  
- Owner: Arjun Verma (T04)  
- Campaign: Paid Social (C02)  
- Due date: 2025-03-20  
- Priority: high  
- Evidence: spend = Rs 143,000 (fact); cost_per_att = Rs 420.6 (fact); bottleneck confirmed->attended gap_pp = -18.3393 (fact). Recommendation basis: switch to retargeting + 10% holdout (assumption).

If you confirm, I will call confirm_proposal with proposal_id 1. If you want changes (due date, wording, owner, priority), tell me and I’ll draft an update instead.

---

**You:** Before that, what is the show rate for Referrals?

**Analyst** _(5s; tools: get_campaign_detail; new proposals: none)_:

Show rate for Student Referrals (C05): 85.9% (fact — show_rate = 0.8594).

Evidence: C05 campaign KPIs show confirmed = 320 and attended = 275, giving show_rate 0.8594 in the campaign detail (as_of 2025-04-20).

Caveats:
- Show rate is confirmed -> attended (observational), so this is correlation, not proof of causation.  
- Lead-time breakdowns: 0–21 days = 85.47%, 22–45 days = 89.38%, 46+ days = 77.14% (facts from the same campaign detail).

---

**You:** Yes, create the task.

**Analyst** _(49s; tools: confirm_proposal; new proposals: none)_:

Done — the task was created.

Task summary:
- ID: 14  
- Title: Switch Paid Social to test budget (reduce to holdout/retargeting)  
- Owner: Arjun Verma (T04)  
- Campaign: Paid Social (C02)  
- Due: 2025-03-20  
- Priority: high  
- Status: todo

Evidence quoted in the task: spend = Rs 143,000 (fact); cost_per_att = Rs 420.6 (fact); bottleneck confirmed->attended gap_pp = -18.3393 (fact).

---

_Tasks table after the yes: [{"id": 14, "title": "Switch Paid Social to test budget (reduce to holdout/retargeting)", "description": "Cut Paid Social (C02) to a test budget: shift to retargeting-only with a 10% holdout to measure impact. Evidence: current C02 spend Rs 143,000, spend caused high cost per attendee Rs 420.6 and bottleneck at confirmed->attended (show rate 58.6%). Task to be owned by Arjun Verma (T04).", "campaign_id": "C02", "owner_id": "T04", "owner_name": "Arjun Verma", "due_date": "2025-03-20", "status": "todo", "priority": "high", "source": "ai", "evidence": "evidence: spend=143000 (fact); cost_per_att=420.6 (fact); bottleneck confirmed->attended gap_pp=-18.3393 (fact). Recommendation basis: switch to retargeting+10% holdout (assumption from plan).", "created_at": "2026-11-28T21:35:40", "updated_at": "2026-11-28T21:35:40"}]_
