# GNSS SHIELD — PROJECT PLAN, SYSTEM DESIGN & CLI EXECUTION CONTRACT

> **Working title:** GNSS Shield: Hybrid GNSS Spoofing Detection, Navigation Integrity, and Resilient Positioning
>
> **Execution mode:** Build a working, locally runnable, tested prototype. This file is both the project design and the implementation brief for an autonomous coding CLI. Do not stop after scaffolding or a proposal.
>
> **Budget:** ₹0. No physical hardware, paid APIs, paid datasets, required cloud services, or radio transmitters.
>
> **Primary platform:** Windows 11, Python 3.11, 16 GB RAM, NVIDIA GPU with 4 GB VRAM. CPU-only execution must work. WSL2 is optional, not a core dependency.
>
> **Non-goal:** Over-the-air spoofing, broadcasting GNSS signals, SDR transmission, targeting operational navigation systems, or claiming guaranteed protection.

---

## 1. Mission and measurable objectives

Create an **offline-first, end-to-end GNSS security laboratory** that lets an evaluator:

1. Replay a physically meaningful GNSS/IMU navigation scenario or recorded GNSS data.
2. Inspect genuine **digital complex I/Q samples** using actual signal-processing operations, not fabricated waveform pictures.
3. Detect suspicious GNSS behavior using both statistical/geometry-based checks and a lightweight ML model.
4. Assign an interpretable per-epoch **integrity/risk state** with explicit uncertainty.
5. Mitigate detected corruption by excluding or down-weighting bad measurements and switching to inertial prediction when needed.
6. Resume GNSS updates cautiously after credible recovery rather than instantly trusting a returned signal.
7. Compare **ground truth vs. naive GNSS vs. protected GNSS/INS** on synchronized interactive maps and error graphs.
8. Evaluate on **synthetic scenarios and genuinely recorded datasets**, with results, provenance, limitations, and reproducibility recorded separately.
9. Generate large **labelled synthetic datasets** using streamed/chunked generation and deterministic scenario seeds without exhausting memory or disk.

**Project hypothesis:** A hybrid, calibrated integrity monitor can reduce navigation damage in at least some detectable GNSS-fault conditions compared with blindly trusting GPS. Whether the hypothesis holds, where it fails, and how detector delay affects outcome must be demonstrated experimentally.

**Do not claim:** all spoofing is detectable; synthetic accuracy equals real-world accuracy; open-source library output is a production safety guarantee; autonomous inertial dead reckoning remains accurate indefinitely; GPS-only satellite-consistency tests necessarily reveal coherent multi-satellite deception.

### Practical acceptance outcomes

- A single local command starts an integrated interactive dashboard.
- Clean simulation runs without network access or external datasets.
- At least five scenario families run repeatably with different random seeds.
- A real-recording signal-analysis demo and at least one real-dataset detector evaluation are available after documented, permitted acquisition.
- Baseline and protected tracks are generated from the **same** scenario with equivalent conditions.
- Output includes confusion matrix, false-alarm rate, precision, recall, detection latency, RMSE, maximum position error, and recovery behavior.
- Explicit `unavailable`, `not identifiable`, or `insufficient evidence` states are used when source fields or genuine ground truth are missing.

---

## 2. Engineering rules for the implementing CLI

- **Implement in milestones by dependency, not by calendar.** Each milestone must have runnable verification commands and pass/fail acceptance criteria.
- Prefer a **small Python application around reusable upstream packages** over modifying large third-party repositories. Fork `gnss-integrity` as the primary baseline, preserve its original behavior as a comparator, and build modular integrations around it. Vendoring whole unrelated repositories is a last resort.
- Clone and inspect **actual** upstream source, examples, dependency files, tests, branches, and licenses before designing adapters. A repository being public does not itself grant redistribution rights.
- Log upstream repository URLs, pinned commits, licenses, custom modifications, and known caveats in `THIRD_PARTY.md`.
- Do not download multi-gigabyte datasets automatically on installation or dashboard launch. Inspect size/license first; make larger downloads opt-in with an explicit size cap.
- Implement everything so a fresh clone can operate in `demo`/synthetic mode with **no network**, using a small generated fixture.
- Keep raw dataset files out of Git; commit code, small permitted fixtures, manifests, configuration, checksums, metrics, and plots.
- Build **independent** simulator, detector, filter, and evaluator interfaces. One component failing should not block the minimal synthetic navigation demo.
- Preserve units, reference frames, GNSS timescales, sampling rates, and coordinate transformations at every interface. Validate them, do not silently guess.
- Do not train on ground truth, fault-onset annotations, scenario IDs, or any test labels disguised as features.
- Reserve separate clean training, calibration, and held-out tests; use **drive/session/scenario-level separation**, never random adjacent time windows from the same recording.
- Record failures transparently. Never fabricate model performance, attack labels, download success, test output, or experimental results.
- On completion, provide exact run commands, tested features, skipped/blocked items, reproducible logs, and a short final technical verdict.

---

## 3. Reusable software: verified foundations and boundaries

The listed project URLs and their repository availability were checked. The license notes below refer to checked repository `LICENSE` files where available. **Re-check on clone and pin commits**; dataset terms can differ from code terms.

| Role | Repository | License / use | Adopt | Technical caveat |
|---|---|---|---|---|
| **Primary baseline** | https://github.com/X3I-Inc/gnss-integrity | MIT | Fork/extend | Has Isolation Forest/TEXBAT-derived features and synthetic GPS/IMU EKF pipeline. Author documents scenario-dependent failures and a detector-to-navigation integration whose benefit is not universal. |
| **Synthetic I/Q** | https://github.com/kavishka-dot/nemesis-gnss-sim | MIT | Adapter | Models GPS L1 C/A, RINEX or embedded orbital data, propagation effects and digital signal scenarios. README contains merge-conflict artefacts; run tests and inspect API before integration. |
| **GNSS + IMU motion/sensor modeling** | https://github.com/Aceinna/gnss-ins-sim | MIT | Adapter | Creates kinematic reference trajectories and configurable accelerometer/gyro/GNSS noise. Not a complete raw-signal simulator. |
| **GNSS navigation algorithms** | https://github.com/Stanford-NavLab/gnss_lib_py | MIT | Import portions via public APIs | Parsing, weighted least squares, satellite geometry, residual/EDM-based fault detection and exclusion. Inputs must contain corrected pseudoranges and satellite positions; an NMEA fix alone is insufficient. |
| **Optional signal-level ML benchmark** | https://github.com/kavishka-dot/nemesis-gnss | Apache-2.0 | Compare after core works | Wavelet-based ML and a navigation trust-inflation interface. Larger compute and reproducibility burden. Not core dependency. |
| **Optional full software receiver** | https://github.com/gnss-sdr/gnss-sdr | GPL-3.0-or-later | External tool, optional | Full tracking and PVT from supported baseband input. Heavy Linux/C++/GNU Radio integration; must not gate project completion. |
| **Prior signal feature example** | https://github.com/Arturvpf/gps-spoofing-detection-texbat | License not confirmed | Read concepts only until permission verified | Demonstrates processing recorded TEXBAT I/Q and correlation-derived features. Avoid copying code absent a reuse license. |
| **Real GPS+IMU corpus index** | https://github.com/IPNL-POLYU/UrbanNavDataset | Repository has MIT license | Download selected permitted data subsets | Dataset access and redistribution terms require separate review; full multimodal recordings are enormous. |

