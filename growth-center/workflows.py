"""Inspectable calculations and persistent decisions. All records stay in the visitor's SQLite workspace.

Saved forecasts are immutable snapshots; experiment results are entered by the user, never inferred
from historical data. Task checkpoints track inputs, not the truth of a task's written claims.
"""
import copy
import hashlib
import json

import calc
import services
import store


def packed(value):
    return json.dumps(value, sort_keys=True, default=str, allow_nan=False)


def digest(value):
    return hashlib.sha256(packed(value).encode()).hexdigest()


def explain(metric, campaign_id=None, as_of=None):
    c = services.ctx(as_of)
    f = calc.funnel(c)
    row = f['totals']
    if campaign_id:
        row = next((r for r in f['campaigns'] if r['campaign_id'] == campaign_id), None)
        if row is None:
            raise KeyError('Campaign not found')
    att = row['att'] if campaign_id else row['attendees']
    metrics = {
        'attendees': ('Verified attendees', att, None, 'Count distinct external person IDs with a verified, admitted check-in', 'people'),
        'spend': ('Marketing spend', row['spend'], None, 'Sum posted marketing spend, including negative credits', 'currency'),
        'cost_per_att': ('Cost per attendee', row['spend'], att, 'Net marketing spend ÷ distinct verified attendees', 'currency'),
        'registrations': ('Registrations', row['reg'], None, 'Count distinct external registrants per campaign, then sum campaigns', 'people'),
        'identified': ('Identified people', row['ident'] if campaign_id else row['external_people'], None, 'Count external people identified by the selected date', 'people'),
        'show_rate': ('Show rate', row['att'], row['conf'], 'Campaign-attributed attendees ÷ confirmed registrants', 'percent'),
    }
    if metric not in metrics:
        raise KeyError('Unknown metric')
    label, numerator, denominator, formula, unit = metrics[metric]
    rules = ['Source IDs are deduplicated on import.', 'Only records through the end of the selected date are included.',
             'Staff, internal and test people are excluded from people counts.',
             'Repeat visits count once per person for attendance; walk-ins are included.',
             'Confirmed means the latest registration status effective on that date.']
    if campaign_id:
        rules.append('Attendees use first-touch attribution (People.first_campaign_id), even if a later check-in names another campaign.')
    if metric == 'show_rate':
        rules.append('This is the dashboard funnel ratio. Its attendee numerator is not restricted to the confirmed cohort; use the lead-time analysis for confirmed-cohort attendance.')
    return dict(metric=metric, label=label, unit=unit, basis='fact', as_of=str(c.as_of),
                campaign=c.name(campaign_id) if campaign_id else 'All campaigns', formula=formula,
                numerator=numerator, denominator=denominator,
                value=calc.div(numerator, denominator) if metric in ('cost_per_att', 'show_rate') else numerator,
                unavailable=metric in ('cost_per_att', 'show_rate') and not denominator, rules=rules,
                sources=['Daily Marketing', 'People', 'Registrations', 'Registration History', 'Check-ins'],
                data_mark=store.data_mark())


def checkpoint_context():
    c = services.ctx()
    f = calc.funnel(c)
    records = store.load(['event', 'targets', 'people', 'registrations', 'registration_history', 'checkins', 'daily_marketing', 'interest_engagement'])
    return c, f, store.assumptions(), records


def scoped_assumptions(assumptions, paths):
    """Only the named planning inputs: 'allocation.C04', 'bets#1', 'signals'."""
    out = {}
    for p in paths:
        if '#' in p:
            key, bid = p.split('#')
            out[p] = next((b for b in assumptions.get(key, []) if str(b.get('id')) == bid), None)
        elif '.' in p:
            key, sub = p.split('.', 1)
            out[p] = (assumptions.get(key) or {}).get(sub)
        else:
            out[p] = assumptions.get(p)
    return out


def scoped_records(records, campaigns, tables):
    """Rows of the named whole tables, plus every row tied to the named campaigns (directly or through their people)."""
    people = {p['person_id'] for p in records['people'] if p.get('first_campaign_id') in campaigns}
    return {t: [r for r in rows if t in tables or r.get('campaign_id') in campaigns or r.get('first_campaign_id') in campaigns
                or r.get('person_id') in people] for t, rows in records.items()}


def task_inputs(task):
    """A strategy task's declared inputs (plan_tasks.py), while its title is unchanged. Manual and edited tasks keep the
    conservative default: their campaign's records (or all records) and every planning assumption."""
    import plan_tasks
    if task.get('source') != 'plan':
        return None
    return next((t.get('inputs') for t in plan_tasks.PLAN_TASKS if t['title'] == task.get('title')), None)


