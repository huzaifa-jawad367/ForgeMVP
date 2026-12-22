# Demo API contract

Browser calls edge directly at `http://127.0.0.1:8001`; backend remains `http://localhost:8000`. Edge demo server opt-in and loopback-only. No management proxy. All JSON endpoints live under `/api/demo` on edge.

## Edge

- GET `/api/demo/status` returns the snapshot below.
- POST `/api/demo/run` with `{ "offline_seconds": 10 }` starts one run and pauses sync through a barrier. Bounds 2–30 seconds. 409 if active. Auto reconnect independent of browser; cohort includes only captures completed while offline, sealed at reconnect. Limit 1000 identities. Normal capture continues while cohort drains.
- POST `/api/demo/sync` with `{ "paused": true|false }` manual pause/resume, observed snapshot response. Manual pause has 60-second auto-reconnect failsafe. Resuming an active offline run seals its cohort.
- POST `/api/demo/reset` resumes transport and clears the completed/cancelled experiment presentation state, not buffer/database/evidence. In-flight run is cancelled explicitly.
- POST `/api/demo/privacy?mode=blur|mask` raw JPEG/PNG bytes, bounded5MB, response described below.

Snapshot (all counts measured; nullable unavailable timings):
```json
{
 "edge_id":"edge-node-01","boot_id":"uuid","source_id":"visa:pcb1",
 "observed_at":"ISO8601 UTC","is_running":true,"capture_alive":true,"inference_alive":true,
 "capture_age_seconds":0.5,"frames_processed":10,"fps":1,"inference_time_ms":250,
 "sync":{"paused":false,"connected":true,"in_flight":false,"last_ack_age_seconds":1,
 "round_trip_ms":12,"total_attempts":10,"total_retries":0,"total_deduplicated":0,
 "last_error":null,"next_retry_seconds":null},
 "buffer":{"queue_size":1,"capacity":5000,"max_size":5000,"total_enqueued":10,
 "total_synced":9,"total_dropped":0,"p0_count":0,"p1_count":0,"p2_count":1,"p3_count":0,
 "drops_by_tier":{"P0":0,"P1":0,"P2":0,"P3":0},"persisted_rows":1,
 "storage_used_bytes":8192,"oldest_pending_age_seconds":0.5,"persistence_errors":0,
 "last_persistence_error":null,"durable":true},
 "run":null,
 "events":[{"id":1,"at":"ISO8601 UTC","type":"sync_paused","message":"Sync paused; capture continues."}],
 "samples":[{"at":"ISO8601 UTC","queue_size":1,"total_synced":9,"total_dropped":0,"paused":false}]
}
```

run when present:
```json
{"id":"uuid","phase":"offline|recovering|complete|failed|cancelled","started_at":"ISO8601 UTC",
"offline_seconds":10,"remaining_offline_seconds":5,"capture_closed":false,
"captured_count":5,"admitted_count":5,"rejected_count":0,"evicted_count":0,
"acknowledged_count":0,"pending_count":5,"payload_ids":["uuid"],
"acknowledged_payload_ids":[],"pending_payload_ids":["uuid"],"rejected_payload_ids":[],"evicted_payload_ids":[],
"elapsed_seconds":5,"recovery_seconds":null}
```
`payload_ids` means admitted cohort identities; other rejected/evicted are separate. Edge phase complete means all admitted acknowledged; frontend declares verified delivery only after actual backend reconciliation, nonempty closed cohort, no rejected/evicted/errors. Samples and events are bounded and owned by edge, survive browser reload but not edge process restart. Whole observation failure must show last known stale state.

## Backend

POST `/api/demo/reconcile` with `{ "edge_id":"edge-node-01", "payload_ids":["uuid"] }`, up to1000 unique requested IDs. Response `{ "edge_id":"...", "requested_count":5, "committed_count":5, "committed_payload_ids":["..."], "missing_payload_ids":[], "observed_at":"ISO8601 UTC" }`. Actual DB reads; 503 on failure, no fabricated success. Payload keys are edge-scoped and stable across replay.

Sync `/api/edge/sync` ACK adds `acknowledged_payload_ids` only after all successful ingestion commits. Response still `status:"ack"`, `batch_id`, `edge_id`, `frames_ingested`, `frames_deduplicated`, `controls`. On persistence failure return503; partially committed batches may retry safely. Edge validates status, edge and batch match, and exact IDs/counts before deletion.

## Privacy

Helper `process_privacy_preview(image_bytes: bytes, mode='blur') -> dict`. JSON `{image_base64,mime_type:"image/png",width,height,regions:[{x,y,width,height,source}],region_count,processing_ms,method,mode,persisted:false,warnings:[]}`. No raw bytes in backend or persistence. No-cache response. Detect/blur shared with production function. No-detection warning. Origin checks on browser controls and small bounded request streams. Protocol tests may omit Origin; actual browser origins must be explicit loopback8000/5173.
