"""Unit tests for EdgeBuffer storage cap enforcement and pressure policies.

Validates:
1. Storage byte calculation and 13 MB default cap.
2. Policy 1 (FIFO Oldest Deletion): Oldest P3 metrics evicted first to protect recent history.
3. Policy 2 (Decreasing Interpolation / Decimation): Under storage pressure, incoming routine metrics
   are downsampled (lower frequency) and historical metrics are thinned out while preserving P0 incidents.
4. Dynamic switching between policies via set_storage_policy().
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
import unittest
import uuid

from app.edge.buffer import EdgeBuffer, EdgePayload
from app.schema.contracts import PriorityTier


class TestStorageCapAndPressurePolicies(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_storage_cap.db")

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_payload(
        self,
        index: int,
        priority: PriorityTier = PriorityTier.P3_METRIC,
        extra_bytes: int = 1024,
    ) -> EdgePayload:
        """Create a payload with arbitrary size for predictable disk storage testing."""
        # Attach dummy payload data to consume measurable SQLite bytes
        dummy_data = "x" * extra_bytes
        return EdgePayload(
            payload_id=f"payload-{index}-{uuid.uuid4().hex[:6]}",
            frame_index=index,
            sequence_number=index,
            timestamp_ms=time.time() * 1000 + index,
            priority=priority,
            system_metrics={"pad": dummy_data},
        )

    def test_01_default_storage_cap_and_stats(self):
        """Verify 13 MB default cap is set and reported in buffer stats."""
        buf = EdgeBuffer(max_size=100, db_path=self.db_path)
        stats = buf.get_stats()
        self.assertEqual(stats["max_storage_bytes"], 13 * 1024 * 1024)
        self.assertEqual(stats["storage_policy"], "fifo")
        self.assertFalse(stats["storage_pressure_active"])
        self.assertFalse(stats["storage_capped"])

    def test_02_fifo_oldest_deletion_policy(self):
        """In FIFO mode, when storage cap is exceeded, oldest records are evicted."""
        # Set a tight storage cap (e.g. 50 KB)
        tight_cap = 50 * 1024
        buf = EdgeBuffer(
            max_size=200,
            db_path=self.db_path,
            max_storage_bytes=tight_cap,
            storage_policy="fifo",
        )

        # Push 40 payloads each ~3KB
        pushed = []
        for i in range(40):
            p = self._create_payload(index=i, priority=PriorityTier.P3_METRIC, extra_bytes=2500)
            admitted, evicted = buf.push_with_result(p)
            self.assertTrue(admitted)
            pushed.append(p)

        stats = buf.get_stats()
        # Verify drops occurred
        self.assertGreater(stats["total_dropped"], 0)
        self.assertGreater(stats["drops_by_tier"]["P3"], 0)

        # In FIFO mode, the oldest records (e.g. payload index 0, 1, 2) should have been evicted
        surviving_indices = [p.frame_index for p in buf.peek_batch(100)]
        self.assertNotIn(0, surviving_indices)
        self.assertIn(39, surviving_indices)  # Newest should survive

    def test_03_decreasing_interpolation_decimation_policy(self):
        """In Decimate mode, routine metrics are downsampled and thinned to preserve timeline."""
        # Set a tight cap of 60 KB
        cap = 60 * 1024
        buf = EdgeBuffer(
            max_size=200,
            db_path=self.db_path,
            max_storage_bytes=cap,
            storage_policy="decimate",
        )

        # Insert a critical P0 incident payload early
        p0_incident = self._create_payload(index=0, priority=PriorityTier.P0_INCIDENT, extra_bytes=2000)
        admitted, _ = buf.push_with_result(p0_incident)
        self.assertTrue(admitted)

        # Push subsequent routine P3 metrics
        for i in range(1, 40):
            p = self._create_payload(index=i, priority=PriorityTier.P3_METRIC, extra_bytes=2500)
            buf.push_with_result(p)

        stats = buf.get_stats()
        # Verify decimation occurred
        self.assertGreater(stats["decimated_count"], 0)
        self.assertEqual(stats["storage_policy"], "decimate")

        # Critical P0 incident MUST NOT be dropped by decimation
        surviving_ids = [p.payload_id for p in buf.peek_batch(100)]
        self.assertIn(p0_incident.payload_id, surviving_ids)

    def test_04_dynamic_policy_switching(self):
        """Verify dynamic switching between FIFO and Decimate policies."""
        buf = EdgeBuffer(max_size=50, db_path=self.db_path, storage_policy="fifo")
        self.assertEqual(buf.storage_policy, "fifo")

        buf.set_storage_policy("decimate", max_storage_mb=10.0)
        self.assertEqual(buf.storage_policy, "decimate")
        self.assertEqual(buf.max_storage_bytes, 10 * 1024 * 1024)

        buf.set_storage_policy("fifo")
        self.assertEqual(buf.storage_policy, "fifo")
        self.assertEqual(buf.max_storage_bytes, 10 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