def checkpoint(task, context=None):
    c, f, assumptions, records = context or checkpoint_context()
    cid = task.get('campaign_id')
    scope = task_inputs(task)
    r = next((r for r in f['campaigns'] if r['campaign_id'] == cid), None) if cid else f['totals']
    metrics = None if r is None else dict(spend=r['spend'], attendees=r['att'] if cid else r['attendees'],
        cost_per_att=r.get('cost_per_att') if cid else r['blended_cost_per_att'], registrations=r['reg'],
        confirmed=r['conf'], identified=r['ident'] if cid else r['external_people'])
    # Broad record fingerprint: any change in the campaign's data can affect evidence beyond the headline KPIs.
    # A whole-workspace task may depend on any record. Metadata timestamps/task edits do not change this fingerprint.
    if scope is not None:  # a strategy task: only what its evidence and rule depend on
        records = scoped_records(records, set(scope.get('campaigns', [])), set(scope.get('tables', [])))
        assumptions = scoped_assumptions(assumptions, scope.get('assumptions', []))
    elif cid:
        records = scoped_records(records, {cid}, {'event', 'targets'})
    content = dict(campaign_id=cid, metrics=metrics, as_of=str(c.as_of),
                   inputs=digest(records), assumptions=digest(assumptions), text=digest(task.get('evidence') or ''))
    # A strategy task's declared inputs decide its flag; headline totals stay visible in the review but don't trigger it.
    signed = {k: v for k, v in content.items() if k != 'metrics'} if scope is not None else content
    return content | dict(token=digest(signed), captured_at=store.now())


def save_checkpoint(tid, value, connection=None):
    def write(c):
        c.execute('INSERT OR REPLACE INTO task_checkpoints VALUES (?,?)', (tid, packed(value)))
    if connection is not None:
        write(connection)
    else:
        with store.LOCK, store.conn() as c:
            write(c)


def task_review(tid, task=None, context=None):
    task = task or next((t for t in store.tasks() if t['id'] == tid), None)
    if task is None:
        raise KeyError('Task not found')
    with store.conn() as db:
        r = db.execute('SELECT payload FROM task_checkpoints WHERE task_id=?', (tid,)).fetchone()
    old = json.loads(r[0]) if r else None
    current = checkpoint(task, context)
    changed = old is None or old['token'] != current['token']
    return dict(task_id=tid, title=task['title'], evidence=task.get('evidence'), saved=old, current=current,
                status='unreviewed' if old is None else 'needs_review' if changed else 'current',
                note='This checkpoint compares latest campaign records and planning inputs. It does not verify written claims or automatically change the task.')


def task_reviews():
    context = checkpoint_context()
    return [task_review(t['id'], t, context) for t in store.tasks()]


def confirm_review(tid, body):
    if body.get('confirmed') is not True:
        raise ValueError('Review and confirm the evidence update first.')
    with store.LOCK:
        review = task_review(tid)
        if body.get('token') != review['current']['token']:
            raise ValueError('Data or task evidence changed during review. Reopen the comparison before confirming.')
        note = body.get('evidence')
        if not isinstance(note, str) or not note.strip():
            raise ValueError('Add the evidence you reviewed before confirming.')
        store.update_task(tid, {'evidence': note})
        task = next(t for t in store.tasks() if t['id'] == tid)
        save_checkpoint(tid, checkpoint(task))
    return task_review(tid)


def forecast(changes, scenario='stretch', context=None, assumptions=None):
    if scenario not in ('base', 'stretch', 'downside', 'downside+bets'):
        raise ValueError('Unknown scenario')
    if not isinstance(changes, dict) or set(changes) - {'allocation', 'e'}:
        raise ValueError('Saved plans accept campaign allocations and cost escalation (e).')
    A = copy.deepcopy(assumptions or store.assumptions())
    c = context or services.ctx()
    if 'allocation' in changes:
        store.validate_assumption('allocation', changes['allocation'])
        if set(changes['allocation']) - set(c.campaigns):
            raise ValueError('Allocate only to campaigns present in the current records.')
        A['allocation'].update(changes['allocation'])
    if 'e' in changes:
        store._num(changes['e'], 'Cost escalation', 0, 2)
    selected = calc.scenario(A, scenario)
    if 'e' in changes:
        selected['e'] = changes['e']
    p = calc.project(c, A, selected)
    downside_kind = 'downside+bets' if scenario in ('stretch', 'downside+bets') else 'downside'
    down = calc.project(c, A, calc.scenario(A, downside_kind))
    return dict(basis='projection', as_of=str(c.as_of), scenario=scenario,
                attendees=p['total_attendees'], budget=p['budget'], cost_per_att=p['cost_per_att'],
                downside_attendees=down['total_attendees'], downside_e=A['scenarios']['downside']['e'],
                capacity=calc.capacity(c, A, p['total_attendees']), skipped=p['skipped'],
                allocation=A['allocation'], e=selected['e'], assumptions=A)


