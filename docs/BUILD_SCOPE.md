# Build scope and simplification

The maintained system has four purposes: repeatable synthetic navigation, defensible anomaly/fusion comparisons, genuine digital I/Q analysis, and recorded GNSS/IMU replay through a local dashboard. One launcher starts it; one check command verifies it; one report command summarizes measured evidence.

[Satellite Shield](SATELLITE_SHIELD_GUIDE.md) adds an offline virtual satellite uplink experiment with sample level decoding, authenticated telecommands, bounded verification queues and keyed frequency hopping. The scope below describes the GNSS navigation laboratory.

[Mission control](MISSION_CONTROL.md) adds the classroom presentation and shared-constellation receiver comparison. The unified launcher is at the project root. Archived shortcuts still open the dedicated workspaces.

## Kept

- Typed units/time/provenance and separate evaluator truth.
- Satellite geometry, corrected-range WLS, bounded single-satellite exclusion and causal detector features.
- One clean-trained/calibrated synthetic IsolationForest plus statistical checks.
- Synthetic inertial protection/recovery comparisons, including negative results.
- A small genuine C/A I/Q fixture and read-only recorded I/Q handling.
- Recorded 400 Hz AHRS-aided position/velocity/bias fusion, measured errors and explicit unusable-coast flags.
- Budgeted acquisition for the two implemented real data paths, hashes, tests and offline replay.

## Stripped down

| Overkill / misleading surface | Decision |
| --- | --- |
| Four mandatory external source checkouts | None required for the core; X3I/NEMESIS reproduction is optional |
| Stanford/Aceinna adapters that did not power the working core | Removed from the runtime; old probe results/notices remain historical evidence |
| Oracle, ablation and failure-policy variants in everyday controls | Keep the measured research results, expose only the main synthetic policies |
| Duplicate train/calibrate commands for the same function | One train command fits and calibrates |
| Registry entries with no working adapter | Active registry contains only the two implemented data paths; baseline tools are optional research |
| A pretend prune command | Removed; no automatic deletion is hidden behind startup |
| Large default synthetic presets and retained stress caches | Keep capped generation code and measured stress evidence; archive redundant generated bulk |
| Full receiver, deep learning, SDR/WSL and GPU plans | Outside the maintained build; no unimplemented menu or dependency |
| Ad-hoc probes, setup logs and duplicated environments mixed into normal files | Separate research/history, central logs, archive disposable environments/caches reversibly |

The real filter intentionally uses the recorded AHRS attitude and a nine-scalar linear state. Building another full attitude estimator would add substantial uncertainty and maintenance without proving a navigation benefit here.

## What 'finished' means here

The cleaned application installs, launches, runs synthetic simulation and I/Q without network, replays the acquired real session, exports results, and passes its required checks. It reports failures rather than promising protection. It does not pretend that every feature in the original research wish list was implemented.

The biggest scientific limitation is substantive: Shield can reject usable real GNSS and drift badly. Removing code does not solve that. The default recorded view therefore presents ordinary fusion and makes the protection comparison explicitly experimental. New accuracy/protection claims require independent recordings and a separate evaluation protocol.

## Cleanup outcome

Nineteen unused/optional packages were uninstalled from the project environment; the pinned core has 58 Python distributions including its test tooling. Generated caches and the old setup environment were moved into artifacts/archive/2026-11-11. Automatic review blocked the proposed bulk deletion, so archiving was used instead; that move does not reclaim disk space. reports/cleanup.json lists the exact relocations. Original recordings, hashes, experiment metrics, source notices and the original specification were preserved.
