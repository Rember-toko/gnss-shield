# Recorded fusion: measured results and limits

The functional recorded replay uses native 400 Hz IMU samples through causal preintegration, actual NMEA fixes, gravity removal and nominal sensor offsets. It compares naive GNSS hold, unprotected fusion and revised Shield on identical sensor inputs; legacy Shield remains in exported metrics. **Shield did not improve the tested nominal drive; on degraded receivers it fails severely.** See [the paired detection review](DETECTION_REVIEW.md).

## Results after the fixed 120-second prefix

| Receiver | Epochs | GNSS hold RMSE m | Fusion RMSE m | Shield RMSE m | Shield max m | Shield usable outputs, full run |
| --- | --- | --- | --- | --- | --- | --- |
| ublox.m8t.GC | 666 | 153.06 | 155.39 | 8288.50 | 12220.42 | 7.6% |
| ublox.f9p.splitter | 666 | 4.01 | 3.96 | 4.48 | 18.04 | 100.0% |
| ublox.f9p | 666 | 122.07 | 127.84 | 430.23 | 1497.34 | 74.7% |

Errors include the complete common output timeline, including missing-GNSS periods and predictions marked unusable. Usability masking does not hide failures. Raw-fix-only errors in REAL_SESSION_VALIDATION.md use different coverage and must not be compared directly with these full-timeline values. The 131-second standalone F9P gap remains present. The prefix was used for a sensor-only frame check, not reference-driven fitting. The suffix is from the same capture, not an independent test drive. Original filter/noise settings preceded reference-error comparison; the confirmation revision followed review of earlier failures. This drive is therefore development evidence. Fresh synthetic seeds and legacy comparisons are documented in DETECTION_REVIEW.md.

![Recorded primary receiver fusion](figures/real-fusion.png)

## What the filter does

State: ENU position, velocity and body accelerometer bias (nine scalars). Recorded AHRS quaternions rotate specific force into ENU; modeled local gravity is subtracted. Native samples are integrated between GNSS updates, with no sensor-gap extrapolation. Position and velocity propagate using the IMU integral; GNSS corrects the state through a covariance update. Attitude is supplied by the sensor, not estimated by a new full strapdown filter. Gyro remains available in the native recording; this implementation uses its AHRS attitude product rather than integrating a second attitude solution.

The filter starts from GNSS with an uncertain zero-velocity prior. Neither reference positions, reference attitudes, future reference timestamps nor fault labels enter the runtime. The output clock comes from sensor UTC, at one second intervals. Only the evaluator loads SPAN reference truth after runtime results have been computed.

## Frame and gravity evidence

[Xsens MTi 10/100 manual](https://www.xsens.com/hubfs/Downloads/usermanual/MTi_usermanual.pdf), section 5.2, defines the default local frame and body/world orientation relationship. The [ROS xsens_driver documentation](https://index.ros.org/p/xsens_driver/) lists ENU as its default; its default covariance values match the recording's fields. UrbanNav's pinned extrinsic file states body x right, y forward and z up. The capture's actual configuration file is unavailable: the convention is supported by documentation and prefix checks, not independently certified.

| Receiver | Moving prefix windows | Median absolute course difference deg | Median rotated up force m/s² |
| --- | --- | --- | --- |
| ublox.m8t.GC | 27 | 4.55 | 9.793 |
| ublox.f9p.splitter | 51 | 3.38 | 9.793 |
| ublox.f9p | 59 | 2.96 | 9.793 |

No yaw or clock correction was fitted to reference truth. Gravity uses a latitude/height model derived from the first GNSS fix. The antenna and SPAN offsets are interpreted from the source extrinsic comments as sensor origins in the IMU body frame; exact receiver-specific mounting and transform naming remain uncertain. Do not treat centimetre differences as validated gains. GNSS covariance is unavailable in these NMEA fixes: the configured 3m horizontal/5m vertical sigmas are explicit assumptions, not source-reported uncertainty. Process/attitude noise and changing-rotation bias-noise propagation are approximations; measured 95% covariance coverage is exported in real_fusion.json.

## Protection failure and usability

Recorded data does not expose the synthetic ML feature schema or corrected satellite residuals. Those features are **unavailable**, not filled with made-up values. This replay tests the revised innovation confirmation and recovery policy only. Long rejection can make inertial drift worse than faulty GNSS. After 30 seconds without an accepted update, or modeled horizontal sigma above 50m, Shield output is explicitly marked unusable. These are service limits, not a guarantee of accuracy. Full divergent tracks and errors are retained.

The everyday recorded view shows ordinary fusion; the divergent Shield track is an explicit experimental comparison. There are no confirmed attack labels, so spoofing recall is not identifiable and an anomaly/rejection is not proof of malicious activity. This one drive does not establish generalization or production navigation integrity.

## Reproduce

```powershell
.venv\Scripts\python -m gnss_shield.cli evaluate --suite recorded
.venv\Scripts\python scripts/report.py
.venv\Scripts\python scripts/check.py
```

Configuration: configs/recorded-fusion.yaml, SHA256 `07536a9d44246576d1b16e41a302cbd2bc572d73b19dd85439f39589612f9004`. Full results: real_fusion.json and artifacts/recorded/urbannav-medium/*-fusion.parquet. Original raw inputs and acquisition hashes are unchanged.
