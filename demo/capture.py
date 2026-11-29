"""Drive headless Chrome over the DevTools protocol through the demo script on the live app; save one PNG per step."""
import asyncio, base64, json, os, subprocess, sys, tempfile, time, urllib.request

import websockets

URL = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PORT = 9339
prof = tempfile.mkdtemp(prefix="demo-chrome-")
chrome = subprocess.Popen(["google-chrome", "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
                           "--window-size=1600,900", "--hide-scrollbars", "--force-device-scale-factor=1", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(50):
    try:
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
        page = next(t for t in targets if t["type"] == "page")
        break
    except Exception:
        time.sleep(0.2)

N = 0
captions = []


async def main():
    global N
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50_000_000) as ws:
        mid = 0

        async def cmd(method, **params):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == mid:
                    if "error" in m:
                        raise RuntimeError(m["error"])
                    return m.get("result", {})

        async def js(expr):
            r = await cmd("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
            return r.get("result", {}).get("value")

        async def shot(caption):
            global N
            N += 1
            r = await cmd("Page.captureScreenshot", format="png")
            p = os.path.join(OUT, f"{N:02d}.png")
            open(p, "wb").write(base64.b64decode(r["data"]))
            captions.append(caption)
            print(f"{N:02d} {caption}", flush=True)

        async def wait_for(expr, timeout=120):
            t = time.time()
            while time.time() - t < timeout:
                if await js(expr):
                    return True
                await asyncio.sleep(0.5)
            return False

        busy = "!!document.querySelector('#chat-log .msg.assistant:last-child .steps')"

        async def ask(q, mid_caption=None, caption=None):
            await js(f"(() => {{ const i = document.querySelector('#chat-input'); i.value = {json.dumps(q)}; document.querySelector('#chat-form').requestSubmit(); return 1; }})()")
            if mid_caption:
                await wait_for("!!document.querySelector('#chat-log .msg.assistant:last-child .steps .step')", 60)
                await shot(mid_caption)
            await asyncio.sleep(1)
            await wait_for(f"!{busy}", 180)
            await asyncio.sleep(1.5)
            await js("document.querySelector('#chat-log').scrollTop = 1e9")
            if caption:
                await shot(caption)

        async def tab(name):
            await js(f"document.querySelector('#tabs [data-tab=\"{name.lower()}\"]').click()")  # data-tab: the label gains a count badge
            await asyncio.sleep(3)

        await cmd("Page.enable")
        await cmd("Emulation.setDeviceMetricsOverride", width=1600, height=900, deviceScaleFactor=1, mobile=False)
        await cmd("Page.navigate", url=URL)
        await wait_for("!!document.querySelector('.kpi, .card, h2')", 60)
        await asyncio.sleep(4)
        await shot("Overview: 2,050 verified attendees vs a 2,200 goal. Every number is tagged fact, assumption or projection.")

        await ask("Which campaigns should we scale or cut, and why?",
                  "Ask the AI analyst. While it works, you see each tool it runs on the live data.",
                  "It answers from the same calculations as the dashboard, and labels the cut rule as an assumption.")
        await ask("Is Paid Social's low show rate about timing?", None,
                  "Follow-up: timing doesn't explain it. It calls this an association, not proof of cause.")
        await ask("Which age group attends most?", None, "When the data can't answer, it says so: there is no age field.")
        await ask("Draft a task for Arjun Verma to switch Paid Social to retargeting only.", None,
                  "It drafts a task with the evidence. Nothing is created until you confirm.")
        await ask("What happens if I confirm it?", None, "A question isn't a yes: the server refuses to create anything.")
        await js("document.querySelector('[data-confirm]') && document.querySelector('[data-confirm]').click()")
        await asyncio.sleep(3)
        await js("document.querySelector('#chat-log').scrollTop = 1e9")
        await shot("Press Confirm: the task is saved, marked AI.")

        await tab("Tasks")
        await shot("Tasks: the AI task, plus the Slide 2-3 plan as proposed tasks (not yet accepted).")
        await js("document.querySelector('[data-accept]').click()")
        await asyncio.sleep(3)
        await shot("Accept a proposed task and it moves to To do.")

        await tab("Campaigns")
        await shot("Campaigns before the edit: Paid Social costs Rs 274 per attendee.")
        await js("""(async () => {  // the same path as saving the Edit data dialog, so the 'what moved' banner appears
            const t = await (await fetch('/api/tables/daily_marketing?campaign_id=C02&limit=1')).json();
            const r = t.rows[0];
            await trackChange('You changed marketing spend in Daily Marketing (spend per day)', () => api('/api/tables/daily_marketing/' + r._rowid,
                {method: 'PATCH', body: {marketing_spend_inr: r.marketing_spend_inr + 93000}}));
            await loadMeta();
            return 1; })()""")
        await tab("Data")
        await shot("Change the data: Rs 93,000 added to one Paid Social day. A banner lists what it moved.")
        await tab("Campaigns")
        await shot("The dashboard recomputes at once: Paid Social now costs Rs 547 per attendee.")
        await ask("What is Paid Social's cost per attendee now?", None, "The analyst re-checks the live data and gives the new number.")

        await tab("Data")
        await js("window.confirm = () => true; document.querySelector('#d-fresh').click()")
        await asyncio.sleep(4)
        await tab("Overview")
        await shot("Each visitor has a private workspace that survives refreshes and restarts. 'Start a fresh workspace' resets it.")
    json.dump(captions, open(os.path.join(OUT, "captions.json"), "w"), indent=1)


try:
    asyncio.run(main())
finally:
    chrome.terminate()