def saved_plans():
    mark = store.data_mark()
    with store.conn() as c:
        rows = [dict(r) for r in c.execute('SELECT * FROM saved_plans ORDER BY id DESC')]
    return [r | dict(payload=json.loads(r['payload']), stale=r['data_mark'] != mark) for r in rows]


def save_plan(body):
    name = body.get('name')
    if not isinstance(name, str) or not name.strip() or len(name) > 100:
        raise ValueError('Give this plan a name (up to 100 characters).')
    with store.LOCK:
        # Version check ties the preview to the exact data and inputs the user saw.
        if body.get('data_mark') != store.data_mark():
            raise ValueError('Data changed since the preview. Run the comparison again before saving.')
        value = forecast(body.get('changes', {}), body.get('scenario', 'stretch'))
        with store.conn() as c:
            if c.execute('SELECT COUNT(*) FROM saved_plans').fetchone()[0] >= 20:
                raise ValueError('Keep up to 20 saved plans. Delete an old comparison first.')
            cur = c.execute('INSERT INTO saved_plans (name, payload, data_mark, created_at) VALUES (?,?,?,?)',
                            (name.strip(), packed(value), store.data_mark(), store.now()))
            store.bump(c, 'saved_plan', str(cur.lastrowid), {'name': name.strip()})
    return saved_plans()


def delete_plan(pid):
    with store.LOCK, store.conn() as c:
        if not c.execute('DELETE FROM saved_plans WHERE id=?', (pid,)).rowcount:
            raise KeyError('Saved plan not found')
        store.bump(c, 'saved_plan', str(pid), 'deleted')


EXPERIMENTS = [
    dict(id='cup', title='Attendance Cup', campaign_id='C04', owner_id='T03', kind='milestone',
         hypothesis='A college captain and a verified-arrivals competition can expand partner-college capacity.',
         metric='Colleges whose captain lists at least 30 names in the 5-college pilot',
         scale_rule='At least 4 of 5: expand, subject to capacity and cost checks.',
         stop_rule='2 or fewer: stop expansion; 3: revise the offer and repeat the pilot.', timing='Two weeks after pilot launch'),
    dict(id='commit', title='Commit-to-come', campaign_id='C02', owner_id='T04', kind='conversion',
         hypothesis='A plus-one offer and reconfirmation reminder increase verified attendance among confirmed cold-channel registrants.',
         metric='Verified attendees / people originally assigned to each arm (50/50 split)',
         scale_rule='Observed lift at least +8.4 percentage points: consider keeping for the next festival; check uncertainty and guardrails.',
         stop_rule='No positive lift: stop; below +8.4 points: inconclusive. The planned test has limited power.', timing='Attendance measured after the festival'),
    dict(id='league', title='Show-Up League', campaign_id='C05', owner_id='T06', kind='milestone',
         hypothesis='Non-cash squads increase referrals without excessive acquisition costs.',
         metric='Referred people per non-referral registrant, plus cost relative to baseline',
         scale_rule='Referral rate at least 0.25 and cost no more than 1.1× baseline.',
         stop_rule='At or below 0.17: stop; between 0.17 and 0.25: hold budget.', timing='Read at eight weeks to go'),
    dict(id='retarget', title='Paid retargeting', campaign_id='C02', owner_id='T04', kind='conversion', per_reached=True,
         scale_at=0.27, stop_below=0.20,
         hypothesis='Re-engaging eligible unregistered leads produces incremental registrations versus a holdout.',
         metric='Incremental registrations per person reached = (treatment rate − holdout rate) × people assigned to treatment ÷ people reached in treatment. Rates use registered people / people assigned in each arm; record spend in the notes',
         scale_rule='Incremental registrations per person reached at least 27%, with a comparable holdout and cost checks.',
         stop_rule='Below 20% incremental registrations per person reached: stop; 20–27%: narrow the audience.', timing='Two weeks after pilot launch'),
    dict(id='gate', title='Gate-proof entry', campaign_id=None, owner_id=None, kind='milestone',
         hypothesis='A dry run, offline scanners and a manual desk reduce unresolved admissions.',
         metric='Scans per minute per lane and false-denial rate during the dry run',
         scale_rule='At least 4 scans per minute per lane and under 1% false denials; keep the manual desk ready.',
         stop_rule='If false denials exceed 1% in 15 minutes, open the manual desk and investigate.', timing='Dry run seven days before the festival'),
]


def experiment_defaults():
    return [e | dict(status='not_started', basis='not_collected', due_date=None, notes='', source='',
                     decision='pending', decision_reason='', treatment_n=None, treatment_success=None,
                     control_n=None, control_success=None, treatment_reached=None, revision=0) for e in EXPERIMENTS]


