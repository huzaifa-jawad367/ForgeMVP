# Live inspection controls and terminals

Open `/diagnostics/pcb1-visa` with the backend on port 8000 and the local edge
started with `--demo-port 8001`. The frontend's `VITE_EDGE_API_URL` selects that
edge interface. Controls and terminal data are scoped to its reported edge ID.
When another fleet node is selected, this local console disables controls and
hides events from the local edge.

Set **Defocus blur**, **Sensor noise**, **Lighting reduction**, or **Processing
delay**, then select **Apply degradation**. These change the actual image or
processing delay before inference. **Reset degradation** sets all four to zero.
Local controls override backend sync controls until the edge process restarts.
An in-flight frame keeps the settings it started with. Each subsequent frame
reports its own applied settings.

## Model outputs

The model terminal records every completed frame as `FRAME`, `DEFECT`, or
`ERROR`. Rows include frame and sequence IDs, model score, model inference time,
processing time, queue admission, and applied settings. Failed inference has an
unknown defect result. Quality alerts do not repeat in this terminal.

## Noise alerts

The separate noise terminal records alert lifecycle transitions. Four independent
machines observe blur, sensor noise, lighting reduction, and processing delay.
Their cards show the current measurement, confirmation and recovery progress,
freshness, and remaining cooldown. Injected settings are not proof of a measured
fault. Injection receipts appear separately from both terminals.

A fault must stay within its configured stability band for five seconds before
an alert opens. Each category has its own ten-minute notification cooldown.
Another category can alert while the first is cooling down. Changes greater
than 5% become eligible for a `changed` event after cooldown. An unchanged
persistent fault can produce a `reminder` after cooldown. Stable recovery
produces one `recovered` row. Repeated frames do not produce alert rows.

Select **Resolve / recheck** to end a category's cooldown and start fresh
confirmation. This does not change injection settings or claim hardware is
fixed. A persistent fault alerts again after confirmation. Healthy measurements
do not generate another fault alert. Repeating the same request does not restart
confirmation, and an old event cannot resolve a newer alert. Rechecking requires
fresh measurements.

Both terminals have independent filter, pause, and clear-view controls. Pausing
freezes only that view. Clearing hides rows without resolving issues or deleting
queued data or database records. The edge keeps 500 model rows, 200 alert rows,
and 100 control receipts in memory. Restarting the edge clears these rows and
resets alert state and timers.

Backend incident records remain a separate persisted workflow after sync. Their
existing lifecycle is independent of the local alert policies. Terminal rows do
not establish backend commit acknowledgement.

The loopback API exposes `GET /api/demo/inspection` and
`POST /api/demo/degradation`. The latter requires all four fields: `blur`,
`brightness`, and `noise` between 0 and 1, plus `latency` between 0 and 2000 ms.
Invalid input changes no settings. Existing loopback Origin restrictions apply.

`POST /api/demo/alerts/resolve` accepts the category and current `event_id`.
See [alert configuration](INSPECTION_ALERT_CONFIGURATION.md) for policy fields,
measurement definitions, lifecycle rules, and the new API response format.

## Verification

Lifecycle tests use supplied monotonic timestamps to check the ten-minute gate
without real waits. Run tests with `DATABASE_URL` pointing to a disposable test
database, as described in `DEMO_IMPLEMENTATION.md`. Evidence for the terminal
split and state machines is under `outputs/inspection-alerts/`.

On 2026-10-25, all 91 Python tests passed against an explicit test database.
Frontend lint and production build passed. Chrome checks covered all four fault
categories, per-category suppression, a persistent engineer recheck, measured
recovery, independent pause and clear controls, and filtering. The ten-minute
expiry was verified with deterministic timestamps, not a ten-minute browser wait.
Existing SQLite ResourceWarning and large frontend bundle warnings remain.

The isolated review app runs at `http://127.0.0.1:5173/diagnostics/edge-alert-demo`,
with backend port 8010, edge demo port 8011, and databases in
`outputs/inspection-alerts/`. The earlier runtime on ports 8000/8001 was left
running. Restart its edge process to load the new module before using the new
compiled frontend there. Alert policies and event history are process-local;
cooldowns do not survive an edge restart.
