import { useState } from 'react';
import { EDGE_API, request, useObservation } from '../hooks/useDemoApi';
import { ErrorNotice, number, Signal } from './DemoUi';

const defaults = { blur: 0, noise: 0, brightness: 0, latency: 0 };
const controls = [
  ['blur', 'Defocus blur', 100, '%'],
  ['noise', 'Sensor noise', 100, '%'],
  ['brightness', 'Lighting reduction', 100, '%'],
  ['latency', 'Processing delay', 2000, 'ms'],
];
const phaseLabels = {
  healthy: 'Healthy', qualifying: 'Confirming', active: 'Active',
  recovering: 'Checking recovery', rechecking: 'Engineer recheck',
};
const alertLabels = {
  opened: 'OPENED', changed: 'CHANGED', reminder: 'REMINDER',
  recovered: 'RECOVERED', engineer_recheck: 'RECHECK',
};

function validateInspection(snapshot) {
  if (typeof snapshot?.boot_id !== 'string' || typeof snapshot.edge_id !== 'string' || !Array.isArray(snapshot.model_events) ||
      !Array.isArray(snapshot.alert_events) || !Array.isArray(snapshot.alert_states) ||
      !Array.isArray(snapshot.control_events)) {
    throw new Error('Edge inspection interface needs the current alert-state-machine version');
  }
}

function duration(value) {
  if (!Number.isFinite(value)) return '—';
  return value >= 60 ? `${number(value / 60, 1)} min` : `${number(Math.max(0, value), 1)} s`;
}

function LogTerminal({ kind, bootId, events, capacity, matches, categoryLabels }) {
  const [paused, setPaused] = useState(null);
  const [hiddenIds, setHiddenIds] = useState(new Set());
  const [filter, setFilter] = useState('all');
  const isModel = kind === 'model';
  const view = matches ? paused || events : [];
  const entries = view.filter(event => !hiddenIds.has(event.id) && (filter === 'all' ||
    (isModel ? (filter === 'defects' ? event.defect === true : event.type === 'inference_error') : event.category === filter)));
  const title = isModel ? 'Model outputs' : 'Noise alerts';

  return <section className={`inspection-log-section inspection-log-section--${kind}`} aria-label={`${title} terminal`}>
    <div className="section-heading console-toolbar">
      <div><div className="eyebrow">{isModel ? 'EVERY INSPECTION' : 'CONFIRMED LIFECYCLE EVENTS'}</div><h3>{title}</h3>
        <p className="small muted">Newest first · latest {capacity ?? '—'} entries · {paused ? 'View paused; capture continues' : 'Following edge events'}</p>
      </div>
      <div className="console-actions">
        <label>{isModel ? 'Model filter' : 'Alert category'} <select value={filter} onChange={event => setFilter(event.target.value)}>
          <option value="all">{isModel ? 'All model results' : 'All categories'}</option>
          {isModel ? <><option value="defects">Defects only</option><option value="errors">Inference errors</option></> :
            Object.entries(categoryLabels).map(([category, label]) => <option value={category} key={category}>{label}</option>)}
        </select></label>
        <button type="button" className="button button--small" disabled={!matches}
          onClick={() => setPaused(paused ? null : events)}>{paused ? `Resume ${isModel ? 'model' : 'alerts'}` : `Pause ${isModel ? 'model' : 'alerts'}`}</button>
        <button type="button" className="button button--small" disabled={!matches}
          onClick={() => setHiddenIds(new Set(view.map(event => event.id)))}>Clear {isModel ? 'model' : 'alerts'} view</button>
      </div>
    </div>
    <div className="inspection-terminal" role="log" aria-live="off" aria-label={isModel ? 'Per-frame model outputs' : 'Noise alert events'} tabIndex="0">
      {!entries.length && <p className="muted">{!matches ? 'Waiting for the selected local edge.' : isModel ?
        'No matching model results in this view.' : 'No alert events in this view. Category states below show what is being observed.'}</p>}
      {entries.slice().reverse().map(event => <div className={`terminal-entry terminal-entry--${event.type}`} key={`${bootId}:${event.id}`}>
        <time dateTime={event.at}>{new Date(event.at).toLocaleTimeString()}</time>
        <strong>{isModel ? event.type === 'inference_error' ? 'ERROR' : event.defect ? 'DEFECT' : 'FRAME' : alertLabels[event.type] || event.type}</strong>
        <span>{isModel ? <>
          #{event.frame_index} seq={event.sequence_number} {event.message}
          {' · '}score={number(event.anomaly_score, 3)} · inference={number(event.inference_time_ms, 1)}ms · {event.admitted ? 'queued' : 'QUEUE REJECTED'}
          <span className="terminal-details">Processing={number(event.processing_time_ms, 1)}ms · applied: {controls.map(([key, , , unit]) =>
            `${key}=${number((event.settings?.[key] || 0) * (unit === '%' ? 100 : 1))}${unit}`).join(' ')}</span>
        </> : <>
          <b>{categoryLabels[event.category] || event.category}</b> · {event.message}
          <span className="terminal-details">Measured {number(event.value, 2)} {event.unit}
            {event.previous_value != null && ` · previously ${number(event.previous_value, 2)} ${event.unit}`}
            {event.frame_index != null && ` · frame #${event.frame_index}`}</span>
        </>}</span>
      </div>)}
    </div>
    <p className="small muted">{isModel ? 'Model results remain per frame. Degradation alerts appear in their own terminal.' :
      'Clear view only hides log entries. It does not resolve a condition or cancel its cooldown.'}</p>
  </section>;
}

