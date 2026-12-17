"""Deterministic navigation and telemetry epochs. Evaluator data is kept separately."""
from dataclasses import dataclass
import json
import numpy as np
import pandas as pd

from gnss_shield.sim import generate
from gnss_shield.detect import observations
from gnss_shield.evaluate import run_filter
from gnss_shield.nav import enu_rotation, lla_to_ecef

PRESETS = {
    "Unknown disturbance": ("recovery", "clean_clear_sky"),
    "Healthy constellation": ("clean_clear_sky", "clean_clear_sky"),
    "Gradual drift": ("gradual_navigation_deception", "clean_clear_sky"),
    "Regional anomaly": ("recovery", "recovery"),
    "Link isolation": ("clean_clear_sky", "clean_clear_sky"),
    "Urban reflections": ("clean_urban_multipath", "clean_clear_sky"),
    "Mixed faults": ("mixed_faults", "clean_clear_sky"),
}
ORIGINS = {"RX-A": (6.9271, 79.8612, 10.), "RX-B": (7.2083, 79.8358, 10.)}


@dataclass
class Clock:
    epoch: int = 0
    running: bool = False
    anchor: float = 0.
    speed: int = 1

    def read(self, now, end):
        if not self.running:
            return self.epoch
        current = min(end, self.epoch + int(max(0, now-self.anchor)*self.speed))
        if current == end:
            self.seek(end)
        return current

    def seek(self, epoch):
        self.epoch = epoch
        self.running = False

    def play(self, now, end, speed):
        self.epoch = 0 if self.epoch == end else self.epoch
        self.anchor, self.speed, self.running = now, speed, True


@dataclass
class Mission:
    scenario_id: str
    satellites: np.ndarray
    receivers: dict
    evaluation: dict
    ranges: dict

    @property
    def end(self):
        return len(self.satellites)-1

    def export(self):
        def records(table):
            return json.loads(table.to_json(orient="records", double_precision=12))
        return json.dumps(dict(schema_version=1, scenario_id=self.scenario_id,
            provenance="synthetic", origins_lla=ORIGINS, satellites_ecef_m=self.satellites.tolist(),
            ranges_m={k:records(pd.DataFrame(v)) for k,v in self.ranges.items()},
            receivers={k:records(v) for k,v in self.receivers.items()},
            evaluation={k:records(v) for k,v in self.evaluation.items()}), allow_nan=False)


def build(preset, seed, model, duration=120):
    families = PRESETS[preset]
    if any(s in (*model.train_groups, *model.calibration_groups) for s in (seed, seed+1)):
        raise ValueError("Choose a seed outside the training and calibration groups.")
    satellites = None
    receivers, evaluation, ranges = {}, {}, {}
    scenario_id = f"v1/{preset}/{seed}/{duration}"
    for index, (node, origin) in enumerate(ORIGINS.items()):
        m, truth = generate(families[index], seed+index, duration, origin=origin, constellation=satellites)
        satellites = m.satellites_ecef_m
        obs = observations(m)
        fusion, _, _, _ = run_filter(m, obs, model, 'unprotected_fusion')
        shield, _, log, _ = run_filter(m, obs, model, 'hybrid_shield')
        for name, track in [('gnss',obs['fixes']), ('fusion',fusion), ('shield',shield)]:
            log[[name+'_e_m', name+'_n_m']] = track
        log['sequence'] = np.arange(len(m.t))
        log['node_id'] = node
        log['event_id'] = [f"{scenario_id}/{node}/{t}" for t in log.sequence]
        log['range_count'] = np.isfinite(m.pseudorange_m).sum(axis=1)
        link = np.ones(len(m.t), dtype=bool)
        if preset == 'Link isolation' and index == 0:
            link[(m.t >= duration*.3) & (m.t < duration*.7)] = False
        log['delivered'] = link
        log['received_epoch'] = np.maximum.accumulate(np.where(link, log.sequence, -1))
        log['age_s'] = log.sequence - log.received_epoch
        evaluation[node] = pd.DataFrame(dict(fault=truth.anomalous, east_m=truth.position_enu_m[:,0],
            north_m=truth.position_enu_m[:,1]))
        for name in ('gnss','fusion','shield'):
            diff = log[[name+'_e_m',name+'_n_m']].to_numpy()-truth.position_enu_m[:,:2]
            evaluation[node][name+'_error_m'] = np.linalg.norm(diff, axis=1)
        receivers[node], ranges[node] = log, m.pseudorange_m
    return Mission(scenario_id, satellites, receivers, evaluation, ranges)


def received(mission, node, epoch):
    table = mission.receivers[node]
    return table.iloc[int(table.received_epoch.iloc[epoch])]


def receiver_xyz(node, row):
    origin = ORIGINS[node]
    offset = [row.shield_e_m, row.shield_n_m, 0.]
    return lla_to_ecef(*origin) + np.asarray(offset) @ enu_rotation(origin)

def replay_settings(payload):
    """Read only supported run parameters. The UI verifies regenerated trace contents."""
    if not isinstance(payload,dict) or payload.get('schema_version')!=1:
        raise ValueError('Expected a version 1 mission trace.')
    pieces=str(payload.get('scenario_id','')).split('/')
    if len(pieces)!=4 or pieces[0]!='v1' or pieces[1] not in PRESETS or pieces[3]!='120':
        raise ValueError('This trace does not match a supported mission preset.')
    seed=int(pieces[2])
    if not 0<=seed<=99999:
        raise ValueError('Seed outside the mission range.')
    return pieces[1],seed
