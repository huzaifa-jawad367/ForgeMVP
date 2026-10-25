"""FastAPI routes for the Forge observability API.

Exposes REST endpoints for sources, metrics, incidents, demo degradation
controls, and pipeline status.  All database access goes through the
helpers in :mod:`app.storage.database`.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import time

from app.api.state import (
    DEGRADATION_STATE,
    EDGE_STATE,
    PIPELINE_STATE,
    get_edge_node,
    get_edge_nodes,
    register_or_update_edge_node,
)
from app.schema.contracts import SCHEMA_VERSION, AuditAction
from app.storage.database import (
    AuditLog,
    store_audit_log,
    get_audit_logs,
    FrameMetric,
    Incident,
    Source,
    SystemMetric,
    get_incidents,
    get_recent_metrics,
    get_recent_system_metrics,
    get_session,
    store_incident,
    update_incident,
)

router = APIRouter()


# =========================================================================
# Pydantic request / response schemas
# =========================================================================


class SourceCreate(BaseModel):
    """Body for ``POST /api/sources``."""

    name: str
    source_type: str = Field(..., pattern=r"^(video|directory|stream)$")
    path: str


class SourceOut(BaseModel):
    """Response schema for a registered source."""

    id: int
    name: str
    source_type: str
    path: str
    status: str
    created_at: str

    class Config:
        from_attributes = True


class DegradationInput(BaseModel):
    """Body for ``POST /api/demo/degrade``."""

    blur: float = Field(0.0, ge=0.0, le=100.0)
    brightness: float = Field(0.0, ge=0.0, le=100.0)
    noise: float = Field(0.0, ge=0.0, le=100.0)
    confidence: float = Field(0.0, ge=0.0, le=100.0)
    latency: float = Field(0.0, ge=0.0, le=5000.0)


class PipelineStartInput(BaseModel):
    """Body for ``POST /api/pipeline/start``."""

    input: str  # path, URL, webcam index, or visa:category (e.g. visa:pcb1)
    loop: bool = True
    fps: Optional[float] = 10.0
    model: Optional[str] = None


class EdgeSyncBatch(BaseModel):
    """Payload sent by an edge node to synchronise batched inference telemetry."""

    schema_version: str = SCHEMA_VERSION
    boot_id: str
    sequence_range: Dict[str, int]
    transmitted_at_ms: float
    edge_id: str
    source_id: str
    batch_id: str
    frames: List[Dict[str, Any]]
    edge_buffer_stats: Dict[str, Any] = Field(default_factory=dict)
    latest_frame_jpeg: Optional[str] = None  # Base64 encoded JPEG preview


class ReconciliationInput(BaseModel):
    edge_id: str = Field(min_length=1, max_length=128)
    payload_ids: List[str] = Field(max_length=1000)


# Global processor callback registered by main backend
from typing import Tuple
_edge_sync_processor: Optional[Callable[[EdgeSyncBatch], Tuple[int, int]]] = None


def register_edge_sync_processor(fn: Callable[[EdgeSyncBatch], Tuple[int, int]]) -> None:
    """Register backend function to process incoming edge sync batches."""
    global _edge_sync_processor
    _edge_sync_processor = fn


# =========================================================================
# Sources
# =========================================================================


@router.get("/api/sources", response_model=List[SourceOut], tags=["Sources"])
def list_sources() -> Any:
    """Return all registered sources."""
    with get_session() as session:
        sources = session.query(Source).order_by(Source.id).all()
        return [
            SourceOut(
                id=s.id,
                name=s.name,
                source_type=s.source_type,
                path=s.path,
                status=s.status,
                created_at=s.created_at.isoformat() if s.created_at else "",
            )
            for s in sources
        ]


@router.post("/api/sources", response_model=SourceOut, status_code=201, tags=["Sources"])
def add_source(body: SourceCreate) -> Any:
    """Register a new video/directory/stream source."""
    with get_session() as session:
        source = Source(
            name=body.name,
            source_type=body.source_type,
            path=body.path,
            status="active",
        )
        session.add(source)
        session.flush()
        return SourceOut(
            id=source.id,
            name=source.name,
            source_type=source.source_type,
            path=source.path,
            status=source.status,
            created_at=source.created_at.isoformat() if source.created_at else "",
        )


# =========================================================================
# Metrics
# =========================================================================


@router.get("/api/metrics", tags=["Metrics"])
def get_frame_metrics(
    source_id: int = Query(..., description="Source ID to filter by"),
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """Return recent frame metrics for a given source."""
    with get_session() as session:
        rows = get_recent_metrics(session, source_id=source_id, limit=limit)
        return [_frame_metric_to_dict(r) for r in rows]


@router.get("/api/metrics/system", tags=["Metrics"])
def get_system_metrics(limit: int = Query(100, ge=1, le=1000)) -> Any:
    """Return recent system-level hardware metrics."""
    with get_session() as session:
        rows = get_recent_system_metrics(session, limit=limit)
        return [_system_metric_to_dict(r) for r in rows]


@router.get("/api/metrics/latest", tags=["Metrics"])
def get_latest_metrics() -> Any:
    """Return the single most recent frame metric and system metric."""
    with get_session() as session:
        frame_rows = (
            session.query(FrameMetric)
            .order_by(FrameMetric.id.desc())
            .limit(1)
            .all()
        )
        sys_rows = (
            session.query(SystemMetric)
            .order_by(SystemMetric.id.desc())
            .limit(1)
            .all()
        )
        return {
            "frame_metric": _frame_metric_to_dict(frame_rows[0]) if frame_rows else None,
            "system_metric": _system_metric_to_dict(sys_rows[0]) if sys_rows else None,
        }


# =========================================================================
# Incidents
# =========================================================================


@router.get("/api/incidents", tags=["Incidents"])
def list_incidents(
    status: Optional[str] = Query(None, pattern=r"^(active|resolved)$"),
    limit: int = Query(50, ge=1, le=500),
) -> Any:
    """List incidents, optionally filtered by status."""
    with get_session() as session:
        rows = get_incidents(session, status=status, limit=limit)
        return [_incident_to_dict(r) for r in rows]


@router.get("/api/incidents/{incident_id}", tags=["Incidents"])
def get_incident(incident_id: str) -> Any:
    """Retrieve full detail for a single incident."""
    with get_session() as session:
        row = session.query(Incident).get(incident_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Incident not found")
        return _incident_to_dict(row)


@router.post("/api/incidents/{incident_id}/resolve", tags=["Incidents"])
def resolve_incident(incident_id: str) -> Any:
    """Mark an incident as resolved."""
    with get_session() as session:
        updated = update_incident(
            session,
            incident_id,
            {
                "status": "resolved",
                "end_time": datetime.now(timezone.utc).isoformat(),
            },
        )
        if updated is None:
            raise HTTPException(status_code=404, detail="Incident not found")
        
        # Export resolved incident to websocket stream
        try:
            from app.telemetry.reporter import telemetry_manager
            telemetry_manager.export_incident(_incident_to_dict(updated))
        except Exception:
            # Don't fail the HTTP response if telemetry reporting fails
            pass

        return {"status": "resolved", "incident_id": incident_id}


@router.get("/api/incidents/{incident_id}/evidence", tags=["Incidents"])
def get_incident_evidence(incident_id: str, request: Request) -> Any:
    """Return evidence image filenames and metadata for an incident."""
    with get_session() as session:
        row = session.query(Incident).get(incident_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Incident not found")

        evidence_dir = row.evidence_path
        images: List[str] = []
        metadata: Optional[Dict[str, Any]] = None

        if evidence_dir and os.path.isdir(evidence_dir):
            for fname in sorted(os.listdir(evidence_dir)):
                if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                    images.append(fname)
                elif fname.endswith(".json"):
                    fpath = os.path.join(evidence_dir, fname)
                    with open(fpath, "r", encoding="utf-8") as fh:
                        metadata = json.load(fh)

        store_audit_log(
            session,
            {
                "incident_id": incident_id,
                "action": AuditAction.VIEW.value,
                "client_ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
            }
        )

        return {
            "incident_id": incident_id,
            "evidence_dir": evidence_dir,
            "images": images,
            "metadata": metadata,
        }



@router.get("/api/audit-logs", tags=["Incidents"])
def list_audit_logs(
    incident_id: Optional[str] = Query(None, description="Filter by incident ID"),
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """Return paginated list of AuditLog records."""
    with get_session() as session:
        rows = get_audit_logs(session, incident_id=incident_id, limit=limit)
        return [_audit_log_to_dict(r) for r in rows]

# =========================================================================
# Demo / Degradation Controls
# =========================================================================


@router.get("/api/demo/status", tags=["Demo"])
def demo_status() -> Any:
    """Return current degradation settings."""
    return dict(DEGRADATION_STATE)


@router.post("/api/demo/reconcile", tags=["Demo"])
def reconcile_payloads(body: ReconciliationInput) -> Any:
    requested = set(body.payload_ids)
    if any(not payload_id or len(payload_id) > 128 for payload_id in requested):
        raise HTTPException(status_code=422, detail="Invalid payload identity")
    try:
        with get_session() as session:
            rows = session.query(FrameMetric.payload_id).filter(
                FrameMetric.edge_id == body.edge_id,
                FrameMetric.payload_id.in_(requested),
            ).all() if requested else []
            committed = {row[0] for row in rows}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Backend persistence is unavailable") from exc
    return {
        "edge_id": body.edge_id,
        "requested_count": len(requested),
        "committed_count": len(committed),
        "committed_payload_ids": sorted(committed),
        "missing_payload_ids": sorted(requested - committed),
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/api/demo/summary", tags=["Demo"])
def demo_summary() -> Any:
    with get_session() as session:
        return {
            "frames_committed": session.query(FrameMetric).count(),
            "incidents_total": session.query(Incident).count(),
            "incidents_active": session.query(Incident).filter(Incident.status == "active").count(),
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }


@router.post("/api/demo/degrade", tags=["Demo"])
def demo_degrade(body: DegradationInput) -> Any:
    """Apply degradation settings used by the pipeline in real time."""
    DEGRADATION_STATE["blur"] = body.blur / 100.0 if body.blur > 1.0 else body.blur
    DEGRADATION_STATE["brightness"] = body.brightness / 100.0 if body.brightness > 1.0 else body.brightness
    DEGRADATION_STATE["noise"] = body.noise / 100.0 if body.noise > 1.0 else body.noise
    DEGRADATION_STATE["confidence"] = body.confidence / 100.0 if body.confidence > 1.0 else body.confidence
    DEGRADATION_STATE["latency"] = body.latency
    return {"status": "applied", **dict(DEGRADATION_STATE)}


@router.post("/api/demo/reset", tags=["Demo"])
def demo_reset() -> Any:
    """Reset all degradation values to zero."""
    for key in DEGRADATION_STATE:
        DEGRADATION_STATE[key] = 0.0
    return {"status": "reset", **dict(DEGRADATION_STATE)}


@router.post("/api/demo/storage_policy", tags=["Demo"])
async def demo_storage_policy(request: Request) -> Any:
    """Forward storage policy command to the active edge node demo API (default 8001)."""
    import urllib.request
    try:
        body = await request.body()
        req = urllib.request.Request(
            "http://127.0.0.1:8001/api/demo/storage_policy",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        raise HTTPException(502, f"Failed to forward to edge node: {e}")


@router.post("/api/demo/storage_pressure", tags=["Demo"])
async def demo_storage_pressure(request: Request) -> Any:
    """Forward storage pressure simulation command to the active edge node demo API (default 8001)."""
    import urllib.request
    try:
        body = await request.body()
        req = urllib.request.Request(
            "http://127.0.0.1:8001/api/demo/storage_pressure",
            data=body if body else b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        raise HTTPException(502, f"Failed to forward to edge node: {e}")


@router.post("/api/demo/lost_ack", tags=["Demo"])
async def demo_lost_ack(request: Request) -> Any:
    """Forward lost ACK simulation command to the active edge node demo API (default 8001)."""
    import urllib.request
    try:
        body = await request.body()
        req = urllib.request.Request(
            "http://127.0.0.1:8001/api/demo/lost_ack",
            data=body if body else b'{"count": 1}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        raise HTTPException(502, f"Failed to forward to edge node: {e}")


# =========================================================================
# Pipeline Status
# =========================================================================


@router.get("/api/pipeline/status", tags=["Pipeline"])
def pipeline_status() -> Any:
    """Return the current pipeline runtime state."""
    state = dict(PIPELINE_STATE)
    # Compute uptime if running.
    if state["is_running"] and state["start_time"] is not None:
        try:
            start = datetime.fromisoformat(str(state["start_time"]))
            state["uptime_seconds"] = (
                datetime.now(timezone.utc) - start
            ).total_seconds()
        except (ValueError, TypeError):
            state["uptime_seconds"] = None
    else:
        state["uptime_seconds"] = None
    return state


# =========================================================================
# Edge Device Sync & Status
# =========================================================================


@router.post("/api/edge/sync", tags=["Edge"])
def edge_sync(batch: EdgeSyncBatch) -> Any:
    """Ingest a batch of buffered inference payloads from an edge device."""
    received_at_ns = time.monotonic_ns()
    EDGE_STATE["is_connected"] = True
    EDGE_STATE["edge_id"] = batch.edge_id
    EDGE_STATE["source_id"] = batch.source_id
    EDGE_STATE["last_seen"] = datetime.now(timezone.utc).isoformat()
    EDGE_STATE["queue_size"] = batch.edge_buffer_stats.get("queue_size", 0)
    EDGE_STATE["total_synced"] = batch.edge_buffer_stats.get("total_synced", 0)
    EDGE_STATE["total_dropped"] = batch.edge_buffer_stats.get("total_dropped", 0)

    fps = 0.0
    latency_ms = 0.0
    if batch.frames:
        last_frame = batch.frames[-1]
        fps = float(last_frame.get("fps", 0.0))
        latency_ms = float(last_frame.get("inference_time_ms", 0.0))
        EDGE_STATE["fps"] = fps
        EDGE_STATE["latency_ms"] = latency_ms

        # Populate received_at_ns in the batch context frames
        for frame in batch.frames:
            if "timestamps" in frame:
                frame["timestamps"]["received_at_ns"] = received_at_ns

    # Update dynamic fleet registry
    register_or_update_edge_node(
        edge_id=batch.edge_id,
        source_id=str(batch.source_id),
        boot_id=batch.boot_id,
        queue_size=batch.edge_buffer_stats.get("queue_size", 0),
        total_synced=batch.edge_buffer_stats.get("total_synced", 0),
        total_dropped=batch.edge_buffer_stats.get("total_dropped", 0),
        fps=fps,
        latency_ms=latency_ms,
        base64_jpeg=batch.latest_frame_jpeg,
    )

    # Ingest frames via registered backend processor
    ingested_count = 0
    deduplicated_count = 0
    if _edge_sync_processor is not None:
        try:
            res = _edge_sync_processor(batch)
            if isinstance(res, tuple):
                ingested_count, deduplicated_count = res
            else:
                ingested_count = res
        except Exception as e:
            raise HTTPException(status_code=503, detail="Backend could not commit the batch; retry retained payloads") from e
    else:
        raise HTTPException(status_code=503, detail="Edge ingestion is not ready")

    if ingested_count + deduplicated_count != len(batch.frames):
        raise HTTPException(status_code=503, detail="Batch was not fully committed")

    return {
        "status": "ack",
        "edge_id": batch.edge_id,
        "batch_id": batch.batch_id,
        "frames_ingested": ingested_count,
        "frames_deduplicated": deduplicated_count,
        "acknowledged_payload_ids": [frame["payload_id"] for frame in batch.frames if frame.get("payload_id")],
        "controls": dict(DEGRADATION_STATE),
    }


@router.get("/api/edge/status", tags=["Edge"])
def edge_status() -> Any:
    """Return edge device connectivity, buffer queue size, and sync stats."""
    state = dict(EDGE_STATE)
    if state["last_seen"]:
        try:
            last = datetime.fromisoformat(str(state["last_seen"]))
            diff = (datetime.now(timezone.utc) - last).total_seconds()
            state["last_seen_seconds_ago"] = round(diff, 2)
            # Mark disconnected if not heard from within 5.0 seconds
            state["is_connected"] = diff < 5.0
        except Exception:
            state["last_seen_seconds_ago"] = None
    else:
        state["last_seen_seconds_ago"] = None
        state["is_connected"] = False
    return state


@router.get("/api/edge/nodes", tags=["Edge"])
def list_edge_nodes() -> Any:
    """Return all dynamically registered edge nodes with active connectivity status."""
    return get_edge_nodes()


@router.get("/api/edge/nodes/{edge_id}", tags=["Edge"])
def get_edge_node_detail(edge_id: str) -> Any:
    """Return details for a single edge node by ID."""
    node = get_edge_node(edge_id)
    if node is None:
        raise HTTPException(status_code=404, detail=f"Edge node '{edge_id}' not found")
    return node


# =========================================================================
# Internal serialisation helpers
# =========================================================================


def _utc_iso(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).isoformat() if value.tzinfo is None else value.astimezone(timezone.utc).isoformat()


def _frame_metric_to_dict(m: FrameMetric) -> Dict[str, Any]:
    return {
        "id": m.id,
        "source_id": m.source_id,
        "edge_id": m.edge_id,
        "payload_id": m.payload_id,
        "boot_id": m.boot_id,
        "sequence_number": m.sequence_number,
        "frame_index": m.frame_index,
        "timestamp_ms": m.timestamp_ms,
        "fps": m.fps,
        "inference_time_ms": m.inference_time_ms,
        "mean_confidence": m.mean_confidence,
        "min_confidence": m.min_confidence,
        "num_detections": m.num_detections,
        "brightness": m.brightness,
        "blur_score": m.blur_score,
        "noise_score": m.noise_score,
        "anomaly_score": m.anomaly_score,
        "has_anomaly": m.has_anomaly,
        "created_at": _utc_iso(m.created_at),
    }


def _system_metric_to_dict(m: SystemMetric) -> Dict[str, Any]:
    return {
        "id": m.id,
        "cpu_percent": m.cpu_percent,
        "memory_percent": m.memory_percent,
        "gpu_utilization": m.gpu_utilization,
        "gpu_memory_percent": m.gpu_memory_percent,
        "gpu_temperature": m.gpu_temperature,
        "created_at": _utc_iso(m.created_at),
    }


def _incident_to_dict(i: Incident) -> Dict[str, Any]:
    snap = i.metrics_snapshot
    if isinstance(snap, str):
        try:
            snap = json.loads(snap)
        except (json.JSONDecodeError, TypeError):
            pass

    return {
        "id": i.id,
        "incident_type": i.incident_type,
        "source_id": i.source_id,
        "subsystem_attribution": i.subsystem_attribution,
        "root_cause_reason": i.root_cause_reason,
        "start_time": _utc_iso(i.start_time),
        "end_time": _utc_iso(i.end_time),
        "started_at": _utc_iso(i.start_time),
        "resolved_at": _utc_iso(i.end_time),
        "start_frame": i.start_frame,
        "end_frame": i.end_frame,
        "status": i.status,
        "severity": i.severity,
        "evidence_path": i.evidence_path,
        "metrics_snapshot": snap,
        "created_at": _utc_iso(i.created_at),
    }


def _audit_log_to_dict(a: AuditLog) -> Dict[str, Any]:
    return {
        "id": a.id,
        "incident_id": a.incident_id,
        "action": a.action,
        "client_ip": a.client_ip,
        "user_agent": a.user_agent,
        "details": a.details,
        "created_at": _utc_iso(a.created_at),
    }