function AlertState({ state, available, resolving, requestPending, onResolve }) {
  const stale = !available || state.stale;
  const actionable = ['active', 'recovering'].includes(state.phase) && state.last_event_id;
  const config = state.config || {};
  return <article className={`inspection-alert-state inspection-alert-state--${stale ? 'stale' : state.phase}`}>
    <div className="section-heading"><h4>{state.label}</h4><span className={`tag ${!stale && state.phase === 'healthy' ? 'tag--good' : ''}`}>
      {stale ? 'Unknown / stale' : phaseLabels[state.phase] || state.phase}
    </span></div>
    <p className="inspection-alert-value">{number(state.value, 2)} <span className="small muted">{state.unit}{stale ? ' · last observed' : ''}</span></p>
    <dl className="inspection-alert-timers">
      <div><dt>Cooldown remaining</dt><dd>{duration(state.cooldown_remaining_seconds)}</dd></div>
      <div><dt>Confirmation remaining</dt><dd>{duration(state.confirmation_remaining_seconds)}</dd></div>
      <div><dt>Recovery remaining</dt><dd>{duration(state.recovery_remaining_seconds)}</dd></div>
    </dl>
    <details className="inspection-alert-policy"><summary>Configured policy</summary>
      <p>Trigger {config.direction === 'below' ? '<' : '>'} {number(config.threshold, 2)} {state.unit};
        clear {config.direction === 'below' ? '≥' : '≤'} {number(config.clear_threshold, 2)} {state.unit}.</p>
      <p>Confirm for {duration(config.confirmation_seconds)} within ±{number(config.stability_percent, 2)}%.
        Significant change: &gt;{number(config.change_percent, 2)}%. Cooldown: {duration(config.cooldown_seconds)}.</p>
      <p>Recovery: {duration(config.recovery_seconds)}. Observation gap limit: {duration(config.max_sample_gap_seconds)}.
        Relative bands use a minimum reference of {number(config.value_floor, 2)} {state.unit}.</p>
    </details>
    <button className="button button--small" type="button" disabled={!available || stale || !actionable || requestPending || state.phase === 'rechecking'}
      onClick={() => onResolve(state)}>{resolving ? 'Requesting recheck…' : state.phase === 'rechecking' ? 'Recheck running' : 'Resolve / recheck'}</button>
  </article>;
}

