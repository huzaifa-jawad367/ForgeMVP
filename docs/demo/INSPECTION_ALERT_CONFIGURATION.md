# Inspection alert configuration

The `app/alerts/` module owns measured degradation episodes, stability checks,
notification cooldowns, and engineer rechecks. `DemoController` converts completed
frames into observations and stores bounded event rows. The UI displays those
observations without deciding whether an alert fires.

Each category has a JSON file under `config/inspection_alerts/`. Edit its policy
and restart the edge to load it. Invalid configuration fails startup instead of
silently substituting defaults.

| Category | Measurement | Fault threshold | Recovery threshold |
| --- | --- | --- | --- |
| Blur | Laplacian variance, `blur_score` | Below 50 | At least 60 |
| Sensor noise | Residual standard deviation, `noise_score` | Above 8 | At most 6 |
| Lighting reduction | Mean grayscale brightness, `brightness` | Below 50 | At least 60 |
| Processing delay | Measured degradation plus inference time, `processing_time_ms` | Above 1000 ms | At most 900 ms |

Processing time includes the actual injected sleep and attempted inference.
Model `inference_time_ms` measures model inference alone. The processing duration
remains measurable if inference fails; the model result is then marked unknown.
These thresholds are demo defaults and require calibration for another camera,
model, or operating rate.

## Policy fields

| Field | Default | Meaning |
| --- | --- | --- |
| `confirmation_seconds` | 5 | Required stable fault observation duration |
| `recovery_seconds` | 5 | Required clean observation duration before recovery |
| `stability_percent` | 5 | Allowed variation around the candidate reference value |
| `change_percent` | 5 | Difference from the last notified value that qualifies as a change |
| `cooldown_seconds` | 600 | Minimum interval between fault notifications for one category |
| `value_floor` | 1, or 100 ms for processing | Minimum denominator for relative comparison near zero |
| `max_sample_gap_seconds` | 10 | Largest observation gap allowed during confirmation or recovery |

Each file also declares `category`, `label`, `metric`, `unit`, `direction`,
`threshold`, and `clear_threshold`. Separate recovery thresholds provide
hysteresis so borderline measurements do not repeatedly clear and reopen.

Stability uses `abs(value - reference) / max(abs(reference), value_floor)`.
A difference of exactly 5% stays inside a 5% band. Significant change requires
a difference greater than 5%. A candidate outside its band starts a new
confirmation window. Gradual changes are compared with an anchored reference,
not only with the previous frame.

Missing, invalid, or widely separated observations cannot complete a dwell
period. A fresh sample is required to complete confirmation, recovery, or renewed
notification. The UI marks stale category measurements explicitly.

## States and notification rules

The health lifecycle uses `healthy`, `qualifying`, `active`, `recovering`, and
`rechecking`. Each category separately owns its notification gate. Cooldown does
not hide measured health or prevent observed recovery.

An `opened`, `changed`, or `reminder` event starts the category cooldown. Changes
during cooldown remain suppressed until the gate opens. A different category
has its own gate. `recovered` and `engineer_recheck` rows describe lifecycle
transitions, not repeated fault notifications. Recovery retains the gate to
prevent repeated alerts when a condition clears and immediately returns.

`Resolve / recheck` references the current alert ID, cancels cooldown, and
requires a new confirmation window starting with the next fresh faulty sample.
The command is idempotent for that ID while measurements remain fresh. Once a
newer alert opens, resolving the older ID returns a conflict. Stale measurements
also return a conflict; the engineer must wait for fresh capture.

## Local API

`GET /api/demo/inspection` returns separate `model_events`, `alert_events`,
`alert_states`, and `control_events`, plus edge and boot identities, observation
time, applied settings, and event capacity. Restart changes the boot identity.

`POST /api/demo/degradation` requires all four fields: `blur`, `brightness`, and
`noise` between 0 and 1, plus `latency` between 0 and 2000 ms. Invalid input
changes no settings.

`POST /api/demo/alerts/resolve` accepts `category` and the current `event_id` as
nonempty strings. Unknown categories or malformed commands return 400. A stale
event or stale measurements return 409. Success returns the inspection snapshot.
Existing loopback Origin restrictions apply to all routes.

## Verification

State-machine tests use supplied monotonic timestamps so ten-minute cooldowns
can be checked without real waits:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -p test_degradation_alerts.py
```

For the full suite, set `DATABASE_URL` to a disposable database before running
discovery. Existing integration tests clear frame metrics. See
[demo run instructions](DEMO_IMPLEMENTATION.md).
