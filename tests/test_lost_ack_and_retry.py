"""Unit tests for Controlled Lost ACK Injection, Retries, and Idempotent Deduplication Accounting."""
from __future__ import annotations

import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.edge.buffer import EdgePayload
from app.edge.demo import DemoController
from app.edge.demo_api import create_demo_app
from app.edge.service import EdgeService


class MockHTTPResponse(io.BytesIO):
    def __init__(self, data: bytes, status: int = 200):
        super().__init__(data)
        self.status = status


def make_ack_response(request, deduplicated: bool = False):
    package = json.loads(request.data)
    num_frames = len(package["frames"])
    ingested = 0 if deduplicated else num_frames
    deduped = num_frames if deduplicated else 0
    ack_data = {
        "status": "ack",
        "edge_id": package["edge_id"],
        "batch_id": package["batch_id"],
        "frames_ingested": ingested,
        "frames_deduplicated": deduped,
        "acknowledged_payload_ids": [p["payload_id"] for p in package["frames"]],
        "controls": {},
    }
    return MockHTTPResponse(json.dumps(ack_data).encode(), status=200)


class TestLostAckAndRetryAccounting(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.model_patch = patch.object(EdgeService, "_init_model")
        self.model_patch.start()
        self.addCleanup(self.model_patch.stop)
        self.addCleanup(self.tmp.cleanup)

        self.db_path = str(Path(self.tmp.name) / "edge.db")
        self.service = EdgeService(db_path=self.db_path)
        self.service.demo = DemoController(self.service)

    def payload(self, name: str) -> EdgePayload:
        return EdgePayload(payload_id=name, boot_id=self.service.boot_id)

    def test_01_controlled_lost_ack_and_retry_accounting(self):
        """Simulate lost ACK: first sync is dropped after server commit, second sync deduplicates."""
        s = self.service
        # Enqueue 3 payloads
        for i in range(3):
            s.admit_payload(self.payload(f"p-{i}"))

        self.assertEqual(s.buffer.size(), 3)
        self.assertEqual(s._sync_retries, 0)
        self.assertEqual(s._sync_deduplicated, 0)

        # Arm the lost ACK injector for 1 batch
        s.demo.simulate_lost_ack(1)
        self.assertEqual(s._lost_ack_batches_remaining, 1)

        # Step 1: First sync attempt. Backend commits, but edge raises simulated lost ACK
        sync_call_count = 0

        def transport_handler(request, **kwargs):
            nonlocal sync_call_count
            sync_call_count += 1
            # First attempt: backend would ingest
            # Second attempt: backend would deduplicate
            return make_ack_response(request, deduplicated=(sync_call_count > 1))

        with patch("urllib.request.urlopen", side_effect=transport_handler):
            s._sync_once()

        # The ACK was dropped!
        # Payloads MUST still be in edge buffer (never dropped without ACK)
        self.assertEqual(s.buffer.size(), 3)
        self.assertFalse(s.is_connected)
        self.assertIn("Simulated lost acknowledgement", s._sync_error)
        self.assertEqual(s._sync_retries, 0)
        self.assertEqual(s._sync_deduplicated, 0)
        self.assertEqual(s._lost_ack_batches_remaining, 0)

        # Step 2: Second sync attempt (Retry).
        with patch("urllib.request.urlopen", side_effect=transport_handler):
            s._sync_once()

        # Backend returned frames_deduplicated: 3
        # Edge MUST register retry and deduplication
        self.assertEqual(s._sync_retries, 1)
        self.assertEqual(s._sync_deduplicated, 3)
        self.assertTrue(s.is_connected)
        self.assertIsNone(s._sync_error)
        # Buffer MUST now be empty since ACK was accepted
        self.assertEqual(s.buffer.size(), 0)

    def test_02_demo_api_lost_ack_endpoint(self):
        """Verify POST /api/demo/lost_ack triggers the injector and returns snapshot."""
        s = self.service
        app = create_demo_app(s)
        client = TestClient(app)

        res = client.post("/api/demo/lost_ack", json={"count": 2})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["edge_id"], s.edge_id)
        self.assertEqual(s._lost_ack_batches_remaining, 2)

        # Verify event was recorded
        event_types = [e["type"] for e in data["events"]]
        self.assertIn("lost_ack_simulator_armed", event_types)


if __name__ == "__main__":
    unittest.main()