def experiments():
    with store.conn() as c:
        saved = {r['id']: json.loads(r['payload']) for r in c.execute('SELECT * FROM experiments')}
    out = []
    for default in experiment_defaults():
        e = saved.get(default['id'], default)
        tn, cn = e.get('treatment_n'), e.get('control_n')
        tr = calc.div(e.get('treatment_success'), tn) if e.get('treatment_success') is not None else None
        cr = calc.div(e.get('control_success'), cn) if e.get('control_success') is not None else None
        rates = dict(treatment_rate=tr, control_rate=cr, lift_pp=100 * (tr - cr) if tr is not None and cr is not None else None)
        if default.get('per_reached'):  # Slide 3's retargeting rule is per person reached, not per person assigned
            reached = e.get('treatment_reached')
            per = (tr - cr) * tn / reached if tr is not None and cr is not None and reached else None
            band = None if per is None else 'scale' if per >= default['scale_at'] else 'stop' if per < default['stop_below'] else 'change'
            rates |= dict(incremental_per_reached=per, rule_band=band)
        out.append(e | dict(results=rates, caveat='Descriptive rates only. These counts do not establish random assignment, independent observations or statistical significance. Decisions are recorded by a person, not applied to the forecast.'))
    return out


def save_experiment(eid, body):
    with store.LOCK:
        existing = next((e for e in experiments() if e['id'] == eid), None)
        if existing is None:
            raise KeyError('Experiment not found')
        if body.get('revision') != existing['revision']:
            raise ValueError('This scorecard changed. Reload it before saving.')
        e = {k: v for k, v in existing.items() if k not in ('results', 'caveat')}
        texts = ('hypothesis', 'metric', 'scale_rule', 'stop_rule', 'timing', 'notes', 'source', 'decision_reason')
        for key in texts:
            if key in body:
                if not isinstance(body[key], str) or len(body[key]) > 4000:
                    raise ValueError(f'{key} must be text of at most 4,000 characters.')
                e[key] = body[key].strip()
        if any(not e[k] for k in ('hypothesis', 'metric', 'scale_rule', 'stop_rule')):
            raise ValueError('Keep a hypothesis, outcome definition, scale rule and stop rule.')
        for key, choices in dict(status=('not_started', 'running', 'completed'), basis=('not_collected', 'observed', 'simulated'),
                                 decision=('pending', 'scale', 'change', 'stop')).items():
            if key in body:
                if body[key] not in choices:
                    raise ValueError(f'Invalid {key}')
                e[key] = body[key]
        for key in ('owner_id', 'due_date'):
            if key in body:
                e[key] = store.validate_task({key: body[key]}, partial=True)[key]
        if 'treatment_reached' in body and not e.get('per_reached') and body['treatment_reached'] is not None:
            raise ValueError('People reached applies only to the retargeting test.')
        for key in ('treatment_n', 'control_n', 'treatment_success', 'control_success', 'treatment_reached'):
            if key in body:
                v = body[key]
                if v is not None and (type(v) is not int or not 0 <= v <= 10000000):
                    raise ValueError('Counts must be whole numbers between 0 and 10,000,000, or blank.')
                e[key] = v
        for arm in ('treatment', 'control'):
            n, s = e.get(arm + '_n'), e.get(arm + '_success')
            if (n is None) != (s is None) or (n is not None and s > n):
                raise ValueError('Each arm needs both counts, with successes no greater than people assigned.')
        if e.get('treatment_reached') is not None and (e.get('treatment_n') is None or e['treatment_reached'] > e['treatment_n']):
            raise ValueError('People reached must be recorded with the treatment counts and cannot exceed people assigned to treatment.')
        has_counts = any(e.get(k) is not None for k in ('treatment_n', 'control_n'))
        if e['status'] == 'not_started' and e['basis'] != 'not_collected':
            raise ValueError('Start the test before recording observed or simulated results.')
        if e['kind'] != 'conversion' and has_counts:
            raise ValueError('Use result notes for this milestone; it is not a conversion-rate test.')
        if has_counts and (e['basis'] == 'not_collected' or e['status'] == 'not_started'):
            raise ValueError('Label the results observed or simulated and start the test before entering counts.')
        if e['basis'] != 'not_collected' and not e['source']:
            raise ValueError('Describe the observation source or how the simulation was made.')
        if e['decision'] != 'pending' and (not e['decision_reason'] or e['basis'] == 'not_collected'):
            raise ValueError('Record labelled evidence and a reason before making a decision.')
        e['revision'] += 1
        e['updated_at'] = store.now()
        with store.conn() as c:
            c.execute('INSERT OR REPLACE INTO experiments VALUES (?,?)', (eid, packed(e)))
            store.bump(c, 'experiment', eid, {'status': e['status'], 'basis': e['basis'], 'decision': e['decision']})
    return next(e for e in experiments() if e['id'] == eid)
