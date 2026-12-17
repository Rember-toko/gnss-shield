# Next work — dependency-ordered roadmap

Current baseline: runnable offline prototype, 90 synthetic scenario/condition runs, recorded I/Q excerpt, unchanged upstream comparisons. Startup and real-session selection/audit are complete; later gates remain planned. No bulk-generation or research worker is scheduled in the background.

## 0. Reliable startup — current change

Deliver a root `start.bat` that resolves its own directory, uses `.venv`, verifies dashboard dependencies and opens the local system. Reuse a recognized existing dashboard. Report missing environments or port conflicts clearly. Preserve local-only binding and leave downloads, training suites and bulk dataset generation explicit.

Acceptance: run `start.bat --check` from another working directory; exercise existing-server reuse and a new-server health check with `--no-browser`; document stopping and troubleshooting. Normal startup can fit the small demo detector if its model is missing, as the existing app already does; it does not build a bulk dataset.

## 1. Select and audit a real clean navigation session

**Completed:** UrbanNav-HK-Medium-Urban-1 non-ROS subset, 132,403,880 downloaded bytes under a 500 MB cap. Manifest and hashes are in data/manifests/urbannav-medium.json. Native IMU, NMEA receiver, DMS reference and RINEX epoch/time parsers were exercised; raw receiver errors are measured separately. See REAL_SESSION_VALIDATION.md. Full protected fusion is not part of this completed gate.

Inspect official UrbanNav subset manifests first, then other permitted public clean GNSS/IMU/truth sources if a manageable subset is unavailable. Record independent dataset terms, exact files/sizes/checksums, modality availability, coordinate frames, time scales and truth quality. Select one session containing all required streams rather than acquiring unrelated partial sources.

Acceptance: a source/field capability matrix, reproducible acquisition manifest, aligned sample inspection and a documented small disk cap. No acquisition above the selected cap or gated account/rules acceptance is implicit in this roadmap. If the required fields cannot be acquired, record the concrete gap and select another source; do not invent truth or time offsets.

## 2. Complete frame/time adapters and establish clean navigation

Implement the selected source parser with strict units, frames, timestamps and missingness. Finish Aceinna body specific-force, attitude/gravity and high-rate IMU conversion independently. Integrate the inspected Stanford FDE API only where corrected satellite observations support it. Preserve the current simple core as a regression comparator.

Acceptance: analytic frame/gravity tests, known time-offset tests, adapter schema checks and clean positioning/uncertainty metrics against genuine reference truth. No malicious labels on ordinary urban multipath. Neither detector nor estimator may read evaluator truth.

## 3. Diagnose protection failures before expanding the model

Use saved synthetic failures to distinguish contamination before detection, sensor drift, incorrect covariance, over-rejection and recovery lockout. Compare policies on identical inputs. Calibrate statistics-only, ML-only and hybrid at comparable clean-session false-alarm operating points. Evaluate initially corrupted fixes and prolonged outages explicitly.

Acceptance: development/calibration changes frozen before new held-out seeds or sessions; shared-sensor baseline and ablations; detection delay, false alarms, navigation error and covariance coverage; both gains and losses retained. Replace or justify the current 25 m recovery bound using the declared operating envelope. Do not silently loosen gates to improve a table.

## 4. Independent recorded signal validation

Select a permitted spoofing-positive recording plus an independent clean calibration recording. Inspect tracking-product availability before considering a full software receiver. Re-extract the actual detector features with pinned processing and scenario timing, then test unseen recordings. Retain the current tiny raw excerpt as an I/Q parser/PSD fixture only.

Acceptance: raw-to-feature lineage, capture-level partitioning, no adjacent-window leakage, real time-based latency, hard-negative false alarms and explicit unknown labels. Report recorded detection separately from synthetic mitigation. Couple I/Q into navigation only with a demonstrated shared time/observable contract; unrelated recorded features plus synthetic motion remain hybrid replay.

## 5. Increase simulation fidelity and experimental diversity

After adapters and failure diagnostics pass, add configurable high-rate IMU, gyro-bias/attitude states, additional independent trajectory groups and better orbit/atmosphere/clock models where needed. Add 3D navigation only with tested attitude and reference-frame handling. Extend resource-bounded generation based on measured memory/storage cost.

Acceptance: deterministic physics checks, clean-state consistency and new distribution/session holdouts. Report independent trajectory counts; do not treat extra correlated windows as new independent evidence. Run larger benchmarks with a measured resource cap, not as an automatic startup task.

## 6. Product and reproducibility finish

Add tested resumable acquisition and source-specific preprocessing, consistent experiment manifests, PNG export, and browser visual QA when a browser is connected. Keep raw rights-restricted files out of exports. Update the report around the actual final implementation and repeat a clean-install offline smoke.

Acceptance: another machine can recreate the synthetic demo and, after separately obtaining the permitted dataset, reproduce at least one real navigation and one recorded detection evaluation. Check the original specification line by line, marking each item verified, partial, unavailable or optional.

## Execution rule

Work on one gate at a time, record decisions in EXPERIMENT_LOG.md and run checks appropriate to each change. Do not tune against held-out results or advertise real-world protection before the required real-data gates pass. Optional deep learning, GNSS-SDR and very large corpora follow these gates rather than blocking the working local demo.
