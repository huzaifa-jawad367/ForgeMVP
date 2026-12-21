# Forge MVP demo

## Short description

Forge monitors industrial AI inspection and preserves the evidence an engineer needs to investigate what changed. This demo shows fleet telemetry, live PCB inspection, controlled fault alerts, verified recovery after a sync pause, and an edge redaction preview.
The dashboard visualizes Forge data. Documented APIs are planned for customer queries and controls, with a separate streaming and storage path under consideration for high-volume edge data.

## Share caption

Here’s what we’ve built so far in the Forge MVP, using PCB inspection data and a local demo setup.

- **00:07 | Fleet monitoring.** Three independent edge processes report status, throughput, inference latency, and queue depth to one backend.
- **00:16 | Live inspection.** EfficientAD runs on VisA PCB samples. Forge shows the inspection stream, frame assessments, anomaly scores, and inference timing.
- **00:27 | Fault simulation and alerting.** Inject Gaussian sensor noise, defocus blur, reduced lighting, or processing delay. Separate model and alert logs show measured changes, confirmed alerts, recovery, and engineer rechecks.
- **00:44 | Offline buffering and recovery.** Inspection continues during a ten-second sync pause. Forge buffers results in SQLite and verifies that all 20 queued payloads reach the database after reconnecting. The prototype also includes priority-based storage and retries that avoid duplicate records when an acknowledgement is lost.
- **01:11 | Edge redaction.** The privacy preview shows blur or masking on a synthetic sample. The preview processes the image locally in memory.
- **01:20 | APIs and edge streaming.** Today, Forge buffers results in SQLite and sends batches to the backend over HTTP. Prototype APIs serve fleet status, metrics, incidents, inspection events, and demo controls. The proposed customer architecture uses documented APIs for queries and supported actions, with a separate data path for high-volume streams. The edge could publish to backend consumers through a mechanism such as Redis Streams. Selected data could then be written to shared storage for analytics or agreed customer access. The transport, storage, customer API contract, and Python SDK are still open or in development.

The synthetic faults prove the demo workflow. The next validation is a real OEM support case, with a measured improvement in time to correct diagnosis.
