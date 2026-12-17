# Real-session acquisition and validation — completed audit gate

Selected **UrbanNav-HK-Medium-Urban-1**, a nominal urban driving recording with separate GNSS, IMU and SPAN-CPT reference. Downloaded **132,403,880 bytes (132.4 MB)** under a **500 MB cap**. No ROS camera/LiDAR bag was needed. Acquisition, native parsing, timing and raw receiver error evaluation pass. Recorded fusion is now implemented and measured separately in REAL_FUSION.md; this document remains the source/format audit.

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
| IMU | 109,736,693-byte CSV; **314,194 samples** | Header UTC integer nanoseconds; native body x right/y forward/z up; gyro rad/s and specific force m/s² | Strict increasing time and normalized xyzw quaternions; gravity remains in force; global attitude convention must be confirmed before fusion |
| Reference | 140,442-byte text; **787 epochs** | DMS latitude/longitude, ellipsoid height, UTC plus GPS week/TOW, Q codes | DMS parsed; UTC/GPS consistency error **0.000 s** with documented May-2021 offset of 18 s; Q codes retained rather than assigned an invented accuracy |
| Alignment | GNSS/reference nearest epochs, tolerance 0.05 s | Common IMU/reference interval: `1621218775.548635`–`1621219561.000000` UTC Unix seconds | No long-gap interpolation, extrapolation, truth-driven clock fit or missing-fix filling |

IMU measured full-duration rate: **400.005 Hz**; maximum header interval: **10.218 ms**. Bag versus header timestamp offsets are exported, not silently ignored. Header time is the chosen sensor timestamp. Native quaternions are not yet a certified body-to-ENU attitude transform.

## Actual raw receiver results

| Receiver | Matched reference epochs | Horizontal RMSE m | P95 m | Maximum m | Largest fix interval s |
| --- | --- | --- | --- | --- | --- |
| ublox.m8t.GC | 738/787 | 127.10 | 298.71 | 467.34 | 7.0 |
| ublox.f9p.splitter | 777/787 | 3.64 | 5.87 | 7.41 | 2.0 |
| ublox.f9p | 657/787 | 2.89 | 5.03 | 6.18 | 131.0 |

**Coverage differs:** these errors use only each receiver's available matched fixes. They do not imply equal full-route availability or establish that the standalone F9P is the best sensor. Its **131-second gap** matches the [documented upstream receiver issue](https://github.com/IPNL-POLYU/UrbanNavDataset/issues/11); it is retained, not filled or scored as correct. The alternate F9P is the primary candidate for the next fusion gate because the documented gap is avoided, not because a model was tuned to its errors. M8T's large urban errors remain in the report as a hard-negative candidate, not a malicious-spoofing label.

![Recorded receiver tracks and errors](real_session_audit/plots/receiver-errors.png)

Reference Q codes vary (`{'2': 590, '3': 125, '1': 56, '4': 16}`). No per-epoch reference accuracy bound has been established. Raw GNSS antenna locations and SPAN reference have not been lever-arm corrected; do not interpret sub-metre differences as algorithm gains. No protection improvement, detector false-alarm claim, or spoofing recall is inferred from this source audit.

## Reproduce and inspect

```powershell
.venv\Scripts\python scripts/fetch_urbannav.py
.venv\Scripts\python -m gnss_shield.cli data preprocess --source urbannav
.venv\Scripts\python scripts/report.py
.venv\Scripts\python -m gnss_shield.cli data verify
.venv\Scripts\python -m pytest -q
```

Open `start.bat` and select **Recorded session**. The original synthetic navigation demo remains independent. Dataset download is explicit; dashboard startup does not acquire data.

## Next dependency gate

Confirm Xsens configured world attitude/gravity conventions, implement a high-rate real IMU/frame adapter, account for antenna/reference lever arms, and establish unprotected real fusion before comparing protection policies. Acquire/pin broadcast ephemerides before attempting real RINEX WLS/FDE. Do not feed native gravity-bearing specific force into the current gravity-removed planar filter.
