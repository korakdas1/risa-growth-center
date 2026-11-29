// Decision workflows use the same API calculations as the analyst. No model is needed to explain a number.
function evidenceDialog(html) {
  $('#evidence-content').innerHTML = html;
  const d = $('#evidence-dialog');
  if (!d.open) d.showModal();
}
async function showCalculation(metric, campaign) {
  const params = new URLSearchParams({ ...(state.asof ? { as_of: state.asof } : {}), ...(campaign ? { campaign_id: campaign } : {}) });
  const r = await api(`/api/explain/${metric}?${params}`);
  const format = r.unit === 'currency' ? rs : r.unit === 'percent' ? x => pct(x, 1) : n0;
  evidenceDialog(`<h2 id="evidence-title">${esc(r.label)}</h2><p class="sub">${esc(r.campaign)} · through ${esc(r.as_of)} ${tag('fact')}</p>
    <div class="calculation"><strong>${r.unavailable ? 'Unavailable' : format(r.value)}</strong><p>${esc(r.formula)}</p>
    ${r.denominator !== null ? `<p class="formula">${n0(r.numerator)} ÷ ${n0(r.denominator)}${r.unavailable ? ' — no denominator yet' : ` = ${format(r.value)}`}</p>` : ''}</div>
    <h3>How records are counted</h3><ul>${r.rules.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <p class="muted small-text">Source sheets: ${r.sources.map(esc).join(', ')}. Recomputed from your workspace at the selected date.</p>`);
}

function taskReviewBadge(id) {
  const r = state.taskReviews?.[id];
  const label = !r ? 'Compare evidence' : r.status === 'current' ? 'Inputs unchanged' : r.status === 'unreviewed' ? 'No saved checkpoint' : 'Needs evidence review';
  return `<button class="review-link ${r && r.status !== 'current' ? 'needs-review' : ''}" data-review-task="${id}">${label}</button>`;
}

async function reviewTask(id) {
  const r = await api(`/api/tasks/${id}/review`), old = r.saved?.metrics, cur = r.current.metrics;
  const fields = [['spend', 'Marketing spend', rs], ['attendees', 'Verified attendees', n0], ['cost_per_att', '₹ per attendee', rs],
    ['registrations', 'Registrations', n0], ['confirmed', 'Confirmed', n0], ['identified', 'Identified people', n0]];
  evidenceDialog(`<h2 id="evidence-title">Review task evidence</h2><p>${esc(r.title)}</p>
    <p class="muted">${esc(r.note)} Latest records through ${esc(r.current.as_of)}.</p>
    <div class="scroll"><table><caption>Saved checkpoint versus current data</caption><thead><tr><th scope="col" class="l">Metric</th><th scope="col">Saved</th><th scope="col">Current</th></tr></thead><tbody>
    ${fields.map(([k, label, fmt]) => `<tr><th scope="row" class="l">${label}</th><td>${old ? fmt(old[k]) : 'Not recorded'}</td><td>${cur ? fmt(cur[k]) : 'Campaign unavailable'}</td></tr>`).join('')}</tbody></table></div>
    ${r.saved && r.saved.inputs !== r.current.inputs ? '<p class="review-warning">Supporting records changed. Even unchanged totals can hide a change in the underlying audience.</p>' : ''}
    ${r.saved && r.saved.assumptions !== r.current.assumptions ? '<p class="review-warning">Planning assumptions changed; recheck the decision rule.</p>' : ''}
    <form id="review-evidence-form"><label for="review-evidence">Evidence after your review</label><textarea id="review-evidence" required maxlength="4000">${esc(r.evidence || '')}</textarea>
    <p class="muted small-text">Update any outdated claims above. Confirming saves this text and a new input checkpoint; status, owner and deadlines stay as they are.</p>
    <p id="review-error" role="alert"></p><button type="submit">Confirm evidence update</button></form>`);
  $('#review-evidence-form').onsubmit = async e => {
    e.preventDefault();
    const button = $('button', e.currentTarget); button.disabled = true;
    try {
      await api(`/api/tasks/${id}/review`, { method: 'POST', body: { confirmed: true, token: r.current.token, evidence: $('#review-evidence').value } });
      $('#evidence-dialog').close(); toast('Evidence and checkpoint updated'); await refresh();
    } catch (err) { $('#review-error').textContent = err.message; button.disabled = false; }
  };
}

