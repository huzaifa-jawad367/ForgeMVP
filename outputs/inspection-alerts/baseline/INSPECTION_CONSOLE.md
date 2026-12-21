# Live inspection controls and logs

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

The terminal includes:

- Injection changes, separate from measured results.
- Every completed frame: frame/sequence ID, anomaly score, inference time,
  queue admission, optical measurements, and applied settings.
- Model defect flags, quality alerts from the existing trigger rules, and
  inference errors. A failed inference has an unknown defect result.

Use **Show** to filter alerts or defects. **Pause log** freezes the view while
capture continues. **Clear view** hides existing entries in this browser; it
does not delete queued payloads or database records. The edge retains its latest
500 terminal entries in memory. Restarting the edge clears them. Terminal entries
are not an archive or a record of backend commit acknowledgement. The existing
backend incident workflow continues independently after sync.

The loopback API exposes `GET /api/demo/inspection` and
`POST /api/demo/degradation`. The latter requires all four fields: `blur`,
`brightness`, and `noise` between 0 and 1, plus `latency` between 0 and 2000 ms.
Invalid input changes no settings. Existing loopback Origin restrictions apply.

## Verification

On 2026-10-25, the full suite passed 72 tests against an explicit test database.
The initial run encountered two integration timeouts; the unchanged rerun passed.
Focused edge tests cover injection bounds, physical changes, delayed processing,
per-frame settings, quality versus defect flags, failed inference, local settings
surviving backend ACKs, and the bounded terminal ledger. Frontend lint and build
passed. Existing SQLite ResourceWarning and large bundle warnings remain.

Chrome verification covered actual blur/lighting injection and measured alerts,
model defect flags, reset, pause/resume, and filtering. Evidence and test logs
are under `outputs/inspection-console/`. Run tests with `DATABASE_URL` pointing
to a disposable test database, as described in `DEMO_IMPLEMENTATION.md`.
