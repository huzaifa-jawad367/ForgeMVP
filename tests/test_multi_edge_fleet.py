"""Automated test suite for Multi-Edge Fleet Dynamic Discovery.

Validates:
1. Dynamic edge node discovery via /api/edge/sync.
2. Fleet listing via GET /api/edge/nodes and single-node query via GET /api/edge/nodes/{edge_id}.
3. Dynamic per-node frame preview caching and streaming via /api/stream/frame?edge_id=...
4. Calculation of active, stale, and offline node status.
"""

from __future__ import annotations

import base64
import time
import unittest
import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import numpy as np
import cv2

from app.api.state import (
    EDGE_NODES,
    LATEST_FRAMES_BY_EDGE,
    get_edge_node,
    get_edge_nodes,
    get_node_frame_jpeg,
    register_or_update_edge_node,
)
from app.storage.database import init_db
from main import create_app


class TestMultiEdgeFleet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.app = create_app()
        cls.client = TestClient(cls.app)

    def _make_dummy_jpeg_b64(self, color: tuple[int, int, int] = (255, 0, 0)) -> tuple[bytes, str]:
        img = np.zeros((64, 64, 3), dtype=np.uint8)
        img[:] = color
        ret, enc = cv2.imencode(".jpg", img)
        raw_bytes = enc.tobytes()
        b64_str = base64.b64encode(raw_bytes).decode("utf-8")
        return raw_bytes, b64_str

    def test_01_fleet_listing_endpoint_exists(self):
        """Verify GET /api/edge/nodes returns a list."""
        resp = self.client.get("/api/edge/nodes")
        self.assertEqual(resp.status_code, 200)
        self.assertIsInstance(resp.json(), list)

    def test_02_dynamic_multi_edge_sync_and_fleet_discovery(self):
        """Verify syncing from multiple distinct edge nodes dynamically populates the fleet registry."""
        node1_id = f"fleet-node-1-{uuid.uuid4().hex[:6]}"
        node2_id = f"fleet-node-2-{uuid.uuid4().hex[:6]}"

        raw_jpg1, b64_jpg1 = self._make_dummy_jpeg_b64(color=(0, 255, 0))
        raw_jpg2, b64_jpg2 = self._make_dummy_jpeg_b64(color=(0, 0, 255))

        payload_id_1 = str(uuid.uuid4())
        payload_id_2 = str(uuid.uuid4())
        now_ms = time.time() * 1000

        # Sync batch from Node 1 (PCB Line 1)
        batch1 = {
            "schema_version": "1.0",
            "boot_id": str(uuid.uuid4()),
            "sequence_range": {"start": 1, "end": 1},
            "transmitted_at_ms": now_ms,
            "edge_id": node1_id,
            "source_id": "visa:pcb1",
            "batch_id": str(uuid.uuid4()),
            "frames": [
                {
                    "payload_id": payload_id_1,
                    "frame_index": 1,
                    "sequence_number": 1,
                    "timestamp_ms": now_ms,
                    "fps": 12.5,
                    "inference_time_ms": 22.0,
                    "mean_confidence": 0.95,
                    "min_confidence": 0.90,
                    "num_detections": 0,
                    "detections": [],
                    "brightness": 120.0,
                    "blur_score": 250.0,
                    "noise_level": 0.0,
                    "noise_score": 1.2,
                    "has_anomaly": False,
                    "timestamps": {"source_frame_id": 1},
                }
            ],
            "edge_buffer_stats": {"queue_size": 3, "total_synced": 50, "total_dropped": 0},
            "latest_frame_jpeg": b64_jpg1,
        }

        resp1 = self.client.post("/api/edge/sync", json=batch1)
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp1.json().get("status"), "ack")

        # Sync batch from Node 2 (PCB Line 2)
        batch2 = {
            "schema_version": "1.0",
            "boot_id": str(uuid.uuid4()),
            "sequence_range": {"start": 1, "end": 1},
            "transmitted_at_ms": now_ms,
            "edge_id": node2_id,
            "source_id": "visa:pcb2",
            "batch_id": str(uuid.uuid4()),
            "frames": [
                {
                    "payload_id": payload_id_2,
                    "frame_index": 1,
                    "sequence_number": 1,
                    "timestamp_ms": now_ms,
                    "fps": 8.0,
                    "inference_time_ms": 35.0,
                    "mean_confidence": 0.88,
                    "min_confidence": 0.88,
                    "num_detections": 1,
                    "detections": [
                        {"class_name": "scratch", "confidence": 0.88, "bbox": [10, 10, 50, 50]}
                    ],
                    "brightness": 115.0,
                    "blur_score": 210.0,
                    "noise_level": 0.0,
                    "noise_score": 1.5,
                    "has_anomaly": True,
                    "timestamps": {"source_frame_id": 1},
                }
            ],
            "edge_buffer_stats": {"queue_size": 7, "total_synced": 40, "total_dropped": 1},
            "latest_frame_jpeg": b64_jpg2,
        }

        resp2 = self.client.post("/api/edge/sync", json=batch2)
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp2.json().get("status"), "ack")

        # Verify GET /api/edge/nodes returns both nodes
        nodes_resp = self.client.get("/api/edge/nodes")
        self.assertEqual(nodes_resp.status_code, 200)
        nodes = nodes_resp.json()
        fleet_map = {n["edge_id"]: n for n in nodes}

        self.assertIn(node1_id, fleet_map)
        self.assertIn(node2_id, fleet_map)

        # Validate Node 1 fields
        n1 = fleet_map[node1_id]
        self.assertEqual(n1["source_id"], "visa:pcb1")
        self.assertEqual(n1["status"], "active")
        self.assertTrue(n1["is_connected"])
        self.assertEqual(n1["queue_size"], 3)
        self.assertEqual(n1["fps"], 12.5)

        # Validate Node 2 fields
        n2 = fleet_map[node2_id]
        self.assertEqual(n2["source_id"], "visa:pcb2")
        self.assertEqual(n2["status"], "active")
        self.assertTrue(n2["is_connected"])
        self.assertEqual(n2["queue_size"], 7)
        self.assertEqual(n2["fps"], 8.0)

        # Verify GET /api/edge/nodes/{edge_id}
        n1_detail = self.client.get(f"/api/edge/nodes/{node1_id}").json()
        self.assertEqual(n1_detail["edge_id"], node1_id)
        self.assertEqual(n1_detail["source_id"], "visa:pcb1")

        n2_detail = self.client.get(f"/api/edge/nodes/{node2_id}").json()
        self.assertEqual(n2_detail["edge_id"], node2_id)
        self.assertEqual(n2_detail["source_id"], "visa:pcb2")

        # Unknown node returns 404
        not_found = self.client.get("/api/edge/nodes/non-existent-node-id")
        self.assertEqual(not_found.status_code, 404)

        # Verify individual frame snapshot retrieval for each node
        snap1 = self.client.get(f"/api/stream/frame?edge_id={node1_id}")
        self.assertEqual(snap1.status_code, 200)
        self.assertEqual(snap1.headers.get("content-type"), "image/jpeg")
        self.assertEqual(snap1.content, raw_jpg1)

        snap2 = self.client.get(f"/api/stream/frame?edge_id={node2_id}")
        self.assertEqual(snap2.status_code, 200)
        self.assertEqual(snap2.headers.get("content-type"), "image/jpeg")
        self.assertEqual(snap2.content, raw_jpg2)

    def test_03_staleness_and_offline_status(self):
        """Verify status transition to 'stale' and 'offline' based on last_seen elapsed time."""
        test_edge = f"test-stale-node-{uuid.uuid4().hex[:6]}"
        register_or_update_edge_node(edge_id=test_edge, source_id="mock:test")

        # Fresh node is active
        node = get_edge_node(test_edge)
        self.assertIsNotNone(node)
        self.assertEqual(node["status"], "active")

        # Artificially age last_seen to 10 seconds ago -> stale
        ten_sec_ago = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
        EDGE_NODES[test_edge]["last_seen"] = ten_sec_ago
        node_stale = get_edge_node(test_edge)
        self.assertEqual(node_stale["status"], "stale")
        self.assertTrue(node_stale["is_connected"])

        # Artificially age last_seen to 45 seconds ago -> offline
        forty_five_sec_ago = (datetime.now(timezone.utc) - timedelta(seconds=45)).isoformat()
        EDGE_NODES[test_edge]["last_seen"] = forty_five_sec_ago
        node_offline = get_edge_node(test_edge)
        self.assertEqual(node_offline["status"], "offline")
        self.assertFalse(node_offline["is_connected"])


if __name__ == "__main__":
    unittest.main()
