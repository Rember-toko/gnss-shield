"""Validated runtime records. Evaluator truth is deliberately a different object."""
from dataclasses import dataclass
import numpy as np


def finite_array(value, shape, name):
    a = np.asarray(value, dtype=float)
    if a.shape != shape or not np.isfinite(a).all():
        raise ValueError(f'{name}: expected finite {shape}, got {a.shape}')
    return a


@dataclass(frozen=True)
class Measurements:
    t: np.ndarray
    satellites_ecef_m: np.ndarray
    pseudorange_m: np.ndarray
    sigma_m: np.ndarray
    cn0_dbhz: np.ndarray
    accel_body_m_s2: np.ndarray
    yaw_rate_rad_s: np.ndarray
    origin_lla_deg_m: tuple = (6.9271, 79.8612, 10.)
    reference_frame: str = 'ENU'
    provenance: str = 'synthetic'
    imu_convention: str = 'level body, gravity removed, x forward, y left'

    def __post_init__(self):
        n = len(self.t)
        finite_array(self.t, (n,), 'time')
        if n < 2 or np.any(np.diff(self.t) <= 0) or self.reference_frame != 'ENU':
            raise ValueError('strict increasing relative seconds and ENU required')
        if self.provenance not in ('synthetic', 'recorded', 'hybrid_replay'):
            raise ValueError('explicit provenance required')
        k = self.satellites_ecef_m.shape[1]
        finite_array(self.satellites_ecef_m, (n, k, 3), 'satellites')
        finite_array(self.sigma_m, (n, k), 'sigma')
        if np.any(self.sigma_m <= 0):
            raise ValueError('positive measurement standard deviations required')
        for key in ('pseudorange_m', 'cn0_dbhz'):
            a = np.asarray(getattr(self, key))
            if a.shape != (n, k) or np.isinf(a).any():
                raise ValueError(f'{key}: missing values must be NaN')
        if self.accel_body_m_s2.shape != (n, 2) or self.yaw_rate_rad_s.shape != (n,):
            raise ValueError('planar IMU shapes invalid')
        if np.isinf(self.accel_body_m_s2).any() or np.isinf(self.yaw_rate_rad_s).any():
            raise ValueError('IMU missingness must be NaN')


@dataclass(frozen=True)
class Truth:
    position_enu_m: np.ndarray
    velocity_enu_m_s: np.ndarray
    anomalous: np.ndarray
    malicious: np.ndarray
    family: str
    seed: int


@dataclass(frozen=True)
class Decision:
    status: str
    action: str
    evidence: tuple
    nis: float | None
    trust: float | None
    uncertainty_valid: bool = True


def gps_to_utc_unix(gps_week, tow_s, gps_minus_utc_s=None):
    """Caller must supply a dated leap-second offset; never guess future leaps."""
    if gps_minus_utc_s is None or gps_week < 0 or not 0 <= tow_s < 604800:
        raise ValueError('GPS week/TOW and explicit dated GPS-UTC offset required')
    return 315964800 + gps_week * 604800 + tow_s - gps_minus_utc_s
