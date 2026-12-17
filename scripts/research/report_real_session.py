"""Generate the source audit handoff and figures from measured recorded artifacts."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
report=json.loads((ROOT/'reports/real_session_validation.json').read_text())
folder=ROOT/'artifacts/recorded/urbannav-medium'
truth=pd.read_parquet(folder/'reference-truth.parquet')
curves={name:pd.read_parquet(folder/f'{name}-evaluation.parquet') for name in report['receivers']}
fig,(route,error)=plt.subplots(1,2,figsize=(12,5),layout='constrained')
route.plot(truth.east_m,truth.north_m,label='SPAN reference',color='#19242c',linewidth=2)
f9p=curves['ublox.f9p.splitter']
route.plot(f9p.east_m,f9p.north_m,label='Alternate F9P',color='#2872a8',alpha=.8)
route.set(xlabel='East (m)',ylabel='North (m)',title='Recorded trajectory: alternate F9P vs reference')
route.set_aspect('equal',adjustable='datalim'); route.legend(fontsize=8)
for name,frame in curves.items():
    gaps=np.flatnonzero(np.diff(frame.utc_unix_s)>1.5)+1
    times=np.insert(frame.utc_unix_s.to_numpy()-truth.utc_unix_s.iloc[0],gaps,np.nan)
    errors=np.insert(frame.horizontal_error_m.to_numpy(),gaps,np.nan)
    error.plot(times,errors,label=name,linewidth=1)
error.set(xlabel='Seconds from reference start',ylabel='Horizontal error (m; logarithmic scale)',title='Raw receiver errors; only available matched fixes')
error.set_yscale('log'); error.legend(fontsize=8); error.grid(alpha=.15)
fig.suptitle('RECORDED UrbanNav Medium-Urban-1 · No protected fusion evaluated',fontsize=12)
plots=ROOT/'reports/real_session_audit/plots'; plots.mkdir(exist_ok=True)
fig.savefig(plots/'receiver-errors.png',dpi=150); plt.close(fig)

rows=[]
for name,r in report['receivers'].items():
    rows.append(f"| {name} | {r['matched_reference_epochs']}/{report['truth']['epochs']} | {r['horizontal_rmse_m']:.2f} | {r['horizontal_p95_m']:.2f} | {r['horizontal_max_m']:.2f} | {r['max_fix_gap_s']:.1f} |")
text=f'''# Real-session acquisition and validation — completed audit gate

Selected **UrbanNav-HK-Medium-Urban-1**, a nominal urban driving recording with separate GNSS, IMU and SPAN-CPT reference. Downloaded **{report['acquisition_bytes']:,} bytes (132.4 MB)** under a **500 MB cap**. No ROS camera/LiDAR bag was needed. Acquisition, native parsing, timing and raw receiver error evaluation pass. Recorded fusion is now implemented and measured separately in REAL_FUSION.md; this document remains the source/format audit.

## Sources, rights and reproducibility

- Official source: [UrbanNav](https://github.com/IPNL-POLYU/UrbanNavDataset/tree/e53717a40c94803cd479a140433f6d803b1a0876), pinned commit `e53717a40c94803cd479a140433f6d803b1a0876`.
- The pinned README license section explicitly applies MIT to the linked dataset files. The original notice is retained at `reports/real_session_audit/LICENSE`; no login or additional agreement was required.
- Three downloaded files, source-resolved URLs, exact bytes and SHA256 checksums: `data/manifests/urbannav-medium.json`. Raw data stays Git-ignored.
- Native processed tables and evaluator-only truth: `artifacts/recorded/urbannav-medium/`. Machine report: `reports/real_session_validation.json`.
- Baseline raw receiver processing uses checksum-validated RMC/GGA, not newly solved raw pseudoranges. The archive contains RINEX observations but no broadcast ephemerides. RINEX is audited for epoch timing, version, gaps and satellite counts; a full raw-observation positioning adapter remains next work.

## Capability and field audit

| Stream | Acquired data | Units / frame / time | Validation and remaining boundary |
| --- | --- | --- | --- |
| GNSS | 22,526,745-byte ZIP; multiple receivers' RINEX/NMEA | NMEA UTC date/time from RMC; GGA lat/lon; MSL altitude plus geoid separation yields ellipsoid metres | Checksums enforced; invalid fixes and duplicate epochs rejected; no covariance inferred from HDOP |
| IMU | 109,736,693-byte CSV; **{report['imu']['samples']:,} samples** | Header UTC integer nanoseconds; native body x right/y forward/z up; gyro rad/s and specific force m/s² | Strict increasing time and normalized xyzw quaternions; gravity remains in force; global attitude convention must be confirmed before fusion |
| Reference | 140,442-byte text; **{report['truth']['epochs']} epochs** | DMS latitude/longitude, ellipsoid height, UTC plus GPS week/TOW, Q codes | DMS parsed; UTC/GPS consistency error **{report['truth']['gps_utc_mapping_max_error_s']:.3f} s** with documented May-2021 offset of 18 s; Q codes retained rather than assigned an invented accuracy |
| Alignment | GNSS/reference nearest epochs, tolerance 0.05 s | Common IMU/reference interval: `{report['common_imu_truth_utc_s'][0]:.6f}`–`{report['common_imu_truth_utc_s'][1]:.6f}` UTC Unix seconds | No long-gap interpolation, extrapolation, truth-driven clock fit or missing-fix filling |

IMU measured full-duration rate: **{report['imu']['rate_hz_full_duration']:.3f} Hz**; maximum header interval: **{1000*report['imu']['max_gap_s']:.3f} ms**. Bag versus header timestamp offsets are exported, not silently ignored. Header time is the chosen sensor timestamp. Native quaternions are not yet a certified body-to-ENU attitude transform.

## Actual raw receiver results

| Receiver | Matched reference epochs | Horizontal RMSE m | P95 m | Maximum m | Largest fix interval s |
| --- | --- | --- | --- | --- | --- |
{chr(10).join(rows)}

**Coverage differs:** these errors use only each receiver's available matched fixes. They do not imply equal full-route availability or establish that the standalone F9P is the best sensor. Its **131-second gap** matches the [documented upstream receiver issue](https://github.com/IPNL-POLYU/UrbanNavDataset/issues/11); it is retained, not filled or scored as correct. The alternate F9P is the primary candidate for the next fusion gate because the documented gap is avoided, not because a model was tuned to its errors. M8T's large urban errors remain in the report as a hard-negative candidate, not a malicious-spoofing label.

![Recorded receiver tracks and errors](real_session_audit/plots/receiver-errors.png)

Reference Q codes vary (`{report['truth']['quality_counts']}`). No per-epoch reference accuracy bound has been established. Raw GNSS antenna locations and SPAN reference have not been lever-arm corrected; do not interpret sub-metre differences as algorithm gains. No protection improvement, detector false-alarm claim, or spoofing recall is inferred from this source audit.

## Reproduce and inspect

```powershell
.venv\\Scripts\\python scripts/fetch_urbannav.py
.venv\\Scripts\\python -m gnss_shield.cli data preprocess --source urbannav
.venv\\Scripts\\python scripts/report.py
.venv\\Scripts\\python -m gnss_shield.cli data verify
.venv\\Scripts\\python -m pytest -q
```

Open `start-mission-control.bat` and select **Recorded replay**. The original synthetic navigation demo remains independent. Dataset download is explicit; dashboard startup does not acquire data.

## Next dependency gate

Confirm Xsens configured world attitude/gravity conventions, implement a high-rate real IMU/frame adapter, account for antenna/reference lever arms, and establish unprotected real fusion before comparing protection policies. Acquire/pin broadcast ephemerides before attempting real RINEX WLS/FDE. Do not feed native gravity-bearing specific force into the current gravity-removed planar filter.
'''
(ROOT/'reports/REAL_SESSION_VALIDATION.md').write_text(text,encoding='utf-8')
print('Wrote reports/REAL_SESSION_VALIDATION.md and receiver-errors.png')