### Source-of-truth engineering choice

- **Center of the project:** our own `gnss_shield` package and a reproducible wrapper around the existing `gnss-integrity` baseline.
- **Raw-signal branch:** NEMESIS-generated short offline windows + sampled windows from recorded I/Q sources; extract features through our own narrow interface.
- **Observation branch:** GNSS-INS-SIM plus corrected satellite observations / navigation measurements when supplied; Stanford library for WLS and fault checks.
- **Decision branch:** robust calibrated statistical flags + lightweight ML anomaly score + independent sensor innovation.
- **Protection branch:** GPS/IMU EKF with risk-aware measurement covariance/gating, missing-data handling, and guarded recovery.
- **Evaluation branch:** separate honest results for (a) synthetic end-to-end navigation, (b) real recorded GNSS signal detection, and (c) real clean GNSS+IMU positioning. Do not call a hybrid of unrelated real signal features and synthetic IMU a real-world end-to-end trial.

---

## 4. Architectural decomposition

```text
               ┌──────────────────────────────────────────────┐
               │ SCENARIO / DATA REGISTRY                     │
               │ generator seeds • source manifests • labels │
               │ sample formats • sensor/trajectory metadata │
               └───────────────────────┬──────────────────────┘
                                       │
           ┌───────────────────────────┴──────────────────────────┐
           ▼                                                      ▼
┌─────────────────────────┐                         ┌─────────────────────────┐
│ RAW SIGNAL (I/Q)       │                         │ NAVIGATION OBSERVABLES │
│ NEMESIS short captures │                         │ orbital state / RINEX  │
│ TEXBAT / FGI segments  │                         │ pseudorange / Doppler  │
│ metadata + sample rate │                         │ GPS fixes / IMU        │
└────────────┬────────────┘                         └────────────┬────────────┘
             ▼                                                   ▼
┌─────────────────────────┐                         ┌─────────────────────────┐
│ SIGNAL FEATURE ENGINE   │                         │ NAVIGATION INTEGRITY    │
│ PSD, power, C/A         │                         │ WLS residual / FDE,     │
│ acquisition correlation │                         │ innovation NIS, IMU     │
│ peak shape, time stats  │                         │ consistency, geometry   │
└────────────┬────────────┘                         └────────────┬────────────┘
             │                                                   │
             ▼                                                   │
┌─────────────────────────┐                                      │
│ ML DETECTOR             │                                      │
│ IsolationForest baseline│                                      │
│ calibrated anomaly      │                                      │
└────────────┬────────────┘                                      │
             └───────────────────────────┬───────────────────────┘
                                         ▼
                          ┌────────────────────────────┐
                          │ INTEGRITY / TRUST ENGINE   │
                          │ score + evidence + states  │
                          │ CLEAN / SUSPECT / REJECT / │
                          │ DEGRADED / RECOVERING      │
                          └──────────────┬─────────────┘
                                         ▼
                          ┌────────────────────────────┐
                          │ DEFENSIVE GNSS / INS EKF   │
                          │ accept / inflate R / gate  │
                          │ predict via IMU / recover  │
                          └──────────────┬─────────────┘
                                         ▼
                          ┌────────────────────────────┐
                          │ EVALUATION / STREAMLIT UI  │
                          │ route overlay • I/Q graphs │
                          │ uncertainty • metrics      │
                          │ CSV/Parquet/JSON reports   │
                          └────────────────────────────┘
```

**Explicit limitation:** Recorded signal datasets may lack paired IMU and PVT ground truth. Pairing an external signal detector with a separately simulated trajectory is a **hybrid replay experiment**. Mark this clearly in every output and report.

### Suggested modules

1. `sources/`: dataset registry, legal/provenance metadata, downloading, checksum verification, format adapters.
2. `sim/`: trajectory profiles, satellite states, pseudorange model, sensor imperfections, controlled fault scenarios.
3. `iq/`: digital sample readers, sample-format definitions, chunking, FFT/PSD, optional GPS C/A correlation features.
4. `nav/`: coordinate conversions, WLS, residuals, satellite geometry, EKF, uncertainty handling.
5. `detect/`: statistics, ML, integrity evidence fusion, threshold calibration, temporal smoothing.
6. `defense/`: risk-based policy, GPS update rejection/covariance inflation, inertial fallback and recovery logic.
7. `eval/`: scenario runners, data splits, experiment tracking, metrics, plots, error attribution.
8. `ui/`: local dashboard, cached results, scenario replay and comparisons.
9. `cli.py`: uniform commands for dataset acquisition, generation, preprocessing, training, evaluation and demo.

---

## 5. Data contracts — implement before complex integration

### 5.1 Common record identities

All streams carry:

- `run_id`, `source_id`, `session_id`, `scenario_id`, `seed`, `sample_id`.
- Timestamp fields explicitly labeled `gps_week`, `tow_s`, and/or `utc_unix_ns`; conversion uses documented leap-second handling.
- `t_rel_s`: monotonically increasing local time used for aligned plots, interpolation and filter prediction.
- `reference_frame`: `ECEF`, `ENU`, `NED`, `LLA` or `BODY`; no untagged coordinates.
- `provenance`: `synthetic`, `recorded`, or `hybrid_replay`; never infer from filenames.

### 5.2 Data record schemas

