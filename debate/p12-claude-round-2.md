# 🟦 Claude — Round 2: rebuttal to Codex, every claim rechecked against the code

## Rechecks

| # | Codex claim | Recheck | Verdict |
|---|---|---|---|
| C1 | Seeded Paid Social task stops above ₹78; slide 3 stops at ≥₹97 (₹78–97 = narrow) | `plan_tasks.py:19-21` says "cut back to the floor if above Rs 78 two weeks running". Slide 3 and `calc.py` signals use green ≤₹78, amber 78–97, red ≥97 | ✅ **Codex right.** The task text contradicts the slide and the app's own signal |
| C2 | `reads_in_a_row` is accepted but unused; Paid Social bypasses the 2-read rule | Only in `calc.py:290` (default) and `store.py:457` (validation). Non-overflow campaigns hard-code "two in a row" (`calc.py:567-570`); the Paid Social branch (`calc.py:546-560`) has no read gate at all | ✅ **Codex right**, and it breaks slide 3's "No rule fires on noise" promise for the one channel we cut |
| C3 | What-if ignores the saved escalation `e` | `static/app.js:266`: `value="${sc.base ? 0.25 : ""}"`, hard-coded | ✅ **Codex right.** A grader who edits the assumption then clicks Run gets the old value |
| C4 | Chat ignores the dashboard's "View as of" date | `chatStream` (`app.js:445`) sends only conversation_id + message; prompt rule 9 defaults to end of records | ✅ **Codex right.** Set the date to 15 Mar, ask "are we on track?" → answer is for 20 Apr |
| C5 | Screenshot shows "draft still waiting" after the task was created, because confirmed state isn't in context | Real order in the demo: draft → "What happens if I confirm it?" → "still waiting" (true at that moment) → **then** Confirm button. The ✅ card is rendered in place of the draft (`bindProps` replaces the card, `app.js:425`), so it appears *above* a later message | ⚠️ **Half right.** The bot wasn't wrong; the **display order is misleading**, and it is in our demo video. Codex's context concern is real but untested: after a button confirm, `pending` drops it and old tool output is stubbed, so the model only knows if it calls a tool |
| C6 | Ambassador rollout at >85% of control permits a losing range (break-even is a 7.2% drop) | `slide3_triggers_output.txt:34-35`: break-even 7.2%; smallest detectable drop at 6 wks is 15% | ✅ **Codex right on the logic.** The gate is set by what we can detect, not by what pays. Fix: say so, and make rollout "hybrid" with a quantified cap, or roll out only above ~93% |
| C7 | Commit-to-come's 20% control costs ~20 attendees, not in the stretch | `slide3_triggers_output.txt:36`: "control arm costs 20 attendees" | ✅ right; small (0.4% of stretch). One footnote |
| C8 | Leave-one-out contributions aren't additive | Slide 2 shows the 75 overlap in the total row | ⚖️ Already disclosed, but only as "Overlap 75". One clearer label |

## What Codex missed or under-weighted

1. **Visibility of the data-change loop.** Codex checks that edits recompute (true) but not whether the reviewer *sees* it. The brief says graders will change data; after an edit the only cue is the header pill.
2. **Slide 1 never justifies ₹6L**, the input behind the 2× headline. Codex flags audience ceilings (agreed) but not the budget itself.
3. **Experimentation 3/5 is harsh.** Slide 3 has numeric scale/change/stop for every idea, noise guards, and power checks per test; C6 is one gate out of seven. I'd say 4.

## Concessions

- Codex found four real bugs (C1–C4) I missed; my review checked that slide-3 features *exist*, not that they're *consistent*. Its "one rule everywhere" headline is better than mine.
- My dashboard score of 4/5 stands, but chatbot 4.5 → **4** given C4 and C5.

**Revised overall: 4.0/5.**
