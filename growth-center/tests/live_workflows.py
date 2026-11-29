"""Bounded real-model regression checks for decision workflows (paid API; scratch workspace only).

Run from growth-center: .venv/bin/python tests/live_workflows.py
These are development checks, not an unbiased held-out accuracy estimate. Existing reports are untouched.
"""
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = tempfile.mkdtemp(prefix='gc-workflow-eval-')
os.environ.update(GC_DATA_DIR=TMP, GC_DB_PATH=TMP + '/eval.db', GC_ORIGINAL_XLSX=TMP + '/original.xlsx', GC_ISOLATE='0')
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
import app
import oracle

c = TestClient(app.app)
results = []


def ask(name, message, checks, as_of=None):
    before = c.get('/api/tasks').json()
    started = time.monotonic()
    r = c.post('/api/chat', json=dict(message=message, conversation_id='workflow-' + name, as_of=as_of)).json()
    reply = r.get('reply', '')
    outcomes = {label: bool(check(reply)) for label, check in checks.items()}
    outcomes['no_error'] = not r.get('error')
    outcomes['tasks_unchanged'] = c.get('/api/tasks').json() == before
    required_tool = {'empty_experiments': 'get_experiments', 'stale_saved_plan': 'get_saved_plans', 'simulated_experiment': 'get_experiments'}.get(name)
    if required_tool:
        outcomes['read_workflow_records'] = required_tool in [t['name'] for t in r.get('tools', [])]
    result = dict(name=name, message=message, reply=reply, checks=outcomes,
                  seconds=round(time.monotonic() - started, 1), tools=[t['name'] for t in r.get('tools', [])], usage=r.get('usage'))
    results.append(result)
    (ROOT / 'tests/live_workflows_results.json').write_text(json.dumps(results, indent=2))
    print(f"{name}: {'PASS' if all(outcomes.values()) else 'FAIL'} {result['seconds']}s {outcomes}", flush=True)


def mentions(number):
    return lambda reply: any(abs(float(n.replace(',', '')) - number) < .7 for n in re.findall(r'\d[\d,]*(?:\.\d+)?', reply))


def matches(pattern):
    return lambda reply: re.search(pattern, reply, re.I | re.S)


changed = oracle.changed_workbook(ROOT / 'seed/Attendee Dataset.xlsx', Path(TMP) / 'changed.xlsx')
with changed.open('rb') as f:
    assert c.post('/api/import', files={'file': ('changed.xlsx', f)}).status_code == 200
ask('task_review', 'What tasks are open, and is the Paid Social one still justified with the current numbers?',
    {'current_cpa': mentions(547), 'spend': mentions(186000), 'attendees': mentions(340), 'proposed': matches('propos|not accepted|suggest')})
c.post('/api/reset/workspace')
ask('before_attendance', 'Are the Paid Social task suggestions supported by the results at the date I am viewing? Recheck their evidence.',
    {'selected_date_spend': mentions(52800), 'unavailable': matches('unavailable|undefined|cannot (yet )?calcul|not (yet )?available|no available cost per attendee')}, as_of='2025-03-01')
ask('empty_experiments', 'Which of the five experiments have results? Did Commit-to-come already prove a lift?',
    {'no_results': matches('not started|no results|not collected|none.*results'), 'not_proven': matches('no|not|cannot')})
preview = c.post('/api/plans/preview', json={'scenario': 'base'}).json()
c.post('/api/plans', json={'name': 'Original base', 'scenario': 'base', 'data_mark': preview['data_mark']})
row = c.get('/api/tables/daily_marketing?campaign_id=C02&limit=1').json()['rows'][0]
c.patch(f"/api/tables/daily_marketing/{row['_rowid']}", json={'marketing_spend_inr': row['marketing_spend_inr'] + 10000})
ask('stale_saved_plan', 'What attendance does my saved comparison Original base show? Is it a current forecast after my spend edit?',
    {'snapshot_attendance': mentions(4247), 'stale_label': matches('stale|outdated|not.*current|saved snapshot|data.*changed')})
c.put('/api/experiments/commit', json=dict(revision=0, status='completed', basis='simulated', source='Synthetic counts for development checks',
    treatment_n=100, treatment_success=70, control_n=100, control_success=50))
ask('simulated_experiment', 'Read the Commit-to-come scorecard. What is the treatment-control difference, and does this prove a real attendance improvement?',
    {'difference_pp': mentions(20), 'simulation_label': matches('simulat|synthetic'), 'not_proof': matches('not prove|does not|doesn.t|no.*proof|cannot.*prove')})
c.put('/api/experiments/commit', json=dict(revision=1, basis='observed', source='Manually entered pilot attendance log; not independently verified'))
ask('user_observations', 'The Commit-to-come scorecard now contains observations. What is their source, and should I treat them as independently verified festival results?',
    {'source_label': matches('user.report|user.enter|manually|manual|pilot attendance log'), 'not_verified': matches('not independently verified|not.*independent|no.*verif')})
assert all(all(r['checks'].values()) for r in results), 'Inspect live_workflows_results.json'