```yaml
IQWindow:
  sample_id: str
  source_id: str
  run_id: str
  t_rel_s: float
  center_frequency_hz: float | null
  sample_rate_hz: float
  complex_dtype: complex64 | complex128 | int8_iq | int16_iq
  endianness: little | big
  iq_order: IQ | QI
  gain_db: float | null
  sample_count: int
  filepath_or_byte_range: str
  recording_label: clean | spoof | jam | interference | unknown
  source_metadata: dict

SatObservation:
  run_id: str
  t_rel_s: float
  sv_id: str
  constellation: str
  signal_type: str | null
  sat_ecef_m: [float, float, float]
  corrected_pseudorange_m: float | null
  doppler_hz: float | null
  cn0_db_hz: float | null
  elevation_deg: float | null
  azimuth_deg: float | null
  std_pseudorange_m: float | null
  validity_flags: list[str]

ImuSample:
  run_id: str
  t_rel_s: float
  accel_body_m_s2: [float, float, float]
  gyro_body_rad_s: [float, float, float]
  accel_cov: list | null
  gyro_cov: list | null

NavEpoch:
  run_id: str
  t_rel_s: float
  gnss_position_ecef_m: [float, float, float] | null
  gnss_covariance_m2: list | null
  fused_position_ecef_m: [float, float, float] | null
  fused_covariance_m2: list | null
  filter_status: str

IntegrityDecision:
  run_id: str
  t_rel_s: float
  signal_anomaly_score: float | null
  residual_test_statistic: float | null
  inertial_innovation_nis: float | null
  trust_score_0_1: float | null
  status: CLEAN | SUSPECT | REJECT | DEGRADED | RECOVERING | UNKNOWN
  evidence: list[str]
  action: ACCEPT_GNSS | DOWNWEIGHT_GNSS | REJECT_GNSS | PREDICT_ONLY
  uncertainty_valid: bool
```

**Ground truth** (`truth_ecef_m`, true attack onset, clean/spoof labels, true biases) must live in a **separate evaluator-only table**. It must not be included in runtime detector objects or model feature inputs.

### 5.3 Adapter contracts

- `load_iq(source, start, duration) -> Iterator[IQWindow]`
- `load_nav(source) -> Iterator[SatObservation | NavEpoch]`
- `load_imu(source) -> Iterator[ImuSample]`
- `generate_scenario(config, seed) -> ScenarioRun`
- `extract_iq_features(window) -> dict`
- `detect_epoch(features, nav, imu_state) -> IntegrityDecision`
- `filter_step(imu, optional_gnss, decision) -> NavEpoch`
- `evaluate(run, truth, annotations) -> EvaluationReport`

Every adapter validates its data type, metadata, units, timestamps and missing fields. Recover by marking a feature unavailable, not by filling physically meaningful measurements with arbitrary zeros.

---

## 6. Physics and simulation fidelity

### 6.1 GNSS observation model

Use a receiver/satellite range model of the form:

```text
pseudorange_i = || satellite_ECEF_i - receiver_ECEF ||
              + c * (receiver_clock_bias - satellite_clock_bias_i)
              + ionosphere_delay_i
              + troposphere_delay_i
              + multipath_bias_i
              + observation_noise_i
```

Where available, use source library models for satellite ephemeris, Earth rotation/Sagnac correction, satellite clock, orbital dynamics and atmosphere. Model GNSS constellation position as a function of time; document simplifications if using embedded reference almanacs. Add per-satellite elevation-dependent measurement variance and satellite visibility masks.

The position solver must estimate at least receiver position and clock bias using weighted least squares with a sufficient number of independent measurements; check rank, condition number and geometric dilution. Include satellite loss, geometry degradation and covariance effects.

### 6.2 Motion / IMU model

- Use trajectory generator with stationary, straight, turning, stop-and-go, and accelerated paths.
- Add accelerometer white noise, bias, bias random walk; gyro noise, drift/bias, realistic sampling rates; optionally magnetometer and odometer.
- Define body-to-navigation frame attitude and gravity handling explicitly.
- Compare standalone inertial dead reckoning to trusted-GNSS-assisted EKF; allow growth in covariance during outages.
- Keep ideal-truth and noisy-measurement streams separate.

### 6.3 Raw digital signal processing (must be real computation)

- Read actual IQ samples with correct bit depth, endianness, ordering, center-frequency/sample-rate metadata and file offsets.
- Compute time-domain power/statistics, FFT/PSD, spectral kurtosis or comparable robust features, and time-window variability.
- Implement or reuse **read-only GPS L1 C/A acquisition/correlation** for small sample windows where feasible, recording peak strength, peak-to-second-peak ratio, peak asymmetry, Doppler search result and code-phase consistency. This is a bounded signal-analysis module, **not** a radio signal transmitter.
- Account for distinct data formats across TEXBAT, FGI and NEMESIS. There is no universal headerless `.bin` interpretation: require a per-source metadata adapter.
- If the acquisition stage is too costly, retain a true FFT/PSD-based raw-signal pipeline and demonstrate correlation on a selected bounded fixture. Do not substitute made-up values.
- Raw IQ and navigation-observable streams may be separate evaluation branches if direct sample-to-PVT decoding is unavailable. Report the boundary honestly.

**Storage calculation:** Interleaved `int16` complex IQ at 4.092 million complex samples/s is approximately **16.37 MB/s**, or **58.9 GB per hour** (decimal units). `complex64` is about twice that. Generate/process short windows, memory-map recorded files, keep derived features, and retain only selectively curated raw clips.

### 6.4 Controlled security test categories (offline, dataset/simulator only)

Build defensive evaluation scenarios, not external radio procedures:

- `clean_clear_sky`: realistic noise and benign trajectories.
- `clean_urban_multipath`: reflection errors and low-elevation satellite degradation without malicious spoofing.
- `satellite_subset_fault`: a limited number of inconsistent satellite observations.
- `gradual_navigation_deception`: smoothly corrupted GNSS measurements/position estimates; evaluate delayed detection.
- `coherent_navigation_deception`: multiple mutually consistent corrupted observations; test limitations of RAIM and dependence on independent motion sensing.
- `signal_quality_anomaly`: recorded/synthetic unusual I/Q and C/N0 behavior.
- `jam_or_dropout`: degraded reception, fewer satellites, invalid fixes or total GNSS outage.
- `mixed_faults`: benign multipath, missing observations, IMU bias and adversarially labelled data in one experiment.
- `recovery`: bounded anomalous period followed by stable clean GNSS; test hysteresis and re-acquisition.
- `hard_negative`: real benign urban interference and ordinary multipath that might otherwise trigger false spoofing alerts.

Keep attack-scenario parameterization inside a controlled virtual dataset/scenario generator; do not add SDR hardware output, RF transmission instructions, or routes to inject signals into real navigation devices.

---

## 7. Detection, defense, and uncertainty design

### 7.1 Statistical integrity

Implement independent checks where data permits:

- Weighted least-squares GNSS pseudorange residuals and chi-square style fault detection (valid degrees of freedom, calibrated threshold).
- Multiple measurement fault detection/exclusion using the Stanford library where full satellite observables are present.
- Innovation test: compare received GNSS fix with IMU/EKF prediction; compute normalized innovation squared (NIS) using innovation covariance.
- Plausibility: speed, acceleration, jerk and position-jump constraints; be careful not to reject real rapid maneuvers.
- Signal health: satellite-count loss, sudden C/N0 changes, correlated power shifts, or abnormal correlation features where the receiver reports them.

**Not every alert identifies spoofing.** Distinguish `navigation_anomaly`, `signal_anomaly`, `likely_spoofing`, `possible_interference`, and `unknown` internally. A normal GNSS residual does not rule out coherent deception. Sensor disagreement can also come from IMU drift or inaccurate calibration.

