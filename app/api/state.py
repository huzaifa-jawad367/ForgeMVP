"""Shared mutable application state for Forge.

These module-level dictionaries are the single source of truth for
runtime state that must be visible to both the API layer and the
processing pipeline.  They are intentionally plain dicts so that they
can be read/written from any thread without import-time side effects.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

# ---------------------------------------------------------------------------
# Degradation controls (set via the demo API, consumed by the pipeline)
# ---------------------------------------------------------------------------
DEGRADATION_STATE: Dict[str, float] = {
    "blur": 0.0,        # 0.0 = no blur, 1.0 = max blur
    "brightness": 0.0,  # 0.0 = normal, 1.0 = fully dark
    "noise": 0.0,       # 0.0 = clean, 1.0 = heavy sensor noise
    "confidence": 0.0,  # 0.0 = normal, 1.0 = drop to zero
    "latency": 0.0,     # extra milliseconds to inject
}

# ---------------------------------------------------------------------------
# Pipeline telemetry (written by the pipeline, read by the status API)
# ---------------------------------------------------------------------------
PIPELINE_STATE: Dict[str, Any] = {
    "is_running": False,
    "source": None,
    "frames_processed": 0,
    "incidents_total": 0,
    "start_time": None,
}

# ---------------------------------------------------------------------------
# Edge service telemetry (reported by edge nodes via /api/edge/sync)
# ---------------------------------------------------------------------------
EDGE_STATE: Dict[str, Any] = {
    "is_connected": False,
    "edge_id": None,
    "source_id": None,
    "last_seen": None,
    "last_seen_seconds_ago": None,
    "queue_size": 0,
    "total_synced": 0,
    "total_dropped": 0,
    "fps": 0.0,
    "latency_ms": 0.0,
}

# ---------------------------------------------------------------------------
# Multi-Node Fleet Registry (dynamically populated by all syncing edge nodes)
# ---------------------------------------------------------------------------
import base64
import logging
import threading
from datetime import datetime, timezone

logger = logging.getLogger("forge.state")

_FLEET_LOCK = threading.RLock()
EDGE_NODES: Dict[str, Dict[str, Any]] = {}
LATEST_FRAMES_BY_EDGE: Dict[str, bytes] = {}
_LAST_ACTIVE_EDGE_ID: Optional[str] = None


def register_or_update_edge_node(
    *,
    edge_id: str,
    source_id: str,
    boot_id: str = "",
    queue_size: int = 0,
    total_synced: int = 0,
    total_dropped: int = 0,
    fps: float = 0.0,
    latency_ms: float = 0.0,
    raw_jpeg_bytes: Optional[bytes] = None,
    base64_jpeg: Optional[str] = None,
) -> Dict[str, Any]:
    """Register or update telemetry for an active edge device."""
    global _LAST_ACTIVE_EDGE_ID
    now_iso = datetime.now(timezone.utc).isoformat()
    now_mono = datetime.now(timezone.utc)

    with _FLEET_LOCK:
        node = EDGE_NODES.get(edge_id)
        if node is None:
            node = {
                "edge_id": edge_id,
                "source_id": source_id,
                "boot_id": boot_id,
                "first_seen": now_iso,
                "registered_at": now_iso,
                "status": "active",
                "queue_size": queue_size,
                "total_synced": total_synced,
                "total_dropped": total_dropped,
                "fps": fps,
                "latency_ms": latency_ms,
                "last_seen": now_iso,
                "last_seen_seconds_ago": 0.0,
                "is_connected": True,
            }
            EDGE_NODES[edge_id] = node
        else:
            node["source_id"] = source_id
            if boot_id:
                node["boot_id"] = boot_id
            node["queue_size"] = queue_size
            node["total_synced"] = total_synced
            node["total_dropped"] = total_dropped
            node["fps"] = fps
            node["latency_ms"] = latency_ms
            node["last_seen"] = now_iso
            node["last_seen_seconds_ago"] = 0.0
            node["is_connected"] = True
            node["status"] = "active"

        _LAST_ACTIVE_EDGE_ID = edge_id

        # Update legacy single-node EDGE_STATE for backwards compatibility
        EDGE_STATE["is_connected"] = True
        EDGE_STATE["edge_id"] = edge_id
        EDGE_STATE["source_id"] = source_id
        EDGE_STATE["last_seen"] = now_iso
        EDGE_STATE["last_seen_seconds_ago"] = 0.0
        EDGE_STATE["queue_size"] = queue_size
        EDGE_STATE["total_synced"] = total_synced
        EDGE_STATE["total_dropped"] = total_dropped
        EDGE_STATE["fps"] = fps
        EDGE_STATE["latency_ms"] = latency_ms

        # Cache live preview frame if supplied
        frame_bytes = raw_jpeg_bytes
        if frame_bytes is None and base64_jpeg:
            try:
                frame_bytes = base64.b64decode(base64_jpeg)
            except Exception as e:
                logger.debug("Failed to decode base64 preview for node %s: %s", edge_id, e)

        if frame_bytes:
            LATEST_FRAMES_BY_EDGE[edge_id] = frame_bytes

        return dict(node)


def get_edge_nodes() -> list[Dict[str, Any]]:
    """Return all discovered edge nodes with dynamically calculated connectivity status."""
    now = datetime.now(timezone.utc)
    nodes_out = []

    with _FLEET_LOCK:
        for edge_id, node in EDGE_NODES.items():
            entry = dict(node)
            last_seen_str = entry.get("last_seen")
            if last_seen_str:
                try:
                    last_dt = datetime.fromisoformat(last_seen_str)
                    diff = max(0.0, (now - last_dt).total_seconds())
                    entry["last_seen_seconds_ago"] = round(diff, 2)
                    if diff <= 5.0:
                        entry["status"] = "active"
                        entry["is_connected"] = True
                    elif diff <= 30.0:
                        entry["status"] = "stale"
                        entry["is_connected"] = True
                    else:
                        entry["status"] = "offline"
                        entry["is_connected"] = False
                except Exception:
                    entry["last_seen_seconds_ago"] = None
            nodes_out.append(entry)

    # Sort nodes by edge_id
    nodes_out.sort(key=lambda n: str(n.get("edge_id", "")))
    return nodes_out


def get_edge_node(edge_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve state snapshot for a single edge node."""
    nodes = get_edge_nodes()
    for n in nodes:
        if n.get("edge_id") == edge_id:
            return n
    return None


def get_node_frame_jpeg(edge_id: Optional[str] = None) -> Optional[bytes]:
    """Retrieve the latest JPEG preview for an edge node (or most recent active node)."""
    with _FLEET_LOCK:
        if edge_id and edge_id in LATEST_FRAMES_BY_EDGE:
            return LATEST_FRAMES_BY_EDGE[edge_id]
        if _LAST_ACTIVE_EDGE_ID and _LAST_ACTIVE_EDGE_ID in LATEST_FRAMES_BY_EDGE:
            return LATEST_FRAMES_BY_EDGE[_LAST_ACTIVE_EDGE_ID]
        if LATEST_FRAMES_BY_EDGE:
            return next(iter(LATEST_FRAMES_BY_EDGE.values()))
        return None

