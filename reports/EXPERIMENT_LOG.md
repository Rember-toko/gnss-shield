# Experiment and engineering log

## 2026-11-11 — Small evidence policy and depiction revision

Preserved earlier metrics under detection_review. Development review used seed 42 and the already-inspected recorded drive. A scalar cumulative-NIS probe (clip 20, allowance 3, limit 8) missed the gradual-fault interval and raised benign multipath alerts, so it was dropped. Chose two moderate motion conflicts before rejection, immediate extreme/residual rejection, explicit missing-IMU UNKNOWN and stale-output marking before fresh evaluation. No post-evaluation threshold tuning followed.

Fresh paired synthetic seeds 410–414 cover 90 runs: mean run RMSE legacy 15.683m / revised 14.915m; 13 better, 71 unchanged, 6 worse. GNSS-present pooled false-alarm rate 27.9% / 22.6%, fault-epoch recall 70.9% / 42.9%. This is lower false alarms and lower error at a substantial recall cost, not validated stronger detection. Recorded M8T remains over 8km RMSE; other recorded receiver errors are unchanged. Detailed generated evidence is in DETECTION_REVIEW.md. Evaluator truth remains outside runtime filters.

Added current checks/thresholds, evaluator-only fault shading, response summary, modeled covariance ellipse, and dotted unusable forecasts with no current-position marker. Required workflow passed: 56 tests, launcher check, socket-blocked simulation/IQ/recorded replay, pip check and four source-file hashes. Report generation passed. No screenshot QA was possible. Added no runtime dependency.

## 2026-11-11 — Real navigation source audit gate completed

Audited UrbanNav first as planned and selected Medium-Urban-1. Pinned source commit e53717a40c94803cd479a140433f6d803b1a0876 explicitly applies MIT to linked dataset files; archived source, license, synchronization and extrinsic documents. Selected only the official GNSS/NMEA ZIP, Xsens IMU CSV and SPAN reference text. Actual acquisition: 132,403,880 bytes under a 500,000,000-byte cap; each SHA256 is pinned. No camera/LiDAR bag, paid service, account, or additional agreement was needed.

Native parsing validated 314,194 IMU samples and 787 reference epochs. UTC/GPS mapping matches exactly with the source-documented May-2021 18-second offset. Integer IMU nanoseconds are preserved; body force retains gravity and is not passed into the existing planar filter. Observed IMU rate is 400.005 Hz over the full interval. RINEX epoch headers are GPS time and are audited without claiming a pseudorange solution; no broadcast ephemerides are present.

Separate raw receiver errors were measured at matched available UTC epochs: alternate F9P 3.644 m horizontal RMSE (777 epochs), standalone F9P 2.892 m (657 epochs), and M8T GC 127.101 m (738 epochs). The standalone F9P's 131-second gap matches upstream issue 11 and is retained without filling; unequal coverage prevents declaring it the best receiver from RMSE alone. M8T's large errors remain in evidence as nominal urban degradation, not confirmed spoofing. Reference Q codes vary and lever-arm correction is not applied.

Added strict NMEA/IMU/DMS/time parsers, manifest hash verification for grouped files, a recorded-data CLI path and a separate dashboard tab. Forty tests pass, including checksum, ellipsoid-height, UTC/GPS, no-extrapolation, nanosecond precision, quaternion validation and dashboard receiver switching. Recorded replay passes with outbound Python sockets blocked. Figure was rendered and visually checked; plots break at missing-fix gaps. Final report and limitations now distinguish completed acquisition/raw receiver validation from unimplemented protected real fusion. No synthetic detector threshold was retuned using this session.

Next gate: verify world attitude/gravity conventions and antenna/reference transforms, implement high-rate real fusion, and acquire pinned ephemerides for raw RINEX WLS/FDE. This audit does not establish Shield gains on real navigation.

## 2026-11-11 — Initial audit / M0

Read the complete user-supplied build contract. Created an isolated Python 3.11 environment and local Git repository. Cloned four upstream projects without changing their source; pinned commits in upstream-lock.json. No remote repository was created. Inspected dependency metadata, licenses, API implementations and tests before writing adapters.

Initial dependency resolution selected pandas 3.1.1 and scikit-learn 1.9.1; Windows Application Control blocked individual extension DLLs. Replaced these with older supported registry versions (pandas 2.2.3, scikit-learn 1.5.2; NumPy 2.1.3, SciPy 1.14.1, PyArrow 18.1.0, Streamlit 1.41.1). No endpoint/security settings were changed. Exact tested environment captured in requirements-lock.txt. Initial pyproject UTF-8 BOM caused TOML parsing failure and was removed.

