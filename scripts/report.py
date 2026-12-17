"""Build current user-facing reports from measured results; no experiments run here."""
from pathlib import Path
import json
import re
import runpy
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]


def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])


def detection_review(reports, real):
    runs=json.loads((reports/'synthetic_results.json').read_text(encoding='utf-8'))
    modes=('legacy_shield','hybrid_shield'); rows=[]; available_rows=[]
    for mode in modes:
        entries=[run['methods'][mode] for run in runs]
        cm=np.sum([entry['detection']['confusion_matrix'] for entry in entries],axis=0)
        tn,fp,fn,tp=cm.ravel()
        rows.append([mode,f"{np.mean([x['horizontal_rmse_m'] for x in entries]):.3f}",
            f'{fp/max(tn+fp,1):.1%}',f'{tp/max(tp+fn,1):.1%}',
            sum(x['detection']['missed_events'] for x in entries)])
        available_counts=np.zeros(4,dtype=int)
        for run in runs:
            folder=ROOT/f"artifacts/{run['family']}-{run['seed']}-ood{int(run['ood'])}"
            log=pd.read_parquet(folder/f'{mode}.parquet')
            with np.load(folder/'tracks.npz') as payload:
                labels=payload['labels'].astype(bool)
            present=log.gnss_available.to_numpy(bool); flags=log.anomaly_flag.to_numpy(bool)
            available_counts += [np.sum(present & ~labels & ~flags),np.sum(present & ~labels & flags),
                                 np.sum(present & labels & ~flags),np.sum(present & labels & flags)]
        atn,afp,afn,atp=available_counts
        available_rows.append([mode,f'{afp/max(atn+afp,1):.1%}',f'{atp/max(atp+afn,1):.1%}'])
    delta=np.array([x['methods']['hybrid_shield']['horizontal_rmse_m']-x['methods']['legacy_shield']['horizontal_rmse_m'] for x in runs])
    recorded=[]
    for receiver,item in real['receivers'].items():
        recorded.append([receiver,*[f"{item['metrics'][m]['test_after_prefix']['horizontal_rmse_m']:.3f}" for m in ('legacy_shield','shield')]])
    text=f'''# Detection and depiction review

## Decision and measured trade-off

Keep a small confirmation rule and explicit missing-evidence handling. Do not claim stronger spoofing recognition: lower false alarms and position error come with lower fault-epoch recall. The legacy policy is retained in research comparisons, without adding another everyday UI option.

Rules were chosen after reviewing the earlier seed-42 and recorded failures, then frozen before fresh synthetic seeds 410–414: 9 families × 2 conditions × 5 seeds = {len(runs)} paired runs. No tuning followed these results. Training seeds 100–107 and calibration 200–204 remain separate. The recorded drive has already been inspected; its suffix is not an independent holdout.

{table(['Policy','Mean run RMSE m','Pooled clean-epoch FPR','Pooled fault-epoch recall','Missed fault events'],rows)}

The total recall above mixes response changes with status semantics: legacy prolonged dropout stays DEGRADED (counted positive), while revised stale dropout becomes UNKNOWN (not a spoofing alert). For a comparison restricted to epochs with GNSS fixes available:

{table(['Policy','GNSS-present clean-epoch FPR','GNSS-present fault-epoch recall'],available_rows)}

Revised RMSE is better in {int(np.sum(delta < -1e-8))}, unchanged in {int(np.sum(np.abs(delta)<=1e-8))}, and worse in {int(np.sum(delta > 1e-8))} of {len(runs)} runs. These descriptive synthetic results are not field validation. Recall includes declared navigation, signal-quality and dropout faults; it is not a confirmed-spoofing recognition rate. Flags count SUSPECT/REJECT/DEGRADED, plus UNKNOWN with actual navigation-anomaly evidence; missing information alone is not a positive spoofing decision. Recovery status remains excluded, consistently for both policies. Full errors include unusable predictions.

Recorded suffix horizontal RMSE:

{table(['Receiver','Legacy Shield m','Revised Shield m'],recorded)}

The M8T result remains catastrophic. The nominal alternate F9P and standalone F9P results do not improve. No reliable real protection gain is demonstrated.

## Small runtime changes

- A first moderate motion disagreement (13.815 < normalized innovation < 100) cautiously downweights GNSS; a second consecutive disagreement rejects it. Extreme innovation (>=100) or an unresolved range-consistency fault rejects immediately. These are engineering thresholds, not calibrated attack probabilities.
- With missing IMU evidence, the system reports UNKNOWN and cautiously uses GNSS instead of claiming an independent motion check. The position is marked unusable. Existing five-fix recovery and 25m discrepancy checks remain.
- More than 30 seconds without an update, or modeled horizontal sigma above 50m, marks the position unusable. The unknown state and the dotted track expose that loss of service; all raw errors remain scored.

## Depiction and removed overkill

The monochrome UI and collapsible left panel remain. Colored tracks retain distinct line styles. Replay now explains each available check with measured value and threshold, shows a modeled 95% position ellipse, shades evaluator-only injected faults, and summarizes response latency, missed events and false alarms. An unavailable position has no confident current-position marker. Recorded replay explicitly marks absent satellite-residual/ML evidence as unavailable. Checks are not summed into a made-up probability or treated as independent votes.

Dropped a scalar cumulative-NIS candidate before shipping: g=max(0,g+min(NIS,20)-3), threshold 8. In the seed-42 development probe it failed to alarm during the gradual fault and also alarmed on benign urban multipath. No new detector package, deep model, receiver stack or path planner was added.

## Research grounding and gaps

[Kujur, Khanafseh and Pervan, Optimal INS Monitor for GNSS Spoofer Tracking Error Detection](https://rosap.ntl.bts.gov/view/dot/79801), DOI 10.33012/navi.629, studies accumulated innovation monitoring with a richer position-domain method. It motivated reviewing temporal evidence; the small rule here does not reproduce that method or inherit its performance claims. The ROSAP metadata was accessible; a separate PMC lead at https://pmc.ncbi.nlm.nih.gov/articles/PMC7454987/ was blocked and was not used as evidence.

Remaining gaps: weak/coherent slow spoofing can evade checks; badly drifting IMU can reject good GNSS; modeled covariance can be overconfident; no authenticated external positioning, real spoofing-positive trial, independent drive or guaranteed rerouting exists. This is anomaly detection and navigation mitigation, not a security protocol or production integrity solution.
'''
    (reports/'DETECTION_REVIEW.md').write_text(text,encoding='utf-8')


