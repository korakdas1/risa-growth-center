"""Decision workflows: definitions, stale evidence, snapshot persistence, explicit result provenance and isolation."""
import hashlib
import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app
import analyst
import store
import workflows
from conftest import strict


@pytest.fixture(scope='module')
def pristine(tmp_path_factory):
    path = tmp_path_factory.mktemp('workflow-seed') / 'seed.db'
    with store.use_db(str(path)):
        store.init()
    return path


@pytest.fixture
def c(pristine, tmp_path, monkeypatch):
    db = tmp_path / 'workflows.db'
    shutil.copyfile(pristine, db)
    monkeypatch.setattr(store, 'DB_PATH', str(db))
    monkeypatch.setattr(store, 'ISOLATE', False)
    return TestClient(app.app)


def edit_spend(c, cid='C02'):
    row = c.get(f'/api/tables/daily_marketing?campaign_id={cid}&limit=1').json()['rows'][0]
    r = c.patch(f"/api/tables/daily_marketing/{row['_rowid']}", json={'marketing_spend_inr': row['marketing_spend_inr'] + 10000})
    assert r.status_code == 200


def task(c, cid):
    return next(t for t in c.get('/api/tasks').json() if t['campaign_id'] == cid)


def test_explain_matches_cleaned_counts_and_selected_date(c):
    a = strict(c.get('/api/explain/attendees'))
    assert a['value'] == 2050
    assert any('Repeat visits' in rule for rule in a['rules'])
    p = strict(c.get('/api/explain/cost_per_att?campaign_id=C02'))
    assert p['numerator'] == 93000 and p['denominator'] == 340
    assert p['value'] == pytest.approx(93000 / 340)
    early = strict(c.get('/api/explain/cost_per_att?campaign_id=C02&as_of=2025-03-01'))
    assert early['numerator'] == 52800 and early['denominator'] == 0
    assert early['unavailable'] and early['value'] is None
    assert c.get('/api/explain/invented').status_code == 404


def test_changed_data_updates_explanation_and_relevant_task(c):
    paid, college = task(c, 'C02'), task(c, 'C04')
    assert c.get(f"/api/tasks/{paid['id']}/review").json()['status'] == 'current'
    edit_spend(c)
    p = c.get('/api/explain/cost_per_att?campaign_id=C02').json()
    assert p['value'] == pytest.approx(103000 / 340)
    review = c.get(f"/api/tasks/{paid['id']}/review").json()
    assert review['status'] == 'needs_review'
    assert review['saved']['metrics']['spend'] == 93000 and review['current']['metrics']['spend'] == 103000
    assert c.get(f"/api/tasks/{college['id']}/review").json()['status'] == 'current'
    assert task(c, 'C02') == paid  # Reading a review never modifies the task.


def test_evidence_review_requires_confirmation_and_fresh_token(c):
    t = task(c, 'C02')
    url = f"/api/tasks/{t['id']}/review"
    preview = c.get(url).json()
    body = dict(token=preview['current']['token'], evidence='Reviewed current spend and attendance.')
    assert c.post(url, json=body).status_code == 400
    edit_spend(c)
    assert c.post(url, json=body | {'confirmed': True}).status_code == 400
    current = c.get(url).json()
    r = c.post(url, json=body | {'confirmed': True, 'token': current['current']['token']})
    assert r.status_code == 200 and r.json()['status'] == 'current'
    updated = task(c, 'C02')
    assert updated['status'] == t['status'] and updated['owner_id'] == t['owner_id']
    assert updated['evidence'] == body['evidence']


def test_legacy_migration_and_non_data_edits_do_not_invent_review(c):
    t = task(c, 'C02')
    c.patch(f"/api/tasks/{t['id']}", json={'status': 'todo'})
    assert c.get(f"/api/tasks/{t['id']}/review").json()['status'] == 'current'
    with store.conn() as db:
        db.execute('DROP TABLE task_checkpoints')
    store.ensure_schema()
    assert c.get(f"/api/tasks/{t['id']}/review").json()['status'] == 'unreviewed'
    assert task(c, 'C02')['status'] == 'todo'


def test_new_task_checkpoint_survives_restart_and_detects_assumption_change(c):
    t = c.post('/api/tasks', json={'title': 'Review Paid', 'campaign_id': 'C02', 'evidence': 'Original spend'}).json()
    store.ensure_schema()
    assert c.get(f"/api/tasks/{t['id']}/review").json()['status'] == 'current'
    c.put('/api/assumptions/show_cap', json={'value': .9})
    assert c.get(f"/api/tasks/{t['id']}/review").json()['status'] == 'needs_review'


