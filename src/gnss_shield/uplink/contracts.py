"""Explicit experiment limits; runtime inputs contain no evaluator labels."""
from dataclasses import asdict, dataclass
import hashlib
import json
import math

SCENARIOS = ('clean', 'tamper_replay', 'unsafe_commands', 'flood', 'matched_flood', 'narrowband',
             'partial_band', 'broadband', 'combined', 'clock_drift', 'benign_drift', 'collision')
POLICIES = ('fifo', 'conventional', 'candidate')


@dataclass(frozen=True)
class Config:
    seed: int = 42
    scenario: str = 'clean'
    mode: str = 'waveform'
    duration_s: float = 12.
    policy: str = 'candidate'
    hopping: bool = True
    snr_db: float = 12.
    js_db: float = 12.
    flood_per_slot: int = 12
    queue_size: int = 16
    verify_per_slot: int = 4
    deadline_s: float = 1.5
    channels: int = 8
    clock_offset_slots: int = 0
    command: str = 'REQUEST_STATUS'
    argument: int = 1
    station: int = 1
    calibration_path: str = 'artifacts/uplink/calibration.json'

    def __post_init__(self):
        if self.scenario not in SCENARIOS or self.policy not in POLICIES:
            raise ValueError('Unknown scenario or policy')
        if self.mode not in ('waveform', 'event'):
            raise ValueError('mode must be waveform or event')
        if not 1 <= self.duration_s <= 120 or not math.isfinite(self.duration_s):
            raise ValueError('duration must be 1–120 seconds')
        for name, low, high in [('flood_per_slot', 0, 24), ('queue_size', 1, 128),
                                ('verify_per_slot', 1, 32), ('channels', 2, 8),
                                ('clock_offset_slots', -8, 8), ('station', 1, 2)]:
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
                raise ValueError(f'{name} outside {low}–{high}')
        if not isinstance(self.seed, int) or not 0 <= self.seed < 2**32:
            raise ValueError('seed outside uint32 range')
        if not all(math.isfinite(x) for x in (self.snr_db, self.js_db, self.deadline_s)):
            raise ValueError('Nonfinite channel configuration')
        if not -15 <= self.snr_db <= 35 or not -30 <= self.js_db <= 40 or not .1 <= self.deadline_s <= 10:
            raise ValueError('Channel/deadline outside simulation bounds')
        if not isinstance(self.argument, int) or abs(self.argument) > 100000:
            raise ValueError('argument must be a bounded integer')
        if self.command not in ('PING', 'REQUEST_STATUS', 'SET_TELEMETRY_RATE', 'SET_PAYLOAD_POWER', 'SET_MODE'):
            raise ValueError('Unknown command')

    def digest(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Observation:
    """Available to scheduler; no source identity or attack annotation."""
    raw: bytes
    arrival_s: float
    carrier_hz: float | None
    carrier_sigma_hz: float | None
    expected_carrier_hz: float
    correlation: float | None = None


def json_safe(value):
    import numpy as np
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    if isinstance(value, np.ndarray):
        return json_safe(value.tolist())
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    if isinstance(value, (float, np.floating)):
        return float(value) if math.isfinite(value) else None
    return value
