import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { API_BASE } from '../hooks/useForgeApi';
import { useDemoStatus, useBackendObservation, useEdgeFleet } from '../hooks/useDemoApi';
import { PageHeading, Stat, Signal, ErrorNotice, number } from '../components/DemoUi';
import InspectionConsole from '../components/InspectionConsole';

export default function DiagnosticPage() {
  const { pipelineId } = useParams();
  const navigate = useNavigate();
  const fleet = useEdgeFleet();
  const edge = useDemoStatus();
  const latest = useBackendObservation('/api/metrics/latest');
  const history = useBackendObservation('/api/metrics?source_id=1&limit=60');
  const incidents = useBackendObservation('/api/incidents?limit=20');

  const [streamFailed, setStreamFailed] = useState(false);
  const [streamNonce, setStreamNonce] = useState(0);
  const [selected, setSelected] = useState(null);

  const nodes = Array.isArray(fleet.data) ? fleet.data : [];

  // Match active node by edge_id from URL params or default to first active node
  const activeNode = nodes.find(n => n.edge_id === pipelineId)
    || nodes[0]
    || null;

  const activeEdgeId = activeNode?.edge_id || (pipelineId && pipelineId !== 'pcb1-visa' ? pipelineId : null);
  const sourceLabel = activeNode?.source_id || edge.data?.source_id || (pipelineId ? pipelineId : 'Inspection source');

  const data = activeNode || edge.data;
  const metric = latest.data?.frame_metric;
  const chart = (history.data || []).slice().reverse().map(row => ({ ...row, time: new Date(row.created_at).toLocaleTimeString([], { hour12: false }) }));

  const handleSelectNode = (nodeId) => {
    navigate(`/diagnostics/${encodeURIComponent(nodeId)}`);
    setStreamFailed(false);
    setStreamNonce(Date.now());
  };

  return <>
    <PageHeading eyebrow="LIVE INSPECTION" title="Watch the line. Understand the signal.">The latest inspection stream, optical measurements, and attributed incidents from the active pipeline.</PageHeading>
    <div className="signal-row">
      <Signal poll={fleet} label={`Fleet (${nodes.length} nodes)`} />
      <Signal poll={edge} label="Edge node" />
      <Signal poll={latest} label="Backend metrics" />
      <span className="muted">Backend measurements pause when sync is disconnected.</span>
    </div>
    <ErrorNotice error={edge.error} />
    <ErrorNotice error={latest.error} />

    {nodes.length > 1 && (
      <div className="node-switcher">
        <span className="small muted">SWITCH NODE:</span>
        {nodes.map(n => (
          <button
            key={n.edge_id}
            type="button"
            className={`node-switcher-btn ${n.edge_id === activeEdgeId ? 'is-active' : ''}`}
            onClick={() => handleSelectNode(n.edge_id)}
          >
            <span className="status-dot" style={{ background: n.status === 'active' ? '#62d5bf' : '#d29922' }} />
            {n.edge_id} <span className="muted">({n.source_id})</span>
          </button>
        ))}
      </div>
    )}

    <div className="inspection-grid">
      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>Inspection stream</h2>
            {activeEdgeId && <p className="small muted mono" style={{ marginTop: '2px' }}>Node: {activeEdgeId}</p>}
          </div>
          <span className="tag tag--good">{sourceLabel}</span>
        </div>
        <div className="inspection-stream">
          {!streamFailed ? (
            <img
              src={`${API_BASE}/api/stream/live?${activeEdgeId ? `edge_id=${encodeURIComponent(activeEdgeId)}&` : ''}t=${streamNonce}`}
              alt="Latest inspection stream relayed by backend; frames may pause during a sync outage"
              onError={() => setStreamFailed(true)}
            />
          ) : (
            <div className="image-empty">
              <h3>Stream unavailable</h3>
              <p>The backend has not supplied a readable stream for this edge node.</p>
              <button className="button" onClick={() => { setStreamFailed(false); setStreamNonce(Date.now()); }}>
                Retry stream
              </button>
            </div>
          )}
        </div>
        <p className="small muted">Backend-relayed preview. During a sync outage the last frame can remain visible; use independent edge telemetry to check capture activity.</p>
      </section>

      <div className="inspection-stats">
        <Stat
          label="Edge capture rate"
          value={data?.fps == null ? '—' : `${number(data.fps, 1)} FPS`}
          detail={activeNode ? `Reporting on ${activeNode.edge_id}` : edge.error ? 'Last known measurement' : 'Observed capture rate'}
        />
        <Stat
          label="Edge queue depth"
          value={data?.queue_size == null ? '—' : `${number(data.queue_size)} pending`}
          detail="Waiting in local SQLite queue"
          accent={data?.queue_size > 0}
        />
        <Stat
          label="Frame assessment"
          value={metric?.has_anomaly == null ? '—' : metric.has_anomaly ? 'Anomaly' : 'Normal'}
          detail={metric?.created_at ? `Received ${new Date(metric.created_at).toLocaleTimeString()}` : 'Awaiting measurements'}
        />
      </div>
    </div>

    <InspectionConsole selectedEdgeId={activeEdgeId} localEdgeId={edge.data?.edge_id} />

    <div className="two-column">
      {[['Optical blur score', 'blur_score', '#62d5bf'], ['Anomaly score', 'anomaly_score', '#a6b7e8']].map(([title, key, color]) => (
        <section className="panel" key={key}>
          <h2>{title}</h2>
          <ErrorNotice error={history.error} />
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={chart} margin={{ right: 10, top: 15, left: -12 }}>
                <CartesianGrid vertical={false} stroke="#29383b" />
                <XAxis dataKey="time" minTickGap={60} tick={{ fill: '#a4b5b8', fontSize: 12 }} />
                <YAxis tick={{ fill: '#a4b5b8', fontSize: 12 }} />
                <Tooltip contentStyle={{ background: '#182528', border: '1px solid #405458' }} />
                <Line type="monotone" dataKey={key} name={title} stroke={color} strokeWidth={2} dot={false} connectNulls={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="small muted">Actual stored backend measurements · most recent 60 frames</p>
        </section>
      ))}
    </div>

    <section className="panel">
      <div className="section-heading">
        <h2>Backend incident records</h2>
        <span className="muted small">Persisted after sync · independent of local noise alert cooldowns</span>
      </div>
      <ErrorNotice error={incidents.error} />
      <div className="record-list">
        {(incidents.data || []).map(item => (
          <button className="record record-button" key={item.id} onClick={() => setSelected(selected?.id === item.id ? null : item)} aria-expanded={selected?.id === item.id}>
            <div>
              <strong>{item.incident_type?.replaceAll('_', ' ')}</strong>
              <p>{item.subsystem_attribution || 'Unattributed'} · {item.created_at ? new Date(item.created_at).toLocaleString() : 'No timestamp'}</p>
            </div>
            <span className={`tag ${item.status === 'active' ? 'tag--warning' : ''}`}>{item.status}</span>
          </button>
        ))}
      </div>
      {!incidents.data?.length && <p className="empty-state">No incident records available.</p>}
      {selected && (
        <div className="incident-detail">
          <div className="section-heading">
            <h3>Incident attribution</h3>
            <button className="button button--small" onClick={() => setSelected(null)}>Close details</button>
          </div>
          <p>{selected.root_cause_reason || 'No root-cause explanation was recorded.'}</p>
          <p className="small muted mono">{selected.id}</p>
          <p className="small muted">Evidence lifecycle panels are not yet connected to edge keyframes. This view does not claim complete pre/post-incident evidence.</p>
        </div>
      )}
    </section>
  </>;
}

