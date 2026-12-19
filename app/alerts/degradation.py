"""Measured health episodes and notification gates, driven by a monotonic clock."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import json
import math
from pathlib import Path
import uuid


def _finite_number(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


@dataclass(frozen=True)
class AlertConfig:
    category: str
    label: str
    metric: str
    unit: str
    direction: str
    threshold: float
    clear_threshold: float
    confirmation_seconds: float
    recovery_seconds: float
    stability_percent: float
    change_percent: float
    cooldown_seconds: float
    value_floor: float
    max_sample_gap_seconds: float

    def __post_init__(self):
        for field in ('category', 'label', 'metric', 'unit'):
            if not isinstance(getattr(self, field), str) or not getattr(self, field).strip():
                raise ValueError(f'{field} must be a nonempty string')
        for field in ('threshold', 'clear_threshold', 'confirmation_seconds', 'recovery_seconds',
                      'stability_percent', 'change_percent', 'cooldown_seconds', 'value_floor',
                      'max_sample_gap_seconds'):
            value = getattr(self, field)
            if not _finite_number(value) or value < 0:
                raise ValueError(f'{field} must be a finite nonnegative number')
        if self.value_floor == 0 or self.max_sample_gap_seconds == 0:
            raise ValueError('value_floor and max_sample_gap_seconds must be positive')
        if self.stability_percent > 100 or self.change_percent > 100:
            raise ValueError('Percentage bands must be between 0 and 100')
        if self.direction not in ('below', 'above'):
            raise ValueError('direction must be below or above')
        if ((self.direction == 'below' and self.clear_threshold <= self.threshold) or
                (self.direction == 'above' and self.clear_threshold >= self.threshold)):
            raise ValueError('clear_threshold must provide recovery hysteresis')

    def is_fault(self, value):
        return value < self.threshold if self.direction == 'below' else value > self.threshold

    def is_clear(self, value):
        return value >= self.clear_threshold if self.direction == 'below' else value <= self.clear_threshold

    def within_band(self, value, reference, percent):
        allowance = max(abs(reference), self.value_floor) * percent / 100
        return abs(value - reference) <= allowance + 1e-12


class Phase(str, Enum):
    HEALTHY = 'healthy'
    QUALIFYING = 'qualifying'
    ACTIVE = 'active'
    RECOVERING = 'recovering'
    RECHECKING = 'rechecking'


@dataclass
class StableWindow:
    reference: float
    since: float


@dataclass
class NotificationGate:
    next_at: float = 0
    last_event_id: str | None = None
    last_value: float | None = None
    resolved_event_id: str | None = None


class _CategoryMachine:
    def __init__(self, config):
        self.config = config
        self.phase = Phase.HEALTHY
        self.gate = NotificationGate()
        self.candidate = None
        self.recovery_since = None
        self.value = None
        self.last_observed_at = None
        self.last_input_at = None
        self.valid = False
        self.episode_reported = False

    def stale(self, now):
        return (not self.valid or self.last_observed_at is None or
                now - self.last_observed_at > self.config.max_sample_gap_seconds)

    def _event(self, kind, message):
        return dict(id=str(uuid.uuid4()), category=self.config.category, type=kind,
                    value=self.value, previous_value=self.gate.last_value,
                    unit=self.config.unit, message=message)

    def _reset_windows(self):
        self.candidate = None
        self.recovery_since = None
        if self.phase == Phase.QUALIFYING:
            self.phase = Phase.HEALTHY
        elif self.phase == Phase.RECOVERING:
            self.phase = Phase.ACTIVE

    def observe(self, value, now):
        if self.last_input_at is not None and now < self.last_input_at:
            raise ValueError('Observation time must not move backwards')
        self.last_input_at = now
        if not _finite_number(value) or value < 0:
            self.value = None
            self.valid = False
            self._reset_windows()
            return []
        if self.stale(now):
            self._reset_windows()
        self.value = float(value)
        self.valid = True
        self.last_observed_at = now
        config = self.config

        if self.phase in (Phase.HEALTHY, Phase.QUALIFYING) and not config.is_fault(value):
            self.phase = Phase.HEALTHY
            self._reset_windows()
            return []

        if config.is_clear(value):
            self.candidate = None
            if self.recovery_since is None:
                self.recovery_since = now
            self.phase = Phase.RECOVERING
            if now - self.recovery_since < config.recovery_seconds:
                return []
            events = [self._event('recovered', f'{config.label} returned to its healthy range.')] if self.episode_reported else []
            self.phase = Phase.HEALTHY
            self.episode_reported = False
            self._reset_windows()
            return events

        self.recovery_since = None
        if self.phase == Phase.RECOVERING:
            self.phase = Phase.ACTIVE
        if not config.is_fault(value):
            self.candidate = None
            return []
        if self.phase == Phase.HEALTHY:
            self.phase = Phase.QUALIFYING
        if self.candidate is None or not config.within_band(value, self.candidate.reference, config.stability_percent):
            self.candidate = StableWindow(value, now)
        if now - self.candidate.since < config.confirmation_seconds:
            return []
        self.phase = Phase.ACTIVE
        if now < self.gate.next_at:
            return []

        if not self.episode_reported:
            kind = 'opened'
            message = f'{config.label} remained outside its threshold for the confirmation period.'
        elif not config.within_band(value, self.gate.last_value, config.change_percent):
            kind = 'changed'
            message = f'{config.label} changed beyond its configured band and remained stable.'
        else:
            kind = 'reminder'
            message = f'{config.label} persists after the notification cooldown.'
        event = self._event(kind, message)
        self.gate.last_event_id = event['id']
        self.gate.last_value = value
        self.gate.next_at = now + config.cooldown_seconds
        self.gate.resolved_event_id = None
        self.episode_reported = True
        self.candidate = StableWindow(value, now)
        return [event]

    def resolve(self, event_id, now):
        if event_id != self.gate.last_event_id:
            raise ValueError('Alert changed; refresh before resolving it')
        if event_id == self.gate.resolved_event_id:
            return []
        if self.phase not in (Phase.ACTIVE, Phase.RECOVERING, Phase.RECHECKING) or self.stale(now):
            raise ValueError('Only a current alert with fresh measurements can be rechecked')
        if self.last_input_at is not None and now < self.last_input_at:
            raise ValueError('Resolution time must not move backwards')
        self.gate.next_at = now
        self.gate.resolved_event_id = event_id
        self.phase = Phase.RECHECKING
        self.candidate = None
        self.recovery_since = None
        return [self._event('engineer_recheck', f'Engineer requested a fresh check of {self.config.label}; recovery is not yet confirmed.')]

    def snapshot(self, now):
        config = self.config
        stale = self.stale(now)
        confirmation = (max(0, config.confirmation_seconds - (now - self.candidate.since))
                        if self.candidate is not None and not stale else
                        config.confirmation_seconds if self.phase in (Phase.QUALIFYING, Phase.RECHECKING) else 0)
        recovery = (max(0, config.recovery_seconds - (now - self.recovery_since))
                    if self.recovery_since is not None and not stale else 0)
        policy = asdict(config)
        for key in ('category', 'label', 'metric', 'unit'):
            del policy[key]
        return dict(category=config.category, label=config.label, phase=self.phase.value,
                    value=self.value, unit=config.unit, last_event_id=self.gate.last_event_id,
                    cooldown_remaining_seconds=max(0, self.gate.next_at - now),
                    confirmation_remaining_seconds=confirmation, recovery_remaining_seconds=recovery,
                    stale=stale, config=policy)


class DegradationAlerts:
    """Own one episode and emission gate per configured measurement category.

    The caller serializes observe/resolve/snapshot access and supplies monotonic
    seconds. Config files are read at construction; restart to apply file edits.
    """
    def __init__(self, config_dir=None, *, configs=None):
        if config_dir is not None and configs is not None:
            raise ValueError('Provide config_dir or configs, not both')
        if configs is None:
            directory = Path(config_dir) if config_dir is not None else Path(__file__).resolve().parents[2] / 'config' / 'inspection_alerts'
            try:
                files = sorted(directory.glob('*.json'))
                configs = [json.loads(file.read_text(encoding='utf-8')) for file in files]
            except (OSError, ValueError) as error:
                raise ValueError(f'Unable to read alert configuration: {error}') from error
        self._machines = {}
        try:
            for values in configs:
                config = values if isinstance(values, AlertConfig) else AlertConfig(**values)
                if config.category in self._machines:
                    raise ValueError(f'Duplicate alert category: {config.category}')
                self._machines[config.category] = _CategoryMachine(config)
        except (TypeError, ValueError) as error:
            raise ValueError(f'Invalid alert configuration: {error}') from error
        if not self._machines:
            raise ValueError('At least one alert configuration is required')

    @staticmethod
    def _check_time(now):
        if not _finite_number(now) or now < 0:
            raise ValueError('now must be finite monotonic seconds')

    def observe(self, metrics, now):
        self._check_time(now)
        return [event for machine in self._machines.values()
                for event in machine.observe(metrics.get(machine.config.metric), now)]

    def resolve(self, category, event_id, now):
        self._check_time(now)
        if not isinstance(event_id, str) or not event_id:
            raise ValueError('A current alert event ID is required')
        return self._machines[category].resolve(event_id, now)

    def snapshot(self, now):
        self._check_time(now)
        return [machine.snapshot(now) for machine in self._machines.values()]