### 7.2 ML layer

- Baseline: reproduce upstream Isolation Forest on clean signal-quality features.
- Extend features with legitimate normalized signal/innovation metrics **only when available and causally computed**.
- Calibrate anomaly score thresholds on **clean validation sessions** to meet a stated false-alarm operating point.
- Keep feature normalization learned only from training data.
- Add optional supervised RandomForest/gradient boosting or lightweight wavelet classifier after baseline passes; no mandatory GPU training.
- Compare ML-only, statistical-only, and hybrid decisions at the same false-alarm operating point when possible.
- Prevent leakage: splitting contiguous windows at random, reusing the exact same synthetic seed or source capture across train/test, and including source labels as features are prohibited.

### 7.3 Integrity policy and navigation protection

Risk states and actions:

| State | Meaning | Action |
|---|---|---|
| `CLEAN` | Evidence supports usable GNSS | Normal statistically gated GNSS EKF update |
| `SUSPECT` | Some evidence of anomaly | Inflate GNSS measurement covariance, require additional consistency |
| `REJECT` | Strong evidence of unreliable fix | Skip suspicious GNSS update; continue inertial prediction |
| `DEGRADED` | No acceptable GNSS for a sustained interval | Dead reckon; explicitly expand uncertainty and show low-trust warning |
| `RECOVERING` | GNSS appears healthy again | Require consecutive stable observations and controlled re-anchoring |
| `UNKNOWN` | Insufficient or contradictory evidence | Conservative policy; label low confidence, never claim spoof-free |

- Use **innovation gating before EKF update** to limit contamination of velocity/bias estimates.
- Do not equate ML confidence with a well-calibrated probability without calibration tests.
- Use confidence-derived covariance inflation with bounded multipliers; apply hard rejection when an independent validity gate is decisively violated.
- Avoid instantly snapping back to an untrusted large GNSS position discrepancy on recovery.
- Preserve pre/post covariance and report maximum error and recovery time.
- Model the limit: cheap inertial sensors drift during long outages; if performance becomes worse than naive GPS, report that failure honestly.
- Implement `oracle` decisions only as **evaluation reference**, not as a real deployable option.

### 7.4 Comparison tracks and ablations

Every experiment should run the same underlying trajectory and sensor errors through:

1. `naive_gnss`: accepts available GNSS fixes.
2. `baseline_x3i`: unchanged upstream detector-driven EKF behavior.
3. `statistics_only`: measurement/innovation tests, no ML.
4. `ml_only`: model score only, with controlled decision threshold.
5. `hybrid_shield`: statistical + ML + sensor-fusion trust policy.
6. `oracle_upper_bound`: optional evaluation-only fault annotations.

Do not compare different seeds, different ground truths, or different synthetic IMU noise when claiming improvements between pipelines.

---

## 8. Dataset acquisition strategy — real, large, reproducible

**Use as many data sources as feasible without indiscriminately downloading huge archives.** The registry must collect source, format, sensor modality, labeled attack class, ground-truth availability, source URL, license/terms, size estimate, checksum, and download status. Access requirements remain explicit. Never bypass logins or reshare protected raw data.

### 8.1 Recommended real datasets

| ID | Dataset / official link | What it provides | Purpose | Acquisition priority / notes |
|---|---|---|---|---|
| `baseline_features` | https://github.com/X3I-Inc/gnss-integrity | Small checked-in TEXBAT-derived per-epoch feature CSVs and code | First repeatable ML and hybrid evaluation | **Immediate**; upstream states raw TEXBAT recordings are not bundled. Synthetic navigation is not paired real IMU. |
| `texbat` | https://radionavlab.ae.utexas.edu/texbat/ | GPS spoofing test-battery recorded digital RF/IQ scenarios incl. clean control | Core real spoofing signal testing | **High**; download selected files from the official source. UT allows research use and asks users not to redistribute datasets. Raw files are large; use byte-window extraction. |
| `fgi_jsdr` | https://www.maanmittauslaitos.fi/en/research/research/gnss-specialists/fgi-gnss-jamming-and-spoofing-dataset-repository-fgi-jsdr | Index of raw I/Q recordings: spoofing, jamming, OSNMA, multiple GNSS frequency bands | Cross-source signal generalization | **High** for selected short excerpts. Follow linked repository terms; do not assume identical signal format to TEXBAT. |
| `fgi_jammertest` | https://etsin.fairdata.fi/dataset/095782a8-4e31-456e-8719-7021b4c96362 | Recorded RINEX/SBF observations, metadata and ground truth across interference conditions | Independent observation-level detector validation | **High** if files are publicly reachable and permissions allow. This is *not necessarily raw IQ*. |
| `zenodo_mixed` | https://zenodo.org/records/15910564 | ~375 MB compressed GNSS recordings (UBX/RINEX/monitoring/nav solutions) under interference | Manageable, independently sourced recorded benchmark | **High**; prefer selected files, inspect README and terms. Includes several interference types, **not a guaranteed I/Q dataset**. |
| `urbannav` | https://github.com/IPNL-POLYU/UrbanNavDataset | Real GNSS RINEX, IMU and precision ground truth in challenging urban environments | Clean/non-spoofing motion-fusion test, hard-negative false-alarm test | **Medium**. Full runs include huge LiDAR/camera data. Retrieve only available GNSS, IMU, nav and truth subsets. Ordinary urban multipath is not a spoofing label. |
| `smartphone_decimeter` | https://www.kaggle.com/competitions/smartphone-decimeter-2023/data | Smartphone raw GNSS, device IMU and reference positioning on multiple drives | Out-of-domain clean trajectory/noise validation | **Optional**; large (~16 GB corpus), account/rules acceptance required; follow noncommercial/license restrictions and download selected drives. |
| `igs_nominal` | https://igs.bkg.bund.de/ | Public GNSS reference observation/navigation/ephemeris files | Clean nominal observation and orbit integration | **Optional**; not labelled spoofing, no paired vehicle IMU. |

Do not imply that any real dataset contains every channel (`I/Q + pseudorange + IMU + precise truth + spoof time`) simultaneously. Build **capability-aware adapters** and a matrix of which evaluations each dataset supports.

### 8.2 Dataset capability matrix

