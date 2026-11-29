# Start here

**RISA Labs Growth APM assignment · Challenge A: Attendee Growth · Chennai**
Korak Das (EP22B031, IIT Madras)

## The three deliverables

| What | Where |
|---|---|
| **Live app** (dashboard, campaign and task manager, embedded AI analyst) | **https://campusfest-growth-center-production.up.railway.app** |
| **Three-slide strategy PDF** | [`slides/Growth-Strategy.pdf`](slides/Growth-Strategy.pdf), also linked from the app's header ("View strategy slides") |
| **README** (research, assumptions, calculations, sources, framework, setup, tools, limitations) | [`README.md`](README.md) |
| Backup demo, if the link is down | [`demo/growth-center-demo.mp4`](demo/growth-center-demo.mp4) (silent, captioned) and the 2-minute script [`demo/DEMO.md`](demo/DEMO.md) |

Each browser gets its **own private copy of the data**: change anything, nothing affects other visitors. Reset any time under **Edit data → Start over**.

## A 5-minute tour

1. **Overview:** 2,050 verified attendees against a 2,200 goal, and the scale / change / stop verdict per campaign. Every headline number has **Explain calculation**, which shows its numerator, denominator and counting rules.
2. **Ask the analyst** (button on the right or bottom corner): e.g. *"Which campaigns should we scale or cut, and why?"*, then a follow-up. It answers from the live data, labels each number fact, assumption or projection, and says when the data can't answer (try *"Which age group attends most?"*).
3. **Change a number:** **Edit data** → Daily Marketing → edit a Paid Social spend row, or upload a changed workbook. A banner lists what moved, and every chart, signal and analyst answer recomputes.
4. **Turn it into a task:** ask the analyst to draft one. Nothing is created until you press **Confirm**; asking "what happens if I confirm?" creates nothing.
5. **Decide & plan** and **Experiments:** the 2026 plan (base 4,247, stretch 4,451), saved plan comparisons, and the five tests from Slide 2–3 with their scale / change / stop rules.

## Evidence

- Test report: [`growth-center/tests/TEST_REPORT.md`](growth-center/tests/TEST_REPORT.md)
- Chatbot evaluation (real model, 3 runs per question): the original **65/66** run is kept as is; the final release scored **75/75** on 25 questions ([`growth-center/tests/live_eval_gpt-6.1-terra_pr2.md`](growth-center/tests/live_eval_gpt-6.1-terra_pr2.md)).
- How the strategy was debated and revised: [`debate/ARENA-3.md`](debate/ARENA-3.md) (Claude vs Codex).