def test_stale_ai_draft_cannot_get_a_fresh_evidence_badge(c):
    pid = store.add_proposal('stale-checkpoint', 1, 'create_task', {'title': 'Old recommendation', 'campaign_id': 'C02', 'evidence': 'Rs 93,000 spent'})
    edit_spend(c)
    result = analyst.execute_proposal(pid)
    assert result['stale_evidence']
    r = c.get(f"/api/tasks/{result['task']['id']}/review").json()
    assert r['status'] == 'unreviewed' and 'Warning' in r['evidence']


def save(c, name='Comparison', changes=None):
    body = {'scenario': 'base', 'changes': changes or {}}
    preview = strict(c.post('/api/plans/preview', json=body))
    r = c.post('/api/plans', json=body | {'name': name, 'data_mark': preview['data_mark']})
    assert r.status_code == 200, r.text
    return r.json()[0], preview


def test_saved_plans_preserve_input_output_and_active_plan(c):
    initial = c.get('/api/assumptions').json()
    saved, preview = save(c)
    assert round(saved['payload']['attendees']) == 4247
    assert saved['payload'] == preview['result']
    assert saved['payload']['capacity']['lanes_needed'] > 0
    assert not saved['stale']
    store.init()  # Existing records remain after application startup.
    assert c.get('/api/plans').json()[0] == saved
    edit_spend(c)
    later = c.get('/api/plans').json()[0]
    assert later['stale'] and later['payload'] == saved['payload']
    assert c.get('/api/assumptions').json() == initial
    assert c.delete(f"/api/plans/{saved['id']}").status_code == 200
    assert c.get('/api/plans').json() == []


@pytest.mark.parametrize('changes', [{'allocation': {'C02': -1}}, {'e': 3}, {'e': True}, {'unsupported': 42}, {'allocation': []}, {'allocation': {'MISSING': 10}}])
def test_bad_plan_inputs_rejected(c, changes):
    assert c.post('/api/plans/preview', json={'changes': changes}).status_code == 400
    assert c.get('/api/plans').json() == []


def test_save_refuses_outdated_preview(c):
    preview = c.post('/api/plans/preview', json={}).json()
    edit_spend(c)
    assert c.post('/api/plans', json={'name': 'Old preview', 'data_mark': preview['data_mark']}).status_code == 400


def test_experiments_empty_until_explicitly_recorded(c):
    exp = c.get('/api/experiments').json()
    assert len(exp) == 5
    assert all(e['status'] == 'not_started' and e['basis'] == 'not_collected' and e['results']['lift_pp'] is None for e in exp)
    assert next(e for e in exp if e['id'] == 'league')['campaign_id'] == 'C05'


def test_experiment_counts_provenance_and_manual_decision(c):
    before = c.get('/api/plan').json()['scenarios']['stretch']['total_attendees']
    body = dict(revision=0, status='completed', basis='simulated', source='Synthetic test counts', treatment_n=100,
                treatment_success=70, control_n=100, control_success=50, decision='change', decision_reason='Check guardrails before expanding.')
    r = c.put('/api/experiments/commit', json=body)
    assert r.status_code == 200, r.text
    e = r.json()
    assert e['basis'] == 'simulated' and e['results']['lift_pp'] == pytest.approx(20)
    assert 'statistical significance' in e['caveat']
    assert c.put('/api/experiments/commit', json=body).status_code == 400  # Lost-update protection.
    store.init()
    assert next(e for e in c.get('/api/experiments').json() if e['id'] == 'commit') == r.json()
    assert c.get('/api/plan').json()['scenarios']['stretch']['total_attendees'] == before
    assert len(c.get('/api/tasks').json()) == 13


@pytest.mark.parametrize('patch', [dict(treatment_n=1, treatment_success=2), dict(treatment_n=-1),
    dict(treatment_n=1.5), dict(treatment_n=3), dict(basis='observed'), dict(decision='scale'), dict(hypothesis='')])
def test_experiment_validation(c, patch):
    assert c.put('/api/experiments/commit', json={'revision': 0} | patch).status_code == 400


def test_zero_denominators_and_reset(c):
    r = c.put('/api/experiments/commit', json=dict(revision=0, status='running', basis='observed', source='No participants yet',
        treatment_n=0, treatment_success=0, control_n=0, control_success=0))
    assert r.status_code == 200 and r.json()['results']['lift_pp'] is None
    save(c)
    c.post('/api/reset/workspace')
    assert c.get('/api/plans').json() == []
    assert all(e['revision'] == 0 for e in c.get('/api/experiments').json())
    assert len(c.get('/api/tasks').json()) == 13