export default function InspectionConsole({ selectedEdgeId, localEdgeId }) {
  const observation = useObservation(`${EDGE_API}/api/demo/inspection`, 1000, validateInspection);
  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [resolving, setResolving] = useState(null);
  const [error, setError] = useState(null);
  const snapshot = observation.data;
  const values = draft || Object.fromEntries(Object.keys(defaults).map(key => [key, snapshot?.settings?.[key] ?? 0]));
  const matches = Boolean(snapshot && (!selectedEdgeId || selectedEdgeId === snapshot.edge_id) &&
    (!localEdgeId || localEdgeId === snapshot.edge_id));
  const available = matches && !observation.error;
  const states = matches ? snapshot.alert_states : [];
  const categoryLabels = Object.fromEntries(states.map(state => [state.category, state.label]));
  const receipt = matches ? snapshot.control_events.at(-1) : null;

  async function apply(settings) {
    setBusy(true);
    setError(null);
    try {
      await request(`${EDGE_API}/api/demo/degradation`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(settings),
      });
      setDraft(settings);
      await observation.refresh();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  async function resolve(state) {
    setResolving(state.category);
    setError(null);
    try {
      await request(`${EDGE_API}/api/demo/alerts/resolve`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category: state.category, event_id: state.last_event_id }),
      });
      await observation.refresh();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setResolving(null);
    }
  }

  return <section className="panel inspection-console" aria-label="Inspection controls and logs">
    <div className="section-heading">
      <div><div className="eyebrow">CONTROL & OBSERVE</div><h2>Inject degradation. Inspect each result.</h2></div>
      <Signal poll={observation} label="Inspection events" />
    </div>
    <p className="small muted">Controls affect only the connected local edge ({snapshot?.edge_id || 'awaiting connection'}).
      Settings apply to subsequent frames and override backend degradation until the edge restarts.
      Model outputs and confirmed degradation alerts have separate terminals.</p>
    {!matches && snapshot && <p className="notice notice--warning">Select {snapshot.edge_id} to control and view its local inspection logs. Other nodes are not controlled here.</p>}
    <ErrorNotice error={observation.error} /><ErrorNotice error={error} />
    <form onSubmit={event => { event.preventDefault(); apply(values); }}>
      <fieldset disabled={!available || busy} className="degradation-controls">
        <legend>Degradation settings</legend>
        {controls.map(([key, label, max, unit]) => {
          const percent = unit === '%';
          return <label key={key} className="degradation-control">
            <span>{label} <output>{number(percent ? values[key] * 100 : values[key])}{unit}</output></span>
            <input type="range" min="0" max={max} step={percent ? 5 : 100}
              value={percent ? values[key] * 100 : values[key]}
              onChange={event => setDraft({ ...values, [key]: Number(event.target.value) / (percent ? 100 : 1) })} />
          </label>;
        })}
        <div className="console-actions">
          <button className="button button--primary" type="submit">{busy ? 'Applying…' : 'Apply degradation'}</button>
          <button className="button" type="button" onClick={() => apply(defaults)}>Reset degradation</button>
        </div>
      </fieldset>
    </form>
    {matches && <p className="small mono">Edge settings: {controls.map(([key, label, , unit]) =>
      `${label} ${number((snapshot.settings?.[key] || 0) * (unit === '%' ? 100 : 1))}${unit}`).join(' · ')}</p>}
    {receipt && <p className="small muted inspection-control-receipt" role="status">Latest control receipt · {new Date(receipt.at).toLocaleTimeString()} · {receipt.message}</p>}

    <LogTerminal key={`model:${snapshot?.boot_id}`} kind="model" bootId={snapshot?.boot_id}
      events={matches ? snapshot.model_events : []} capacity={snapshot?.model_capacity}
      matches={matches} categoryLabels={categoryLabels} />

    <LogTerminal key={`alerts:${snapshot?.boot_id}`} kind="alerts" bootId={snapshot?.boot_id}
      events={matches ? snapshot.alert_events : []} capacity={snapshot?.alert_capacity}
      matches={matches} categoryLabels={categoryLabels} />
    <p className="small muted">Each degradation category confirms stable measurements before notifying and has its own cooldown.
      Resolve / recheck ends that cooldown and checks fresh frames. A persistent fault can alert again after confirmation;
      recovery requires measured healthy observations.</p>
    {matches && <div className="inspection-alert-states" aria-label="Degradation state machines">
      {states.map(state => <AlertState key={state.category} state={state} available={available}
        resolving={resolving === state.category} requestPending={Boolean(resolving)} onResolve={resolve} />)}
    </div>}
    <p className="small muted">These edge logs and state machines are held in memory and reset when the edge restarts.
      Backend incident records below have their own persistence and lifecycle.</p>
  </section>;
}