X3I tests initially failed when launched from our root because fixture paths are relative to its root. Re-running from upstream/gnss-integrity gives 23 passes. Unmodified pipeline produces sustained and bounded ds2/ds7 results and plots. Recorded CSV detector scores are separately exported. Its README performance claims are not assumed to reproduce numerically; our measured tables are authoritative for this checkout/environment.

## M1 / M3 / M4 — Core pipeline

Implemented checked WGS84 transforms; time conversion requires caller-supplied dated GPS–UTC offset. Core uses relative seconds, corrected pseudoranges with receiver clock state, simplified moving circular inclined orbits, elevation-based noise, planar level IMU and bias/noise. Models fit clean whole-run groups 100–107; calibration uses groups 200–204; held-out evaluation uses 300–304. Seed modulo five spans stationary, straight, turning, stop/go and accelerated motion. OOD conditions double motion scale and increase range noise. Truth and labels are evaluator-only objects and separately serialized tables.

Development seed 42 recovery initially exposed a state-machine weakness: growing inertial covariance made the corrupted position look statistically acceptable, contaminating the filter before recovery. Shield RMSE was 105.21 m versus naive 50.40 m. Added a 25 m absolute discrepancy operating envelope while recovering, without reducing reported covariance. Development RMSE became 2.30 m. Added a regression preventing covariance-only trust restoration. This is an explicit engineering prior, not a globally calibrated integrity guarantee. Held-out failures are retained without retuning.

Comparisons use identical sensor arrays. Naive GNSS now explicitly holds its last valid fix during missing observations so its full-timeline errors are comparable to continuous inertial tracks; raw availability is separately reported. Coherent deception remains sustained to run end; recovery is a bounded error period. This avoids presenting two identical test families as independent evidence. Bounded single-satellite residual exclusion is implemented locally; optional Stanford WLS agrees on a noiseless probe. Aceinna's native adapter passes, but full gravity/attitude integration remains unavailable.

## M2 — Real and generated digital samples

35 selected NEMESIS upstream simulator, code and propagator tests passed. NEMESIS outputs actual complex128 I/Q and our code computes Welch PSD, power and a bounded 1 ms C/A acquisition. Unit fixture recovers known 317-sample code phase and 1000 Hz Doppler. No sample-to-PVT decoder or hardware output exists.

Resolved TEXBAT links from its official page/index. Read official XML and scott.m before acquisition. Requested a strictly bounded HTTP range, received HTTP 206, stored exactly 2,000,000 bytes / 500,000 complex int16 samples, and hashed them. Processed seven bounded windows. Raw files excluded from Git; no redistribution. The excerpt is cleanStatic at 0 s and has no usable independent navigation truth or spoofing-positive labels. Independent recorded detector evaluation instead uses upstream derived feature files, with lineage limitations explicit.

## M5 / M6 — Interface and evidence

Streamlit dashboard provides cached run selection, replay slider and play/pause plot, ENU tracks, synchronized error plot, risk states, covariance, satellite diagnostics, real/generated I/Q, provenance and export buttons. AppTest verifies rendering and policy changes. No connected browser is available for screenshot inspection; visual browser QA is therefore unverified.

Streaming generator serialized 100 independently seeded runs under its storage cap, writing observations, IMU and evaluator truth separately. Larger streaming smoke and resource measurements are in generator_stress.json and efficiency.json. Synthetic reports retain every policy/scenario including worse results and group-bootstrap intervals. Only five independent trajectory seeds per stratum: intervals are descriptive and do not establish real-world performance. Recorded clean multi-sensor evaluation is explicitly skipped, not fabricated.

Final commands, outcomes, milestone status and remaining requirements are generated in FINAL_EVALUATION.md. Failed setup attempts are preserved in logs where useful; a passing final report does not erase the initial failure mechanism.

## 2026-11-11 — Next-work roadmap and launcher

Created reports/NEXT_WORK_PLAN.md with dependency gates: real-session audit, frame/time adapters, weak-case diagnosis and calibration, independent recorded-signal validation, fidelity/diversity, tooling and reproducibility. These are future work, not a claim of completion.

Added start.bat and scripts/launch.py. Launcher resolves the project root, uses the existing .venv, checks actual dependency imports, reuses a recognized running dashboard, binds a new server to localhost and opens a browser after readiness. Missing dependencies and occupied unverified ports produce actionable errors. No installation/download or bulk generation is started. Browser opening can be disabled; a missing demo model retains the existing app's small first-use fit behavior.

Verified start.bat --check from D:/ (outside the project); existing-server reuse returned successfully without a duplicate; a temporary new server on port 8502 returned HTTP health ok and was then stopped. The original dashboard on 8501 was retained. No connected browser is available to verify automatic browser-opening visually.