function planPreviewHTML(p) {
  return `<div class="plan-preview"><strong>${n0(p.attendees)} projected attendees</strong><p>${rs(p.budget)} marketing budget · ${rs(p.cost_per_att)} per attendee</p>
    <p class="muted">Downside ${n0(p.downside_attendees)} at e = ${p.downside_e}. Peak day ~${n0(p.capacity.busiest_day_people)}; ${n0(p.capacity.lanes_needed)} lanes needed.</p>
    ${p.skipped.length ? `<p class="review-warning">No projection for: ${p.skipped.map(x => esc(x.campaign)).join(', ')} (no usable cost history).</p>` : ''}
    <button id="save-comparison">Save this comparison</button></div>`;
}

function savedPlansPanel(plans) {
  const selected = state.comparedPlans || plans.slice(0, 3).map(p => p.id);
  const showing = plans.filter(p => selected.includes(p.id));
  const lines = [ ['Records through', p => esc(p.as_of)], ['Projected attendees', p => n0(p.attendees)], ['Marketing budget', p => rs(p.budget)],
    ['₹ per attendee', p => rs(p.cost_per_att)], ['Downside attendees', p => n0(p.downside_attendees)],
    ['Cost escalation (e)', p => f2(p.e)], ['Busiest day', p => n0(p.capacity.busiest_day_people)],
    ['Entry lanes needed', p => n0(p.capacity.lanes_needed)], ['Venue fit', p => p.capacity.fits == null ? 'Capacity not supplied' : p.capacity.fits ? 'Within capacity' : 'Exceeds capacity'] ];
  return `<section class="panel saved-plans" id="saved-plans"><h3>Saved plan comparisons ${tag('projection')}</h3>
    <p class="muted small-text">Snapshots preserve the inputs and results you saved. Choose up to four. Data changes never silently rewrite a saved plan.</p>
    ${plans.length ? `<div class="plan-choices">${plans.map(p => `<div><label><input type="checkbox" data-compare-plan="${p.id}" ${selected.includes(p.id) ? 'checked' : ''}> ${esc(p.name)}</label>
      <button class="link" data-delete-plan="${p.id}" aria-label="Delete ${esc(p.name)}">Delete</button></div>`).join('')}</div>
    ${showing.length ? `<div class="scroll"><table><thead><tr><th scope="col" class="l">Measure</th>${showing.map(p => `<th scope="col">${esc(p.name)}<br><span class="muted small-text">${esc(p.created_at.slice(0, 10))} · ${esc(p.payload.scenario)}</span>${p.stale ? '<br><span class="review-warning">Data or assumptions changed</span>' : ''}</th>`).join('')}</tr></thead>
    <tbody>${lines.map(([label, value]) => `<tr><th scope="row" class="l">${label}</th>${showing.map(p => `<td>${value(p.payload)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : '<p>Select a saved plan to compare.</p>'}
    <details><summary>Saved allocations and assumptions</summary>${showing.map(p => `<h4>${esc(p.name)}</h4><pre class="saved-inputs">${esc(JSON.stringify(p.payload.assumptions, null, 2))}</pre>`).join('')}</details>`
    : '<p>No saved plans yet. Preview an allocation above, then save it with a name such as “₹3L budget”.</p>'}</section>`;
}

function perReachedHTML(e) {  // the retargeting rule on Slide 3 is per person reached, so that is the headline number
  const r = e.results, band = { scale: 'at or above the 27% scale rule', change: 'between the 20% stop and 27% scale rules', stop: 'below the 20% stop rule' };
  return r.incremental_per_reached == null
    ? `<p class="review-warning">Add people reached in treatment to compare with the 27% / 20% rules.</p><p class="muted">Per person assigned: ${r.lift_pp.toFixed(1)} percentage points</p>`
    : `<p><strong>${pct(r.incremental_per_reached, 1)} incremental registrations per person reached</strong> (${n0(e.treatment_reached)} reached): ${band[r.rule_band]} ${tag('assumption')}</p>
       <p class="muted">Per person assigned: ${r.lift_pp.toFixed(1)} percentage points</p>`;
}
function experimentCard(e) {
  const result = e.results;
  const labels = { not_started: 'Not started', running: 'Running', completed: 'Completed', not_collected: 'No results collected', observed: 'User-recorded observations', simulated: 'Simulated results' };
  const taskCount = (state.experimentTasks || []).filter(t => t.campaign_id === e.campaign_id && e.campaign_id).length;
  return `<article class="panel experiment-card"><div class="experiment-head"><h3>${esc(e.title)}</h3><span class="chip none">${labels[e.status]}</span></div>
    <p class="hypothesis">${esc(e.hypothesis)}</p><dl><dt>Measure</dt><dd>${esc(e.metric)}</dd><dt>Scale rule <span class="tag assumption">assumption</span></dt><dd>${esc(e.scale_rule)}</dd><dt>Change / stop</dt><dd>${esc(e.stop_rule)}</dd>
    <dt>Owner / checkpoint</dt><dd>${esc(state.meta.owners[e.owner_id] || 'Unassigned')} · ${esc(e.due_date || e.timing)}</dd></dl>
    <div class="experiment-results"><strong>${labels[e.basis]}</strong>
    ${result.lift_pp == null ? `<p class="muted">${e.basis === 'not_collected' ? 'Record the test results when available. Historical records do not populate this scorecard.' : 'No paired conversion counts. Review the result notes below.'}</p>` :
      `<p>Treatment ${n0(e.treatment_success)} / ${n0(e.treatment_n)} (${pct(result.treatment_rate, 1)}) · Control ${n0(e.control_success)} / ${n0(e.control_n)} (${pct(result.control_rate, 1)})</p>${e.per_reached ? perReachedHTML(e) : `<p><strong>${result.lift_pp.toFixed(1)} percentage-point difference</strong></p>`}`}
    ${e.notes ? `<p>${esc(e.notes)}</p>` : ''}${e.source ? `<p class="muted">Source: ${esc(e.source)}</p>` : ''}
    <p class="muted small-text">${esc(e.caveat)}</p></div>
    <p><strong>Recorded decision: ${esc(e.decision)}</strong>${e.decision_reason ? ` — ${esc(e.decision_reason)}` : ''}</p>
    <div class="toolbar"><button class="ghost" data-edit-experiment="${e.id}">Edit scorecard</button><button class="link" data-experiment-task="${e.id}">Create follow-up task</button>${taskCount ? `<button class="link" data-experiment-tasks="${esc(e.campaign_id)}">${taskCount} campaign tasks</button>` : ''}</div></article>`;
}

V.experiments = async () => {
  const [experiments, tasks] = await Promise.all([api('/api/experiments'), api('/api/tasks')]);
  state.experiments = experiments; state.experimentTasks = tasks;
  return `<h2>Experiments</h2><p class="sub">The five bets from the strategy, with their test protocol and next decision. Results are entered separately from the historical workbook and never change the forecast automatically. These are the latest saved scorecards; the historical date filter applies to campaign analytics.</p>
    <a href="/strategy.pdf#page=3" target="_blank" rel="noopener">View Slide 3: signals and decisions</a>
    <div class="experiment-grid">${experiments.map(experimentCard).join('')}</div>`;
};

async function editExperiment(id, draft = null, error = '') {
  const e = { ...state.experiments.find(e => e.id === id), ...(draft || {}) };
  const fields = [ { k: 'hypothesis', l: 'Hypothesis', type: 'textarea' }, { k: 'metric', l: 'Outcome and denominator', type: 'textarea' },
    { k: 'scale_rule', l: 'Scale rule (assumption)', type: 'textarea' }, { k: 'stop_rule', l: 'Change / stop rule', type: 'textarea' },
    { k: 'owner_id', l: 'Owner', type: 'select', options: ownerOpts() }, { k: 'due_date', l: 'Next checkpoint date', type: 'date' },
    { k: 'status', l: 'Status', type: 'select', options: [['not_started', 'Not started'], ['running', 'Running'], ['completed', 'Completed']] },
    { k: 'basis', l: 'Result source', type: 'select', options: [['not_collected', 'No results collected'], ['observed', 'User-recorded observations'], ['simulated', 'Simulated results']] } ];
  if (e.kind === 'conversion') fields.push(...[
    ['treatment_n', 'People assigned to treatment'], ['treatment_success', 'Treatment successes'], ['control_n', 'People assigned to control'], ['control_success', 'Control successes']
  ].map(([k, l]) => ({ k, l, type: 'number' })), ...(e.per_reached ? [{ k: 'treatment_reached', l: 'People reached in treatment', type: 'number' }] : []));
  fields.push({ k: 'notes', l: 'Results and guardrails', type: 'textarea' }, { k: 'source', l: 'Observation source or simulation method', type: 'textarea' },
    { k: 'decision', l: 'Your decision (does not change the forecast)', type: 'select', options: [['pending', 'Pending'], ['scale', 'Scale'], ['change', 'Change'], ['stop', 'Stop']] },
    { k: 'decision_reason', l: 'Reason for your decision', type: 'textarea' });
  const values = await modal(`${error ? error + ' — ' : ''}Test scorecard: ${e.title}`, fields, e);
  if (!values) return;
  for (const key of ['treatment_n', 'treatment_success', 'control_n', 'control_success', 'treatment_reached']) if (key in values) values[key] = values[key] === '' ? null : Number(values[key]);
  try { await api(`/api/experiments/${id}`, { method: 'PUT', body: { ...values, revision: e.revision } }); }
  catch (err) {
    // Keep entered values on validation errors. A revision conflict requires a fresh scorecard.
    if (err.message.includes('Reload')) { await refresh(); throw err; }
    return editExperiment(id, { ...e, ...values }, err.message);
  }
  toast('Scorecard saved'); await refresh();
}

document.addEventListener('click', async event => {
  const b = event.target.closest('button'); if (!b) return;
  try {
    if (b.dataset.explain) await showCalculation(b.dataset.explain, b.dataset.explainCampaign);
    if (b.dataset.reviewTask) await reviewTask(Number(b.dataset.reviewTask));
    if (b.id === 'save-comparison') {
      if (!state.planPreview) throw new Error('Preview the plan again first.');
      const preview = state.planPreview;
      const name = await modal('Save plan comparison', [{ k: 'name', l: 'Plan name', req: true }]);
      if (!name) return;
      await api('/api/plans', { method: 'POST', body: { ...preview, name: name.name } });
      state.comparedPlans = null; toast('Plan snapshot saved'); await refresh();
    }
    if (b.dataset.deletePlan && confirm('Delete this saved comparison? Your active plan stays unchanged.')) {
      await api(`/api/plans/${b.dataset.deletePlan}`, { method: 'DELETE' }); await refresh();
    }
    if (b.dataset.editExperiment) await editExperiment(b.dataset.editExperiment);
    if (b.dataset.experimentTasks) { state.taskFilter = { campaign_id: b.dataset.experimentTasks }; go('tasks'); }
    if (b.dataset.experimentTask) {
      const e = state.experiments.find(e => e.id === b.dataset.experimentTask);
      await taskForm({ title: `${e.title}: ${e.decision === 'pending' ? 'review test results' : e.decision}`, campaign_id: e.campaign_id,
        owner_id: e.owner_id, due_date: e.due_date, evidence: `Experiment ${e.title}; source: ${e.basis}. ${e.notes || 'No result notes.'} Decision: ${e.decision}. ${e.decision_reason}` });
    }
  } catch (error) { toast(error.message); }
});
document.addEventListener('change', event => {
  if (!event.target.matches('[data-compare-plan]')) return;
  const choices = [...document.querySelectorAll('[data-compare-plan]:checked')].map(x => Number(x.dataset.comparePlan));
  if (choices.length > 4) { event.target.checked = false; toast('Compare up to four plans at once.'); return; }
  state.comparedPlans = choices;
  $('#saved-plans').outerHTML = savedPlansPanel(state.savedPlans);
});
startApp().catch(error => { $('#main').textContent = `Could not load: ${error.message}. Refresh to try again.`; });
