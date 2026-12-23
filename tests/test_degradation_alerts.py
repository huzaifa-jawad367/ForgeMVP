"""Time-driven degradation lifecycle checks without sleeps or inference models."""
import json
import tempfile
import unittest
from pathlib import Path

from app.alerts import DegradationAlerts


def policy():
    return dict(category='blur', label='Defocus blur', metric='blur_score', unit='variance',
                direction='below', threshold=50, clear_threshold=60,
                confirmation_seconds=5, recovery_seconds=5, stability_percent=5,
                change_percent=5, cooldown_seconds=600, value_floor=1,
                max_sample_gap_seconds=10)


class DegradationAlertTests(unittest.TestCase):
    def engine(self, **changes):
        config = policy()
        config.update(changes)
        return DegradationAlerts(configs=[config])

    def sample(self, engine, value, now):
        return engine.observe({'blur_score': value}, now)

    def state(self, engine, now):
        return engine.snapshot(now)[0]

    def open(self, engine, value=20, start=0):
        self.assertEqual(self.sample(engine, value, start), [])
        events = self.sample(engine, value, start + 5)
        self.assertEqual([event['type'] for event in events], ['opened'])
        return events[0]

    def test_requires_stable_duration_then_suppresses_frames(self):
        engine = self.engine()
        self.assertEqual(self.sample(engine, 20, 0), [])
        self.assertEqual(self.sample(engine, 20.5, 4), [])
        event = self.sample(engine, 21, 5)[0]
        self.assertEqual(event['type'], 'opened')
        self.assertEqual(self.state(engine, 5)['cooldown_remaining_seconds'], 600)
        for now in range(6, 100):
            self.assertEqual(self.sample(engine, 20.5, now), [])

    def test_gradual_drift_resets_anchored_stability(self):
        engine = self.engine()
        for value, now in [(20, 0), (20.8, 2), (21.6, 4), (22.4, 6), (23.2, 8)]:
            self.assertEqual(self.sample(engine, value, now), [])
        self.assertEqual(self.state(engine, 8)['phase'], 'qualifying')
        self.assertEqual(self.sample(engine, 23.2, 12), [])
        self.assertEqual(self.sample(engine, 23.2, 13)[0]['type'], 'opened')

    def test_new_categories_have_independent_gates(self):
        blur = policy()
        noise = dict(blur, category='sensor_noise', label='Sensor noise', metric='noise_score',
                     direction='above', threshold=8, clear_threshold=6)
        engine = DegradationAlerts(configs=[blur, noise])
        engine.observe(dict(blur_score=20, noise_score=2), 0)
        self.assertEqual([event['category'] for event in engine.observe(dict(blur_score=20, noise_score=2), 5)], ['blur'])
        engine.observe(dict(blur_score=20, noise_score=12), 6)
        events = engine.observe(dict(blur_score=20, noise_score=12), 11)
        self.assertEqual([event['category'] for event in events], ['sensor_noise'])

    def test_change_waits_for_cooldown_and_current_stability(self):
        engine = self.engine(cooldown_seconds=10)
        self.open(engine)
        self.assertEqual(self.sample(engine, 10, 6), [])
        self.assertEqual(self.sample(engine, 10, 11), [])
        self.assertEqual(self.sample(engine, 10, 14), [])
        event = self.sample(engine, 10, 15)[0]
        self.assertEqual(event['type'], 'changed')
        self.assertEqual(event['previous_value'], 20)
        self.assertEqual(event['value'], 10)

    def test_unchanged_fault_emits_reminder_only_at_gate(self):
        engine = self.engine(cooldown_seconds=10)
        self.open(engine)
        self.assertEqual(self.sample(engine, 20, 10), [])
        self.assertEqual(self.sample(engine, 20, 14), [])
        self.assertEqual(self.sample(engine, 20, 15)[0]['type'], 'reminder')

    def test_default_ten_minute_gate_with_continuous_observations(self):
        engine = self.engine()
        self.open(engine)
        for now in range(6, 605):
            self.assertEqual(self.sample(engine, 20, now), [])
        self.assertEqual(self.sample(engine, 20, 605)[0]['type'], 'reminder')

    def test_default_categories_detect_and_recover_independently(self):
        engine = DegradationAlerts()
        faulty = dict(blur_score=20, noise_score=12, brightness=20, processing_time_ms=1500)
        self.assertEqual(engine.observe(faulty, 0), [])
        self.assertEqual({event['category'] for event in engine.observe(faulty, 5)},
                         {'blur', 'sensor_noise', 'lighting_reduction', 'processing_delay'})
        healthy = dict(blur_score=100, noise_score=2, brightness=100, processing_time_ms=300)
        self.assertEqual(engine.observe(healthy, 6), [])
        recovered = engine.observe(healthy, 11)
        self.assertEqual(len(recovered), 4)
        self.assertTrue(all(event['type'] == 'recovered' for event in recovered))

    def test_exact_change_boundary_is_not_significant(self):
        engine = self.engine(cooldown_seconds=10)
        self.open(engine)
        engine.observe({'blur_score': 21}, 10)
        self.assertEqual(self.sample(engine, 21, 15)[0]['type'], 'reminder')

    def test_floor_controls_band_near_zero(self):
        engine = self.engine(cooldown_seconds=10)
        self.open(engine, value=0)
        engine.observe({'blur_score': .04}, 10)
        self.assertEqual(self.sample(engine, .04, 15)[0]['type'], 'reminder')
        engine.observe({'blur_score': .11}, 20)
        self.assertEqual(self.sample(engine, .11, 25)[0]['type'], 'changed')

    def test_observation_gap_cannot_satisfy_confirmation(self):
        engine = self.engine()
        engine.observe({'blur_score': 20}, 0)
        self.assertEqual(self.sample(engine, 20, 60), [])
        self.assertEqual(self.sample(engine, 20, 64), [])
        self.assertEqual(self.sample(engine, 20, 65)[0]['type'], 'opened')

    def test_stale_snapshot_and_missing_invalid_values_require_new_dwell(self):
        for invalid in (None, float('nan'), float('inf'), True, '20'):
            with self.subTest(invalid=invalid):
                engine = self.engine()
                self.sample(engine, 20, 0)
                self.assertEqual(self.sample(engine, invalid, 4), [])
                self.assertTrue(self.state(engine, 4)['stale'])
                self.assertEqual(self.sample(engine, 20, 5), [])
                self.assertEqual(self.sample(engine, 20, 10)[0]['type'], 'opened')
                self.assertTrue(self.state(engine, 21)['stale'])

    def test_transient_fault_and_hysteresis_do_not_flood_recovery(self):
        engine = self.engine()
        self.sample(engine, 20, 0)
        self.assertEqual(self.sample(engine, 70, 4), [])
        self.assertEqual(self.state(engine, 4)['phase'], 'healthy')
        self.open(engine, start=5)
        self.assertEqual(self.sample(engine, 55, 11), [])
        self.assertEqual(self.state(engine, 11)['phase'], 'active')
        self.assertEqual(self.sample(engine, 60, 12), [])
        self.assertEqual(self.state(engine, 12)['phase'], 'recovering')
        self.assertEqual(self.sample(engine, 60, 17)[0]['type'], 'recovered')
        self.assertEqual(self.state(engine, 17)['phase'], 'healthy')
        self.assertEqual(self.sample(engine, 80, 18), [])
        self.assertGreater(self.state(engine, 18)['cooldown_remaining_seconds'], 0)

    def test_recovery_requires_continuous_clean_observations(self):
        engine = self.engine()
        self.open(engine)
        self.sample(engine, 70, 6)
        self.sample(engine, 55, 10)
        self.sample(engine, 70, 11)
        self.assertEqual(self.sample(engine, 70, 15), [])
        self.assertEqual(self.sample(engine, 70, 16)[0]['type'], 'recovered')

    def test_resolution_rechecks_persistent_fault_and_is_idempotent(self):
        engine = self.engine()
        opened = self.open(engine)
        events = engine.resolve('blur', opened['id'], 6)
        self.assertEqual(events[0]['type'], 'engineer_recheck')
        self.assertEqual(self.state(engine, 6)['phase'], 'rechecking')
        self.assertEqual(self.state(engine, 6)['cooldown_remaining_seconds'], 0)
        self.assertEqual(engine.resolve('blur', opened['id'], 7), [])
        self.assertEqual(self.sample(engine, 20, 7), [])
        self.assertEqual(engine.resolve('blur', opened['id'], 10), [])
        self.assertEqual(self.sample(engine, 20, 11), [])
        emitted = self.sample(engine, 20, 12)[0]
        self.assertIn(emitted['type'], ('opened', 'changed', 'reminder'))
        self.assertNotEqual(emitted['id'], opened['id'])
        with self.assertRaises(ValueError):
            engine.resolve('blur', opened['id'], 13)

    def test_resolution_does_not_emit_fault_when_condition_recovers(self):
        engine = self.engine()
        opened = self.open(engine)
        engine.resolve('blur', opened['id'], 6)
        self.assertEqual(self.sample(engine, 70, 7), [])
        events = self.sample(engine, 70, 12)
        self.assertEqual([event['type'] for event in events], ['recovered'])
        self.assertEqual(self.sample(engine, 70, 13), [])

    def test_resolution_rejects_wrong_id_unknown_category_and_stale_measurement(self):
        engine = self.engine()
        opened = self.open(engine)
        with self.assertRaises(KeyError):
            engine.resolve('missing', opened['id'], 6)
        with self.assertRaises(ValueError):
            engine.resolve('blur', 'old-event', 6)
        with self.assertRaises(ValueError):
            engine.resolve('blur', opened['id'], 30)

    def test_recovered_episode_reopens_only_after_retained_gate(self):
        engine = self.engine(cooldown_seconds=20)
        self.open(engine)
        self.sample(engine, 70, 6)
        self.sample(engine, 70, 11)
        self.sample(engine, 20, 12)
        self.assertEqual(self.sample(engine, 20, 17), [])
        self.assertEqual(self.sample(engine, 20, 24), [])
        self.assertEqual(self.sample(engine, 20, 25)[0]['type'], 'opened')

    def test_default_configs_cover_all_requested_categories_and_validate(self):
        engine = DegradationAlerts()
        self.assertEqual({state['category'] for state in engine.snapshot(0)},
                         {'blur', 'sensor_noise', 'lighting_reduction', 'processing_delay'})
        for state in engine.snapshot(0):
            self.assertEqual(state['config']['cooldown_seconds'], 600)
            self.assertEqual(state['config']['stability_percent'], 5)
        for changes in (dict(cooldown_seconds=-1), dict(value_floor=0), dict(direction='sideways'),
                        dict(stability_percent=float('nan')), dict(confirmation_seconds=True),
                        dict(clear_threshold=40), dict(max_sample_gap_seconds=0)):
            invalid = policy()
            invalid.update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                DegradationAlerts(configs=[invalid])
        with self.assertRaises(ValueError):
            DegradationAlerts(configs=[policy(), policy()])
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'invalid.json').write_text(json.dumps({'not': 'a policy'}))
            with self.assertRaises(ValueError):
                DegradationAlerts(config_dir=directory)


if __name__ == '__main__':
    unittest.main()