| Dataset | Digital I/Q | Per-satellite measurements | IMU | Spoofing labels | Position truth |
|---|---:|---:|---:|---:|---:|
| X3I derived features | No | Derived quality features | Synthetic only in their demo | Scenario-level | Synthetic trajectory in hybrid demo |
| TEXBAT | Yes | Requires software receiver or provided tracking products | No paired IMU established | Scenario-level | Verify per scenario |
| FGI JSDR | Some collections yes | Depends on collection | Varies/unknown | Scenario-level | Verify |
| FGI interference recordings | SBF/RINEX (not presumed I/Q) | Yes | Not presumed | Scenario metadata | Included for selected experiments |
| Zenodo mixed interference | RF monitoring/UBX/RINEX, inspect archive | Likely for some files | Not presumed | Scenario metadata | Source-dependent |
| UrbanNav | No generic IQ corpus | Yes | Yes | **No** (clean/urban) | Yes |
| Smartphone Decimeter | No generic IQ corpus | Yes | Yes | **No** (clean/challenging) | Yes |
| Synthetic GNSS Shield | Optional generated IQ | Yes | Yes | Exact synthetic annotations | Exact synthetic truth |

### 8.3 Download manager and provenance requirements

Implement `data list`, `data inspect`, `data fetch`, `data verify`, `data preprocess`, `data stats`, `data prune`:

- `sources.yaml` registry with `homepage`, `download_url`, `requires_auth`, `license_terms_url`, `redistribution_allowed`, `estimated_size_bytes`, `formats`, `capabilities`, `ground_truth`, `citation`, `status`.
- Prefer official direct public URLs and repository-provided links. **Never invent a file download URL**; resolve links from authoritative source manifests or APIs at fetch time.
- `--budget-gb`, `--max-files`, `--subset`, `--resume`, `--dry-run`, `--extract-features-only`, and cache directory controls.
- Download/resume over HTTPS with content-length check where supported, retry/backoff, hash verification when available, and clear failure messages.
- Never silently authenticate with unknown credentials; if terms acceptance or account access is required, display manual instructions and proceed with other public sources.
- Preserve original archives read-only; write processed Parquet feature tables with metadata and versioned extraction code.
- Store only derived data allowed under source terms. Maintain removal commands and export only small legally permitted fixture data.
- Track rejected/missing records, invalid timestamps, corrupted chunks and unavailable ground truth in an ingestion report.

### 8.4 Storage/compute tiers

| Tier | Purpose | Recommended behavior |
|---|---|---|
| **Smoke** | CI and first demo | Tiny synthetic dataset + upstream small derived features; few MB; CPU |
| **Research local** | Iterative model tuning | Selected real compressed corpus + extracted I/Q windows + compact motion data; configurable **up to ~2–10 GB** |
| **Extended** | Cross-recording validation | Larger selected recorded data, mostly features, optional up to ~25–100 GB **only with explicit available disk and consent** |
| **Streaming stress** | Extremely many synthetic epochs/windows | Chunked Parquet generation with a maximum disk budget; no obligation to retain all raw IQ |

**Important:** A “large” dataset means diverse trajectories, signal conditions, independent sessions and attack mechanisms—not merely duplicating adjacent overlapping windows or multiplying nearly identical samples.

---

## 9. Synthetic dataset generator — broad coverage without massive hardware

Build a configurable generator for labeled GNSS observation streams, motion/IMU streams and **short optional I/Q windows**. It must support reproducible independent datasets, scenario families, parameter distributions, and out-of-distribution holdouts.

### 9.1 Data-generation modes

- `observation`: most scalable; per-satellite pseudoranges, C/N0, Doppler where valid, satellite geometry, IMU and truth. Used for high-volume stress testing.
- `iq_window`: use NEMESIS to generate/read short actual IQ windows for signal-feature extraction. Avoid generating hours of raw waveforms as a prerequisite.
- `paired_limited`: create short synchronized scenario segments where simulated I/Q and navigation observations share source satellite parameters/scenario timestamps; explicitly document which variables are actually coupled.
- `replay_augmentation`: apply **physically plausible sensor-noise and missingness perturbations to training-only** recordings, recording the augmentation separately from original ground truth. Never relabel clean recorded data as a real spoofing attack simply because synthetic faults were injected.

### 9.2 Scenario diversity

Sample across:

- Receiver type: stationary, pedestrian, car, fast-moving synthetic vehicle.
- Motion: straight, variable acceleration, repeated turns, stops, loops, elevated trajectories.
- Environment: open sky, sparse urban multipath, dense urban-like visibility masks, short tunnels or occlusion.
- GNSS: satellite subset and geometry, C/N0 distribution, clock offset/drift, atmosphere biases, measurement uncertainty, outage patterns, single vs mixed constellation when supported by the chosen generator.
- Sensors: distinct accelerometer/gyro noise/bias classes, sample frequencies, bias instability, clock/time skew.
- Integrity conditions: clean, benign multipath, partial faults, gradually corrupted fixes, coherent faults, abrupt jumps, dropout, mixed anomalies and recovery.
- Fault strength: vary severity and onset/duration within offline simulation; include hard cases below detection sensitivity.
- Negative controls: clean but difficult data (e.g. strong multipath or low satellite visibility) to expose false positives.

### 9.3 Example versioned configuration (targets to implement)

```yaml
project: gnss_shield
mode: observation
output_dir: data/synthetic
master_seed: 24017
sampling:
  imu_hz: 50
  gnss_hz: 1
  satellite_count_range: [6, 14]
scenario_mixture:
  clean_clear_sky: 0.22
  clean_urban_multipath: 0.16
  subset_fault: 0.15
  gradual_navigation_deception: 0.13
  coherent_navigation_deception: 0.12
  dropout: 0.09
  recovery: 0.08
  mixed_faults: 0.05
splits:
  strategy: scenario_group_holdout
  train: 0.65
  calibration: 0.15
  test: 0.20
  independent_seeds: true
output:
  format: parquet
  chunk_epochs: 10000
  compression: zstd
  max_disk_gb: 4
  retain_truth_separately: true
  keep_raw_iq: false
```

These are **starting configurations**, not validated empirical distributions. Adjust after inspecting the real datasets and record changes.

### 9.4 Scale presets

- `small`: hundreds of short unique scenario runs; enough to test all code paths.
- `medium`: thousands of heterogeneous runs; tens of thousands of GNSS epochs; used for model iteration.
- `large`: tens of thousands of scenario runs; **hundreds of thousands to millions of GNSS epochs**; stream in Parquet chunks and stop cleanly at the configured resource cap.
- `iq-small`: hundreds to a few thousand **short** sample windows, derived signal features saved as Parquet.
- `iq-large`: only after disk check; stream signal windows through feature extraction and discard raw bytes by default.

Do not equate synthetic sample count with independent experimental evidence. Keep scenario-group count, trajectory-group count and number of independent seeds in every report.

### 9.5 Reproducibility, leakage prevention and fidelity tests