def main():
    reports=ROOT/'reports'; real_path=reports/'real_fusion.json'
    if not real_path.exists():
        raise SystemExit('First run: python -m gnss_shield.cli evaluate --suite recorded')
    r=json.loads(real_path.read_text(encoding='utf-8')); rows=[]; checks=[]
    detection_review(reports,r)
    for receiver,item in r['receivers'].items():
        values=[item['metrics'][name]['test_after_prefix'] for name in ('naive_hold','unprotected','shield')]
        rows.append([receiver,values[0]['epochs'],*[f"{v['horizontal_rmse_m']:.2f}" for v in values],f"{values[2]['maximum_m']:.2f}",f"{item['shield_position_usable_fraction']:.1%}"])
        check=item['frame_check']
        checks.append([receiver,check['supporting_motion_windows'],f"{check['prefix_median_forward_course_disagreement_deg']:.2f}",f"{check['prefix_median_rotated_force_up_m_s2']:.3f}"])
    primary=r['receivers']['ublox.f9p.splitter']; frame=pd.read_parquet(ROOT/primary['output_path'])
    out=reports/'figures'; out.mkdir(exist_ok=True)
    fig,(route,error)=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    route.plot(frame.reference_e_m,frame.reference_n_m,color='#222d38',label='Reference',linewidth=2)
    for method,color in [('naive_hold','#b48a51'),('unprotected','#1f7d70'),('shield','#bc5462')]:
        route.plot(frame[f'{method}_e_m'],frame[f'{method}_n_m'],label=method,color=color,linewidth=1)
        error.plot(frame.t_rel_s,frame[f'{method}_error_m'],label=method,color=color,linewidth=1)
    route.set(xlabel='East (m)',ylabel='North (m)',title='Recorded alternate F9P: same input, same reference point')
    route.set_aspect('equal',adjustable='datalim'); route.legend(fontsize=8)
    error.axvspan(0,r['config']['prefix_seconds'],color='grey',alpha=.12,label='Prefix consistency checks')
    error.set(xlabel='Time from IMU start (s)',ylabel='Horizontal error (m)',title='Fusion does not establish a protection improvement')
    error.legend(fontsize=8)
    fig.savefig(out/'real-fusion.png',dpi=150); plt.close(fig)
    real=f'''# Recorded fusion: measured results and limits

The functional recorded replay uses native 400 Hz IMU samples through causal preintegration, actual NMEA fixes, gravity removal and nominal sensor offsets. It compares naive GNSS hold, unprotected fusion and revised Shield on identical sensor inputs; legacy Shield remains in exported metrics. **Shield did not improve the tested nominal drive; on degraded receivers it fails severely.** See [the paired detection review](DETECTION_REVIEW.md).

## Results after the fixed 120-second prefix

{table(['Receiver','Epochs','GNSS hold RMSE m','Fusion RMSE m','Shield RMSE m','Shield max m','Shield usable outputs, full run'],rows)}

Errors include the complete common output timeline, including missing-GNSS periods and predictions marked unusable. Usability masking does not hide failures. Raw-fix-only errors in REAL_SESSION_VALIDATION.md use different coverage and must not be compared directly with these full-timeline values. The 131-second standalone F9P gap remains present. The prefix was used for a sensor-only frame check, not reference-driven fitting. The suffix is from the same capture, not an independent test drive. Original filter/noise settings preceded reference-error comparison; the confirmation revision followed review of earlier failures. This drive is therefore development evidence. Fresh synthetic seeds and legacy comparisons are documented in DETECTION_REVIEW.md.

![Recorded primary receiver fusion](figures/real-fusion.png)

## What the filter does

State: ENU position, velocity and body accelerometer bias (nine scalars). Recorded AHRS quaternions rotate specific force into ENU; modeled local gravity is subtracted. Native samples are integrated between GNSS updates, with no sensor-gap extrapolation. Position and velocity propagate using the IMU integral; GNSS corrects the state through a covariance update. Attitude is supplied by the sensor, not estimated by a new full strapdown filter. Gyro remains available in the native recording; this implementation uses its AHRS attitude product rather than integrating a second attitude solution.

The filter starts from GNSS with an uncertain zero-velocity prior. Neither reference positions, reference attitudes, future reference timestamps nor fault labels enter the runtime. The output clock comes from sensor UTC, at one second intervals. Only the evaluator loads SPAN reference truth after runtime results have been computed.

## Frame and gravity evidence

[Xsens MTi 10/100 manual](https://www.xsens.com/hubfs/Downloads/usermanual/MTi_usermanual.pdf), section 5.2, defines the default local frame and body/world orientation relationship. The [ROS xsens_driver documentation](https://index.ros.org/p/xsens_driver/) lists ENU as its default; its default covariance values match the recording's fields. UrbanNav's pinned extrinsic file states body x right, y forward and z up. The capture's actual configuration file is unavailable: the convention is supported by documentation and prefix checks, not independently certified.

{table(['Receiver','Moving prefix windows','Median absolute course difference deg','Median rotated up force m/s²'],checks)}

No yaw or clock correction was fitted to reference truth. Gravity uses a latitude/height model derived from the first GNSS fix. The antenna and SPAN offsets are interpreted from the source extrinsic comments as sensor origins in the IMU body frame; exact receiver-specific mounting and transform naming remain uncertain. Do not treat centimetre differences as validated gains. GNSS covariance is unavailable in these NMEA fixes: the configured 3m horizontal/5m vertical sigmas are explicit assumptions, not source-reported uncertainty. Process/attitude noise and changing-rotation bias-noise propagation are approximations; measured 95% covariance coverage is exported in real_fusion.json.

## Protection failure and usability

Recorded data does not expose the synthetic ML feature schema or corrected satellite residuals. Those features are **unavailable**, not filled with made-up values. This replay tests the revised innovation confirmation and recovery policy only. Long rejection can make inertial drift worse than faulty GNSS. After 30 seconds without an accepted update, or modeled horizontal sigma above 50m, Shield output is explicitly marked unusable. These are service limits, not a guarantee of accuracy. Full divergent tracks and errors are retained.

The everyday recorded view shows ordinary fusion; the divergent Shield track is an explicit experimental comparison. There are no confirmed attack labels, so spoofing recall is not identifiable and an anomaly/rejection is not proof of malicious activity. This one drive does not establish generalization or production navigation integrity.

## Reproduce

```powershell
.venv\\Scripts\\python -m gnss_shield.cli evaluate --suite recorded
.venv\\Scripts\\python scripts/report.py
.venv\\Scripts\\python scripts/check.py
```

Configuration: configs/recorded-fusion.yaml, SHA256 `{r['config_sha256']}`. Full results: real_fusion.json and artifacts/recorded/urbannav-medium/*-fusion.parquet. Original raw inputs and acquisition hashes are unchanged.
'''
    (reports/'REAL_FUSION.md').write_text(real,encoding='utf-8')
    test_log=reports/'logs/shield-tests.txt'
    matches=re.findall(r'(\d+) passed',test_log.read_text(encoding='utf-8',errors='replace')) if test_log.exists() else []
    passed=matches[-1] if matches else 'See verification.json'
    synth=pd.read_csv(reports/'synthetic_summary.csv')
    pivot=synth.pivot_table(index=['family','ood'],columns='mode',values='rmse_m')
    negative=pivot[pivot.hybrid_shield>pivot.naive_gnss]
    summary=f'''# GNSS Shield — current build

The simplified local system is functional: repeatable synthetic navigation, actual digital I/Q processing, recorded GNSS/IMU replay, uncertainty/decision views and a one-click launcher. Real protection remains experimental and can fail; this is a research/demo tool, not a certified navigation product.

Start with **start-mission-control.bat**. New installations use **setup.bat**. Read [the simple guide](../docs/SYSTEM_GUIDE.md), [change log](../CHANGELOG.md) and [cleanup assessment](../docs/BUILD_SCOPE.md).

## Measured evidence

- Core regression suite: **{passed} tests passed**; verification.json and logs/shield-tests.txt contain current checks.
- Synthetic comparison artifacts retain 90 scenario/condition runs with five paired trajectory seeds per stratum. Protection is worse in **{len(negative)} of 18** scenario/condition mean comparisons; details remain in synthetic_results.json and synthetic_summary.csv. More correlated windows are not more independent evidence.
- [Detection revision and paired legacy comparison](DETECTION_REVIEW.md): fresh seeds 410–414 show lower average position error and fewer false alarms, with substantially lower fault-epoch recall. This trade-off does not establish stronger spoofing detection.
- Recorded inputs: 132.4 MB, 314,194 IMU samples, 787 reference epochs; checksums verified. See [source/format audit](REAL_SESSION_VALIDATION.md).
- [Real fusion comparison](REAL_FUSION.md): ordinary fusion on the alternate F9P has about 4m horizontal RMSE in the suffix. Shield worsens that result and can diverge badly on the degraded receivers. Every failure remains in real_fusion.json; unusable predictions are flagged rather than hidden.
- Digital I/Q: deterministic C/A fixture supports real PSD/correlation without upstream installs; the separately acquired TEXBAT excerpt remains usable. This branch does not decode samples into navigation positions.
- Historical unchanged upstream comparisons, original notices and license records are retained as optional research evidence. They are not startup dependencies.

## Scope and limits

The original larger specification is preserved under docs/reference. The user's simplification request narrows the maintained application to the working paths above. Full software receivers, deep learning, generic multi-dataset frameworks, mandatory external simulator adapters and a new full 3D attitude estimator are outside this build. This removes unfinished promises rather than labelling them complete.

No real spoofing-positive positioning experiment, independent-drive generalization, certified protection bounds or guaranteed recovery has been established. Coordinate convention, lever-arm and sensor-noise assumptions are stated in the recorded report. Desktop and narrow-viewport browser checks are documented in docs/MISSION_CONTROL.md. Streamlit AppTest covers receiver and policy changes.
'''
    (reports/'FINAL_EVALUATION.md').write_text(summary,encoding='utf-8')
    print('Updated reports/REAL_FUSION.md, FINAL_EVALUATION.md and figures/real-fusion.png')


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uplink', action='store_true', help='run the synthetic uplink study and write its report')
    if parser.parse_args().uplink:
        from report_uplink import main as uplink_report
        uplink_report()
    else:
        main()
