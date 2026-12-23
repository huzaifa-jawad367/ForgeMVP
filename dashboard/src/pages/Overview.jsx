import { Link } from 'react-router-dom';
import { useDemoStatus, useBackendObservation, useEdgeFleet } from '../hooks/useDemoApi';
import { PageHeading, Stat, Signal, ErrorNotice, number, seconds } from '../components/DemoUi';

export default function Overview() {
  const edge = useDemoStatus();
  const fleet = useEdgeFleet();
  const backend = useBackendObservation('/api/metrics/latest');
  const summary = useBackendObservation('/api/demo/summary');
  const incidents = useBackendObservation('/api/incidents?limit=5');

  const data = edge.data;
  const frame = backend.data?.frame_metric;
  const nodes = Array.isArray(fleet.data) ? fleet.data : [];
  const activeNodesCount = nodes.filter(n => n.status === 'active').length;

  const totalPending = nodes.length > 0
    ? nodes.reduce((sum, n) => sum + (n.queue_size || 0), 0)
    : data?.buffer?.queue_size;

  const totalSynced = nodes.length > 0
    ? nodes.reduce((sum, n) => sum + (n.total_synced || 0), 0)
    : data?.frames_processed;

  return <>
    <PageHeading eyebrow="OPERATIONAL OVERVIEW" title="Every frame. Accounted for." action={<Link className="button button--primary" to="/reliability">Explore reliability <span>↗</span></Link>}>An inspection pipeline built to keep working when the connection doesn't.</PageHeading>
    <div className="signal-row">
      <Signal poll={fleet} label={`Fleet (${nodes.length} nodes)`} />
      <Signal poll={edge} label="Demo edge node" />
      <Signal poll={backend} label="Backend API" />
      <span className="muted">Discovered dynamically via /api/edge/sync</span>
    </div>
    <ErrorNotice error={edge.error} />

    <div className="stats-grid">
      <Stat label="Frames inspected" value={number(totalSynced)} detail={nodes.length > 1 ? `Aggregated across ${nodes.length} nodes` : "Since this edge process started"} />
      <Stat label="Pending at the edge" value={number(totalPending)} detail="Waiting in durable SQLite queues" accent />
      <Stat label="Database records" value={number(summary.data?.frames_committed)} detail={summary.error ? "Last known backend total" : "Actual committed frame records"} />
      <Stat label="Inference time" value={data?.inference_time_ms == null ? '—' : `${number(data.inference_time_ms)} ms`} detail="Measured on the edge" />
    </div>

    {nodes.length > 0 ? (
      <section className="panel pipeline-overview">
        <div className="section-heading">
          <div>
            <div className="eyebrow">DISCOVERED FLEET ({nodes.length} {nodes.length === 1 ? 'NODE' : 'NODES'})</div>
            <h2>Active Inspection Lines</h2>
          </div>
          <span className={`tag ${activeNodesCount > 0 ? 'tag--good' : 'tag--warning'}`}>
            {activeNodesCount > 0 ? `${activeNodesCount} online` : 'All nodes offline'}
          </span>
        </div>
        <div className="fleet-grid">
          {nodes.map(node => (
            <div className="panel fleet-node-card" key={node.edge_id}>
              <div className="section-heading" style={{ marginBottom: '12px' }}>
                <div>
                  <div className="eyebrow">LINE: {node.source_id?.toUpperCase() || 'UNKNOWN'}</div>
                  <h3 className="mono" style={{ fontSize: '1.05rem', marginTop: '4px' }}>{node.edge_id}</h3>
                </div>
                <span className={`tag ${node.status === 'active' ? 'tag--good' : node.status === 'stale' ? 'tag--warning' : ''}`}>
                  {node.status === 'active' ? '● Online' : node.status === 'stale' ? '▲ Stale' : '○ Offline'}
                </span>
              </div>
              <div className="overview-pipeline-compact">
                <div><span className="muted">Throughput</span><strong>{node.fps ? `${node.fps.toFixed(1)} FPS` : '—'}</strong></div>
                <div><span className="muted">Inference Latency</span><strong>{node.latency_ms ? `${node.latency_ms.toFixed(0)} ms` : '—'}</strong></div>
                <div><span className="muted">Edge Queue</span><strong className={node.queue_size > 0 ? 'accent-warn' : ''}>{node.queue_size} pending</strong></div>
                <div><span className="muted">Last Seen</span><strong>{node.last_seen_seconds_ago != null ? `${node.last_seen_seconds_ago}s ago` : 'Just now'}</strong></div>
              </div>
              <div style={{ marginTop: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="small muted">Synced: {number(node.total_synced)}</span>
                <Link to={`/diagnostics/${encodeURIComponent(node.edge_id)}`} className="text-link">Live inspection →</Link>
              </div>
            </div>
          ))}
        </div>
      </section>
    ) : (
      <section className="panel pipeline-overview">
        <div className="section-heading">
          <div>
            <div className="eyebrow">CONNECTED PIPELINE</div>
            <h2>{data?.source_id || 'Inspection source'}</h2>
          </div>
          <span className={`tag ${!edge.error && data?.is_running ? 'tag--good' : ''}`}>
            {edge.error ? 'Last known state' : data?.is_running ? 'Running' : 'Awaiting edge'}
          </span>
        </div>
        <div className="overview-pipeline">
          <div><span className="muted">Edge node</span><strong className="mono">{data?.edge_id || '—'}</strong></div>
          <div><span className="muted">Capture</span><strong>{edge.error ? 'Unknown' : data?.capture_alive == null ? '—' : data.capture_alive && data.capture_age_seconds <= 5 ? 'Active' : 'Inactive / stale'}</strong></div>
          <div><span className="muted">Sync transport</span><strong>{edge.error ? 'Unknown' : data?.sync?.paused ? 'Paused for demo' : data?.sync?.connected ? 'Connected' : 'Not connected'}</strong></div>
          <div><span className="muted">Last acknowledgement</span><strong>{seconds(data?.sync?.last_ack_age_seconds)} ago</strong></div>
        </div>
        <Link to="/diagnostics/pcb1-visa" className="text-link">Open live inspection →</Link>
      </section>
    )}

    <div className="two-column">
      <Link className="panel explore-card" to="/reliability">
        <span className="card-index">01 / RELIABILITY</span>
        <h2>Break the connection.<br />Watch the recovery.</h2>
        <p>Pause delivery, see the queue grow, then reconcile a bounded set of payloads with the database.</p>
        <span className="text-link">Enter Reliability Lab →</span>
      </Link>
      <Link className="panel explore-card" to="/privacy">
        <span className="card-index">02 / PRIVACY</span>
        <h2>See what leaves<br />the edge.</h2>
        <p>Process your image through the shared redaction path and inspect the regions it actually changes.</p>
        <span className="text-link">Enter Privacy Lab →</span>
      </Link>
    </div>

    <section className="panel">
      <div className="section-heading">
        <h2>Recent incidents</h2>
        <span className="muted">Latest {incidents.data?.length ?? 0} records</span>
      </div>
      <ErrorNotice error={incidents.error} />
      {incidents.data?.length ? (
        <div className="record-list">
          {incidents.data.map(item => (
            <div className="record" key={item.id}>
              <div>
                <strong>{item.incident_type?.replaceAll('_', ' ')}</strong>
                <p>{item.root_cause_reason || item.subsystem_attribution || 'No attribution available'}</p>
              </div>
              <span className={`tag ${item.status === 'active' ? 'tag--warning' : ''}`}>{item.status}</span>
            </div>
          ))}
        </div>
      ) : (
        <p className="empty-state">{incidents.loading ? 'Loading incident records…' : 'No incident records available.'}</p>
      )}
      <p className="small muted">Most recent backend frame: {frame?.created_at ? new Date(frame.created_at).toLocaleString() : 'Not available'}. Backend history may lag while delivery is paused.</p>
    </section>
  </>;
}


