# Inspection alert contract

Done: model and alert terminals separate; measured category lifecycle gates prevent frame floods; independently configurable machines; resolution safely rechecks; deterministic timer tests + Chrome real flow.

Design: edge-local measured episode tracking plus separate per-category emission gate. Original backend IncidentEngine remains independent (its database incident records are labelled separately). Default confirmation/recovery 5s, stability +/-5%, significant change >5%, cooldown600s; gaps reset confirmation. Recovery emits one lifecycle row, never per-frame alerts. Recovered categories keep notification cooldown to avoid chatter; engineer recheck cancels gate. Changes within cooldown wait until eligible; persistent unchanged faults may emit reminder after600s plus current confirmed observation.

Ownership: engine agent owns app/alerts/**, config/inspection_alerts/*.json, tests/test_degradation_alerts.py. UI agent owns InspectionConsole.jsx and appended namespaced CSS only. Parent owns DemoController, demo_api, service timing, API tests, docs and integration. Parent reviews all artifacts.

GET /api/demo/inspection response (replace old events field; only component/test consumers):
edge_id,boot_id,observed_at,settings,control_source,
model_capacity:500, alert_capacity:200,
model_events:[{id,at,type:frame|defect|inference_error,frame_index,sequence_number,payload_id,admitted,defect:bool|null,anomaly_score,inference_time_ms,processing_time_ms,message,metrics,settings}],
control_events:[{id,at,type:degradation_changed,settings,message}],
alert_events:[{id:string,at,category:blur|sensor_noise|lighting_reduction|processing_delay,type:opened|changed|reminder|recovered|engineer_recheck,value,previous_value:number|null,unit,message,frame_index:number|null}],
alert_states:[{category,label,phase:healthy|qualifying|active|recovering|rechecking,value:number|null,unit,last_event_id:string|null,cooldown_remaining_seconds,confirmation_remaining_seconds,recovery_remaining_seconds,stale:bool,config:{threshold,clear_threshold,direction:below|above,confirmation_seconds,recovery_seconds,stability_percent,change_percent,cooldown_seconds,value_floor,max_sample_gap_seconds}}].

POST /api/demo/alerts/resolve {category,event_id} -> full inspection snapshot. Validate exact nonempty string keys. Unknowncategory400, staleevent409; duplicate for same current resolved event id is idempotent no new event/timer reset; old event after a new alert409. Resolve only actionable when phase active/recovering/rechecking and last_event_id exists (qualifying-new-episode may be nonactionable). Clear view does not resolve. UI show state and current value, cooldown, confirmation, last observed stale, recheck action per category, disabled for stale/disconnected/wrong edge.

Engine public API:
DegradationAlerts(config_dir=None), defaults from repository config/inspection_alerts (absolute relative module location), invalid config fails fast.
observe(metrics:dict, now:float)->list[dict] events (no at/frame_index required; parent adds UTC and frame). Metrics keys blur_score,noise_score,brightness,processing_time_ms.
resolve(category:str,event_id:str,now:float)->list[dict] (KeyError unknown; ValueError stale/conflict; same token idempotent).
snapshot(now:float)->list[dict] states with config above.
Config each category includes category,label,metric,unit,direction,threshold,clear_threshold and all policy values. Relative band uses max(abs(reference),value_floor) denominator for both stability and change. New fault requires >=confirmation window within anchored range; invalid/stale gaps reset candidates. Boundary difference<=5% suppressed. Timers based monotonic suppliednow; no real sleeps in engine tests.

Defaults blur_score<50/clear>=60 floor1 variance; noise_score>8/clear<=6 floor1; brightness<50/clear>=60 floor1; measured processing_time_ms>1000/clear<=900 floor100. Each defaults can change separately in config. 5s max gap configurable (default10s) to allow real2s injection. Actual injected settings shown separate, never used as proof detection.

Parent source timing: measured processing_time_ms starts immediately before physical degradation (includes injected sleep) until inference return. Model inference_time_ms stays actual model-only timing. If unavailable processing metric null. Fresh current frame required for recheck.

Throughput: settle this contract before parallel engine/UI writes; separate ownership avoids shared files. Parent handles adapter/API after engine returns, UI works against schema. Blockers: engine contract + actual flow checks. No throughput benchmark claim, no model-family diversity. Test DB explicit isolated outputs; runtime preserves existing databases/queues.
