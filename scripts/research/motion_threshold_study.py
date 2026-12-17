"""Re-run the saved synthetic suite with paired motion-innovation limits."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import chi2

from gnss_shield.detect import observations
from gnss_shield.evaluate import get_model, run_filter
from gnss_shield.sim import FAMILIES, generate


def main():
    root = Path(__file__).resolve().parents[2]
    model = get_model()
    percentiles = (.95, .99, .999, .9999, .99999)
    rows = []
    for family in FAMILIES:
        for stress in (False, True):
            for seed in range(410, 415):
                directory = root / 'artifacts' / f'{family}-{seed}-ood{int(stress)}'
                measurements, truth = generate(family, seed, 120, .006, stress)
                obs = observations(measurements)
                with np.load(directory / 'tracks.npz') as saved:
                    np.testing.assert_array_equal(truth.anomalous, saved['labels'])
                    np.testing.assert_allclose(truth.position_enu_m, saved['truth'])
                    np.testing.assert_allclose(obs['fixes'], saved['raw_gnss'], equal_nan=True)
                    baseline_track = saved['hybrid_shield']
                saved_log = pd.read_parquet(directory / 'hybrid_shield.parquet')
                for q in percentiles:
                    limit = float(chi2.ppf(q, 2))
                    track, _, log, _ = run_filter(measurements, obs, model, 'hybrid_shield',
                                                  motion_nis_limit=limit)
                    if q == .999:
                        np.testing.assert_allclose(track, baseline_track, rtol=1e-9, atol=1e-9)
                        for field in ('anomaly_flag', 'position_usable', 'action', 'status'):
                            np.testing.assert_array_equal(log[field], saved_log[field])
                    labels = truth.anomalous
                    flags = log.anomaly_flag.to_numpy(bool)
                    usable = log.position_usable.to_numpy(bool)
                    errors = np.linalg.norm(track - truth.position_enu_m[:, :2], axis=1)
                    if not np.isfinite(errors).all():
                        raise ValueError('unexpected missing estimate in saved suite')
                    rows.append(dict(family=family, stress=stress, seed=seed, percentile=q,
                                     nis_limit=limit, clean_epochs=int((~labels).sum()),
                                     fault_epochs=int(labels.sum()), fp=int((flags & ~labels).sum()),
                                     tp=int((flags & labels).sum()), unavailable_epochs=int((~usable).sum()),
                                     unavailable_s=float(np.diff(measurements.t)[~usable[:-1]].sum()),
                                     rmse_m=float(np.sqrt(np.mean(errors**2)))))
        print(f'Finished {family}', flush=True)
    df = pd.DataFrame(rows)
    out = root / 'reports' / 'motion-threshold'
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / 'paired-runs.csv', index=False)
    summary = []
    for q, group in df.groupby('percentile'):
        summary.append(dict(percentile=q, limit=group.nis_limit.iloc[0], trajectories=len(group),
                            false_alert_rate=group.fp.sum()/group.clean_epochs.sum(),
                            fault_recall=group.tp.sum()/group.fault_epochs.sum(),
                            mean_unavailable_s=group.unavailable_s.mean(),
                            mean_rmse_m=group.rmse_m.mean(),
                            fp=int(group.fp.sum()), tp=int(group.tp.sum()),
                            clean_epochs=int(group.clean_epochs.sum()),fault_epochs=int(group.fault_epochs.sum())))
    (out / 'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