- Each run has stable `master_seed`, `scene_seed`, `sensor_seed`, `fault_seed`, `generator_version`, `config_hash`, and upstream simulation commit.
- Do not place windows from the same base capture/trajectory into both train and test, even if augmented differently.
- Reserve test-only **unseen distributions** (different satellite geometry, noise/bias, receiver motion, or distinct fault type) to probe generalization.
- Check distributions of C/N0, pseudorange residual, visible satellite counts and IMU drift against acquired real clean data; report discrepancies.
- Verify no impossible values, rank-deficient position solutions silently treated as good, negative variances or non-monotonic timestamps.
- Automatically write dataset manifest, label statistics, feature histogram, raw sample-format metadata, and generator audit report.
- Implement clean baseline trajectory consistency: without corruption and with correctly configured noise, the estimated trajectory should be statistically plausible and not require the security detector to work.

---

## 10. Evaluation methodology — trustworthy evidence

### 10.1 Independent experimental tracks

**Track A — full synthetic end-to-end:** shared ground truth, GNSS observations, IMU, simulated faults, detectors and protected navigation. Full position-error metrics are valid.

**Track B — recorded RF/IQ signal analysis:** source recordings with known scenario classes; test actual feature extraction, detector classification and cross-recording generalization. Do **not** invent IMU measurements or claim fully real navigation recovery.

**Track C — recorded GNSS observation security:** source RINEX/SBF/receiver-logged measurements under documented interference; compute available measurement-quality and anomaly diagnostics, where navigation truth and annotations support them.

**Track D — real clean multi-sensor navigation:** UrbanNav/Smartphone tracks; test fusion, motion noise, benign multipath, and false alarms. These are not genuine spoofing positives.

**Track E — hybrid demonstration:** recorded signal features drive simulated navigation corruption at synchronized scenario labels for comparison of defensive policies. Clearly label **recorded detector input + simulated trajectory/fault**, not an independent real integrated drive.

### 10.2 Metrics and experiment reports

- Detection: per-class precision, recall, F1, confusion matrix, ROC-AUC and PR-AUC where meaningful; false-alarm rate per clean time unit; false-alarm rate per session; mean/median/P95 detection delay measured from known onset where available.
- Navigation: horizontal and 3D position RMSE, median/P95/max error, velocity error, position-error area over time, time spent in reject/degraded states, time-to-recovery and interval coverage of reported uncertainty.
- Efficiency: peak RAM, CPU time, processed I/Q MB/s, time per epoch, dataset storage and dashboard replay smoothness.
- Reliability: failure count, dataset parsing exceptions, missing measurements, filter divergence, insufficient-satellite events and unit/coordinate validation errors.
- Statistics: show confidence intervals or bootstrap per **independent session/trajectory**, not per near-identical I/Q window.

### 10.3 Comparisons that must be run

1. Baseline source repository unmodified vs new implementation.
2. Statistical-only, ML-only and hybrid detectors.
3. Naive GNSS, unprotected GNSS/INS, integrity-aware GPS/INS, and evaluation-only oracle.
4. In-distribution synthetic vs held-out synthetic distributions.
5. Real recorded spoofing vs unseen recorded conditions (when availability permits).
6. Clean open-sky vs benign urban multipath to measure false positives.
7. Sudden vs gradual anomalies, sustained vs bounded anomalies, and recovery.
8. Ablation of IMU gate, raw-signal features, temporal smoothing and adaptive covariance.

**Decision rule:** If protection increases error in a scenario, preserve and prominently report it; investigate late detection, poor model calibration, drift or overly aggressive GPS rejection. No selective hiding of failed scenarios.

---

## 11. Interactive dashboard specification

Build a local Streamlit + Plotly dashboard with selectable scenario/dataset, run and filter mode. Use no map tiles requiring a key; provide local coordinate plot and optionally a publicly accessible map when network is available. The offline view must remain functional.

### Required views

1. **Scenario control:** choose synthetic/recorded source, scenario, seed, detector mode, IMU quality and fault profile; start/run/pause/replay/reset.
2. **Position comparison:** draw truth, naive, unprotected fusion, and defended track on synchronized 2D map; optionally 3D plot if meaningful. Mark fault onset/recovery intervals only in evaluator overlay.
3. **Integrity panel:** state transitions, GNSS trust score, evidence list, accepted/rejected update markers and growing covariance/uncertainty envelope.
4. **Satellite panel:** visible satellite count, skyplot or geometry summary, C/N0, per-satellite residuals and exclusions where observable data exist.
5. **Signal-analysis panel:** real power/time-series/PSD/correlation figures from selected IQ window, including sample format and metadata.
6. **Metrics panel:** synchronized position error, detection latency, false alarms, precision/recall, RMSE/P95/max error, CPU/RAM and compare-to-baseline.
7. **Dataset inspector:** registered sources, permissions, formats, processed sessions, class counts and train/test group separation.
8. **Export:** scenario config, JSON evaluation report, CSV/Parquet logs, PNG charts and a compact reproducibility manifest.

### UX and honesty requirements

- Show **simulated vs recorded vs hybrid** origin prominently.
- If real source lacks ground truth, hide real-error comparison rather than inventing it.
- Mark uncertainty clearly: no location estimate should be shown as definitively correct during prolonged GPS outage.
- Cached experiment artifacts power dashboard playback so rendering does not continuously retrain models.
- Baseline and protected tracks use same axes, timestamps and scenario conditions.

---

## 12. Proposed project file structure

```text
gnss-shield/
├── README.md                     # setup, exact commands, supported experiments
├── PROJECT_PLAN.md               # copy of this specification, source of truth
├── THIRD_PARTY.md                # upstream commits, licenses, attributions
├── pyproject.toml                # core and optional dependency extras
├── .gitignore
├── .env.example                  # local optional data paths only; no secrets
├── configs/
│   ├── default.yaml
│   ├── synthetic-small.yaml
│   ├── synthetic-large.yaml
│   ├── iq-analysis.yaml
│   └── sources.yaml
├── src/gnss_shield/
│   ├── __init__.py
│   ├── cli.py
│   ├── contracts.py
│   ├── sources/{registry,download,readers,validate}.py
│   ├── sim/{scenarios,orbit,pseudorange,imu,iq_adapter}.py
│   ├── iq/{formats,reader,features,acquisition}.py
│   ├── nav/{coordinates,wls,ekf,innovations}.py
│   ├── detect/{statistical,ml,calibration,hybrid}.py
│   ├── defense/{policy,recovery}.py
│   ├── eval/{splits,metrics,runners,reports}.py
│   └── ui/{app,plots,components}.py
├── data/
│   ├── raw/                    # Git-ignored
│   ├── synthetic/              # Git-ignored
│   ├── processed/              # Git-ignored
│   ├── manifests/              # small, sanitized, versioned
│   └── fixtures/               # tiny legal files or reproducibly generated
├── models/                     # Git-ignored checkpoints unless small/licensed
├── artifacts/                  # Git-ignored experiment outputs
├── tests/
│   ├── test_contracts.py
│   ├── test_iq_formats.py
│   ├── test_orbit_measurements.py
│   ├── test_imu_ekf.py
│   ├── test_statistical_detector.py
│   ├── test_integrity_policy.py
│   ├── test_scenario_generator.py
│   ├── test_leakage_and_splits.py
│   ├── test_dataset_registry.py
│   └── test_end_to_end.py
├── scripts/
│   ├── run_all_checks.py
│   └── reproduce_baseline.py
└── reports/
    ├── EXPERIMENT_LOG.md
    ├── LIMITATIONS.md
    └── FINAL_EVALUATION.md
```