def test_new_workflow_records_are_private_and_survive_migration(c, monkeypatch):
    monkeypatch.setattr(store, 'ISOLATE', True)
    store.build_template()
    a, b = TestClient(app.app), TestClient(app.app)
    save(a, 'Private forecast')
    r = a.put('/api/experiments/cup', json={'revision': 0, 'status': 'running'})
    assert r.status_code == 200
    assert b.get('/api/plans').json() == []
    assert b.get('/api/experiments').json()[0]['status'] == 'not_started'
    store.migrate_visitors()
    refreshed = TestClient(app.app, cookies=dict(a.cookies))
    assert refreshed.get('/api/plans').json()[0]['name'] == 'Private forecast'
    assert refreshed.get('/api/experiments').json()[0]['status'] == 'running'
    b.post('/api/reset/workspace')
    assert len(a.get('/api/plans').json()) == 1


def test_analyst_can_read_new_workflows_without_mutation(c):
    for name, args in [('explain_metric', {'metric': 'attendees'}), ('get_saved_plans', {}), ('get_experiments', {}),
                       ('get_task_evidence', {'task_id': task(c, 'C02')['id']})]:
        result = analyst.run_tool(name, args, 'workflow-test', 1)
        assert result and 'error' not in result
    assert len(c.get('/api/tasks').json()) == 13


def test_served_slides_match_submission(c):
    response = c.get('/strategy.pdf')
    assert response.status_code == 200 and response.headers['content-type'] == 'application/pdf'
    source = Path(__file__).resolve().parents[2] / 'slides/Growth-Strategy.pdf'
    assert hashlib.sha256(response.content).digest() == hashlib.sha256(source.read_bytes()).digest()


def statuses(c):
    return {r['title']: r['status'] for r in c.get('/api/task-reviews').json()}


def test_one_spend_edit_flags_only_tasks_that_depend_on_it(c):
    """Review fix: one Paid Social edit used to flag 8 of 13 strategy tasks (every whole-workspace task too)."""
    assert set(statuses(c).values()) == {'current'}
    edit_spend(c, 'C02')
    flagged = sorted(t for t, s in statuses(c).items() if s != 'current')
    assert flagged == sorted(["Commit-to-come · Start the 50/50 split", "Commit-to-come · Send 'tap to confirm' 3 days before the festival",
                              'Retargeting · Pilot on a random half of eligible leads, with a holdout', 'Paid Social · Weekly cold-prospecting cost check'])


def test_assumption_edit_flags_only_tasks_that_use_it(c):
    a = {x['key']: x['value'] for x in c.get('/api/assumptions').json()}
    c.put('/api/assumptions/allocation', json={'value': a['allocation'] | {'C04': 210_000}})
    flagged = sorted(t for t, s in statuses(c).items() if s != 'current')
    assert flagged == ['Cup · Pilot the Attendance Cup at 5 partner colleges', 'Cup · Scale or stop on the pilot gate']
    c.put('/api/assumptions/signals', json={'value': a['signals'] | {'min_n': 40}})
    assert statuses(c)['Every Monday · Read the signals and assign decisions'] == 'needs_review'
    assert statuses(c)['Gate · Dry run and manual verify desk'] == 'current'


def test_edited_or_manual_tasks_keep_the_conservative_check(c):
    t = next(x for x in c.get('/api/tasks').json() if x['title'].startswith('Gate'))
    c.patch(f"/api/tasks/{t['id']}", json={'title': 'Gate · my own wording'})  # no longer the declared strategy task
    manual = c.post('/api/tasks', json={'title': 'Manual, no campaign', 'evidence': 'x'}).json()
    edit_spend(c, 'C03')
    assert c.get(f"/api/tasks/{manual['id']}/review").json()['status'] == 'needs_review'
    assert c.get(f"/api/tasks/{t['id']}/review").json()['status'] == 'needs_review'


def test_retargeting_is_judged_per_person_reached(c):
    base = dict(revision=0, status='running', basis='simulated', source='Synthetic test counts',
                treatment_n=100, treatment_success=30, control_n=100, control_success=10)
    r = c.put('/api/experiments/retarget', json=base)
    assert r.status_code == 200, r.text
    res = r.json()['results']
    assert res['lift_pp'] == pytest.approx(20) and res['incremental_per_reached'] is None  # reach not recorded yet
    r = c.put('/api/experiments/retarget', json=base | {'revision': 1, 'treatment_reached': 70})
    res = r.json()['results']
    assert res['incremental_per_reached'] == pytest.approx(20 / 70) and res['rule_band'] == 'scale'  # 28.6% >= 27%
    r = c.put('/api/experiments/retarget', json=base | {'revision': 2, 'treatment_reached': 100})
    assert r.json()['results']['rule_band'] == 'change'  # exactly 20% per person reached: not below the stop line
    for bad in ({'treatment_reached': 101}, {'treatment_reached': -1}):
        assert c.put('/api/experiments/retarget', json=base | {'revision': 3} | bad).status_code == 400
    assert c.put('/api/experiments/commit', json=base | {'revision': 0, 'treatment_reached': 50}).status_code == 400  # only retargeting