File paths are targets; create directories when implementing and do not leave empty files masquerading as completed features.

---

## 13. CLI contract — commands to IMPLEMENT and test

The following commands are *desired public interface*, not claims that they already exist. Prefer `python -m gnss_shield.cli` with an optional `gnss-shield` console-script alias.

```bash
# Project help and runtime diagnostics
python -m gnss_shield.cli --help
python -m gnss_shield.cli doctor

# Reproduce unmodified baseline and record baseline metric report
python -m gnss_shield.cli baseline reproduce

# Source registry, source terms and storage dry run
python -m gnss_shield.cli data list
python -m gnss_shield.cli data inspect --source texbat
python -m gnss_shield.cli data fetch --source zenodo_mixed --budget-gb 1 --dry-run
python -m gnss_shield.cli data verify

# Generate deterministic full synthetic navigation scenarios
python -m gnss_shield.cli simulate --config configs/synthetic-small.yaml
python -m gnss_shield.cli simulate --config configs/synthetic-large.yaml

# Short read-only raw-IQ processing on generated or approved recorded input
python -m gnss_shield.cli iq inspect --source synthetic --window-ms 20
python -m gnss_shield.cli iq features --source synthetic --window-ms 20

# Train/calibrate on training/validation splits; evaluate held-out groups
python -m gnss_shield.cli train --mode isolation-forest
python -m gnss_shield.cli calibrate --mode hybrid
python -m gnss_shield.cli evaluate --suite smoke
python -m gnss_shield.cli evaluate --suite synthetic
python -m gnss_shield.cli evaluate --suite recorded
python -m gnss_shield.cli evaluate --suite full

# Launch cached interactive comparison
python -m gnss_shield.cli dashboard

# Automated regression suite
python -m pytest -q
```

**No core command should require a third-party API key, live GNSS receiver or SDR.** If an optional dataset is unavailable, print a precisely worded `SKIPPED: dataset missing` with acquisition instructions, and still pass the offline synthetic smoke suite.

---

## 14. Implementation milestones (dependency-gated, no calendar schedule)

### M0 — Audit and establish reproducible baseline

- Create working repository, Python environment and source-dependency manifest.
- Clone upstream `gnss-integrity`, pin commit, run its tests and baseline attack/recovery examples.
- Document which upstream claims are reproduced and which fail on this machine.
- Probe NEMESIS, Aceinna and Stanford APIs via narrow smoke scripts; verify dependencies and sample output schemas.
- Implement `doctor`, `baseline reproduce`, `README` and third-party inventory.

**Gate:** Baseline results written to machine-readable report; no unresolved dependencies in smoke mode.

### M1 — Data contracts, adapters, and synthetic first pass

- Implement metadata-validated typed records and transformations.
- Build a simple physically justified pseudorange + satellite geometry + noisy IMU scenario with exact truth.
- Integrate Aceinna adapter and reuse Stanford WLS/FDE where measurement fields support it.
- Generate clean, subset-fault, gradual, coherent, dropout and recovery scenarios.
- Add CLI scenario generation and robust parameter/seed validation.

**Gate:** Stable reproducibility across reruns; known truth; unit/reference-frame tests pass.

### M2 — Raw I/Q analysis and dataset ingestion

- Integrate NEMESIS small-window offline IQ generation; verify output sample format from actual source.
- Implement streaming/memmap sample readers and FFT/PSD feature extractor.
- Implement a bounded correlation/acquisition feature test on supported GPS L1 C/A IQ windows.
- Build registry, dry-run downloader, selected real-data adapters and legal/provenance logs.
- Separate signal-derived features from navigation-observable-derived features in source schemas.

**Gate:** A real generated IQ buffer is processed and plotted; provenance and sampling rate are displayed; memory stays bounded.

### M3 — Statistical and ML detection

- Reproduce upstream IsolationForest evaluation with its small derived data.
- Integrate GNSS residuals, FDE (when satellite observations exist) and EKF innovation checks.
- Implement explicit missing-data logic and clean-calibrated operating threshold.
- Add attack-independent scenario-group splitting and test leakage audits.
- Save fitted scaler, model, calibrator, feature schema and model provenance.

**Gate:** Train/evaluate runs produce confusion matrix and false-alarm metrics; tests prevent label leakage.

### M4 — Defensive filter and recovery

- Preserve naive and upstream baseline tracks as comparators.
- Implement integrity state machine, covariance inflation, rejection, IMU prediction and recovery.
- Enforce pre-update innovation gating, time-alignment rules and filter divergence handling.
- Compare all policies on identical synthetic scenario seeds and record negative results.

**Gate:** End-to-end trajectories show actual computed differences; no filter silently reports zero uncertainty during outage.

### M5 — UI and machine-readable experiments

- Implement local dashboard with scenario/dataset picker, playable route comparison, IQ graphs, diagnostic alerts, satellite integrity and metrics.
- Add experiment caching, CSV/JSON/Parquet outputs and scenario config export.
- Ensure offline operation and clear `synthetic`/`recorded`/`hybrid` disclosure.

**Gate:** A fresh install can reproduce a complete demo without downloading any large dataset.

### M6 — Real recorded validation and broad synthetic evaluation

- Acquire selected available datasets within disk budget, observing source rights.
- Parse sample sessions and verify matching labels, units, sample formats and time alignment.
- Run held-out real-recording detector test and clean multi-sensor test separately.
- Generate high-diversity larger synthetic data in chunks and check out-of-distribution scenarios.
- Run ablations and report detection delay, navigation RMSE, false alarms, filter drift and weak scenarios.

**Gate:** Reports explicitly distinguish recorded evidence, simulated evidence, and unavailable evaluations.

### M7 — Reproducibility, reporting and quality hardening

- Run all tests, install-from-scratch smoke test, data-size/CPU/RAM profiling and license audit.
- Remove hard-coded machine paths, accidental raw-data commits, copied private files and misleading claims.
- Write final evaluation, limitations, known bugs, architecture diagram and demonstrable feature list.
- Provide precise setup commands, how-to-reproduce an experiment, data acquisition instructions and rollback/fallback behavior.

**Gate:** Another machine can recreate synthetic smoke results from the repository; one selected real-data evaluation can be reproduced if the evaluator separately obtains the dataset.

---

## 15. Testing inventory and acceptance tests

### Deterministic correctness tests

- Shape/unit/time/reference-frame validation in every adapter.
- ECEF/LLA/ENU round-trip tolerances and GPS/UTC conversion tests.
- Clock-bias and geometric range consistency; WLS rank-deficiency handling.
- Pseudorange error vs expected noise; covariance positive semi-definite checks.
- IMU drift propagation and EKF prediction/update consistency.
- IQ byte count, dtype, sample ordering, endian and chunk boundaries.
- Static controlled signal input yields stable reproducible FFT/PSD/correlation results.
- Missing satellite observations, missing/NaN C/N0 and IMU dropout do not crash.
- Detector cannot see truth, labels, scenario types or test-set derived statistics.
- Scenario-group split has no overlapping parent recording/trajectory across partitions.
- Contaminated GNSS update is rejected before altering protected state when hard gate trips.
- Prolonged outage produces rising uncertainty; recovering data undergoes checks.
- Source acquisition obeys storage budget and skips gated or restricted files cleanly.

### Functional scenarios

| Test | Expected outcome |
|---|---|
| Clean sky | Appropriate GNSS acceptance, low unnecessary alerts, reasonable positioning |
| Benign multipath | Some degradation; avoid indiscriminately calling it spoofing |
| Partial inconsistent satellites | Test residual/FDE behavior if enough redundancy exists |
| Coherent corrupted geometry | Show weaknesses of GNSS-only detection and role/limits of IMU |
| Gradual error | Measure delayed detection and contamination prior to warning |
| GNSS loss | Dead reckon with uncertainty growth |
| GNSS recovery | Guarded reacceptance and measured settling/recovery error |
| Recorded I/Q | Correctly parse actual format and compute real features |
| Recorded nominal GNSS/IMU | Report false positives and genuine positioning metrics if ground truth provided |
| New generator seed and source | Detect performance degradation due to distribution shift |

### Evaluation criteria

There are no fabricated promised accuracy/recall improvements. A project is considered technically successful if it:

- Reproduces a baseline and demonstrates a complete computed synthetic run.
- Processes real digital IQ from at least one permitted source or generator.
- Reports a genuinely held-out real-recorded evaluation when data acquisition is possible; otherwise marks it as an explicit unresolved validation requirement.
- Separates benign anomalies from confirmed/assumed spoofing labels.
- Demonstrates a defensible hybrid mitigation policy with uncertainty estimates.
- Shows both positive and negative changes in navigation RMSE, not only classifier accuracy.
- Runs without GPU or paid software and documents remaining risks.

---

## 16. Risk register and fallback design

| Risk | Why it matters | Required fallback |
|---|---|---|
| Recorded raw I/Q is too large | Sample-rate storage is enormous | Short segment extraction + memmap + feature-only storage; no full-corpus ingest |
| TEXBAT recording terms | Research use allowed, redistribution discouraged | Obtain directly per user, keep raw files Git-ignored, publish only metadata and permissible derived results |
| External dataset access unavailable | Registration, expired links or rate limits | Upstream bundled small features + deterministic synthetic suite; blocked real evaluation clearly flagged |
| NEMESIS readme/code inconsistency | Possible API break or unresolved merge conflict | Pin tested commit; isolate adapter; maintain minimal NumPy signal feature smoke test |
| Baseline integrity monitor performs worse | Detection delay and poor confidence calibration | Preserve negative result, tune thresholds and test independent innovation gate |
| GPS/IMU timestamps do not match | Incorrect fusion can create fake improvement or failure | Explicit clock mapping, interpolation policy and alignment unit tests |
| Incompatible GNSS source formats | IQ vs RINEX vs SBF vs NMEA are not equivalent | Source-specific parsers; no fake format conversion |
| Model recognizes dataset identity | Spurious high accuracy due to leakage | Source/recording holdout, neutral feature schema and cross-dataset evaluation |
| Cheap inertial navigation drifts | Long outage can worsen position | Show error and covariance growth; disable misleading location confidence |
| CPU/GPU limits | Heavy RF acquisition or deep models may stall | CPU small-window processing; lightweight ML mandatory, DL optional |
| GPL/AGPL dependency integration | Licensing implications for distribution | Prefer MIT/Apache components for core, GPL tools as separate optional processes; retain notices |
| Dashboard dependent on internet | Offline demonstration could break | Local ENU trajectory Plotly plot as required, online tiles purely optional |
| Scope creep | Full software receiver and hardware control are large projects | Separate optional modules; keep complete synthetic demonstration always operational |

---

## 17. Completion deliverables

1. Runnable Python source repository and local CLI.
2. Interactive Streamlit dashboard with multiple scenario replays and defense comparisons.
3. Simulator with documented physical equations, IMU noise model and scenario definitions.
4. Real offline I/Q input/processing feature pipeline.
5. Statistical integrity monitor + ML anomaly detector + calibrated hybrid policy.
6. Protective GNSS/INS filter with degradation and recovery states.
7. Reproducible dataset registry, legal acquisition steps, streaming synthetic generator and provenance manifests.
8. Automated tests and reproducible baseline/ablation experiments.
9. `FINAL_EVALUATION.md` with result tables, failure cases, limitations, architecture, dataset citations and exact commands.
10. Concise presentation-ready demonstration recipe for **Space Technology** (physics/navigation) and **Cybersecurity** (threat detection/mitigation).

### Required final handoff from the CLI agent

```text
IMPLEMENTED:
- [only features actually working]

TESTED:
- [exact commands and result summaries]

DATASETS USED:
- [source, version, size, format, rights, coverage, provenance]

BASELINE VS SHIELD:
- [per-scenario results, including cases that become worse]

KNOWN LIMITATIONS:
- [truthful gaps and untested assumptions]

RUN LOCALLY:
- [exact clean-environment installation and demo commands]

NEXT OPTIONAL WORK:
- [raw-IQ deep-learning benchmark / GNSS-SDR / more independent real recordings]
```

---

## 18. Start-work instruction for the coding CLI

**Execute this specification now.** Audit the linked repositories first, then implement the dependency-gated milestones. Reuse existing modules when verified; do not rewrite mature algorithms gratuitously. Begin with a reproducible upstream baseline and an offline synthetic end-to-end route, then integrate IQ analysis, security logic, datasets and interface. Do not block the primary demonstration on huge external downloads, optional deep learning, a full GNSS receiver or WSL-specific tooling.

Make and record reasonable engineering decisions autonomously. Prefer a working system with honest measurements over an elaborate untested architecture. At every major milestone, run tests, write progress and technical decisions to `reports/EXPERIMENT_LOG.md`, and maintain a clear distinction between **implemented**, **verified**, **experimentally supported** and **planned**.

**Definition of done:** A local evaluator can launch a functioning GNSS security demo, reproduce the numbers reported, see the limits of the defensive system, and extend the dataset/testing pipeline without purchasing hardware or using paid resources.
