# GNSS Shield — Mission Control

## The next iteration: Navigation Trust & Fail-Safe Demonstrator

**Single-sentence thesis:** A navigation system should not merely detect suspicious satellite positioning; it should decide when to accept, discount, coast on inertial sensors, or explicitly declare its position unreliable—and show the measurable consequences of each choice.

**Presentation hook:** *"What should a self-driving system do when GPS and its motion sensors disagree—and what if its defence makes the error worse?"*

This is a **replay-first, synthetic-observation laboratory**, not a radio-transmitting demonstration or a certified anti-spoofing product. Keep the existing GNSS Shield Python core and its measured evidence, then add a compelling mission-control interface and a testable safety-policy extension.

## Starting evidence — do not rewrite history

Source documents: `cyber_security_report.pdf` and `space_technology_report.pdf` (12 November 2026); they report the **same implementation**, framed for different electives.

Already implemented:
- Repeatable observation-domain scenarios; WLS GNSS positioning; synthetic 7-state and recorded 9-state inertial filters.
- Statistical and clean-trained anomaly detection; downweight/reject/recovery decisions.
- UrbanNav-HK-Medium-Urban-1 replay, digital I/Q diagnostic branch, Streamlit dashboard, hashes, exports and regression checks.
- 90-run paired synthetic suite; existing verified workflow with 56 regression tests.

Known limitations that must stay visible:
- Synthetic revised Shield: mean run RMSE 14.915 m vs legacy 15.683 m, with fault-epoch recall decreasing from 74.0% to 45.2% and clean-epoch FPR from 27.9% to 22.6%. These fault labels are **not** a pure spoofing-recognition rate.
- Recorded alternate F9P: fusion 3.962 m vs revised Shield 4.475 m suffix RMSE.
- Recorded M8T: fusion 155.393 m vs Shield 8,288.501 m suffix RMSE; recorded standalone F9P: fusion 127.838 m vs Shield 430.226 m.
- No confirmed attacks in the recorded UrbanNav drive. Recorded replay lacks the full synthetic signal/residual/ML feature set. Severe errors must **never** be discarded or concealed.
- No validated sample-to-PVT receiver, real RF attack, cryptographic authentication, or certified safety bound.

## The demonstrator — what an examiner sees

A full-screen dark **Navigation Mission Control** with:
1. **Main route replay:** simultaneously show reference truth (evaluator-only), raw GNSS, ordinary GNSS+IMU fusion, old Shield, and candidate Shield v2. Label the reference route as a post-run evaluator overlay; never feed it to the running policy.
2. **Interactive scenario selector:** clean sky; urban multipath; gradual and coherent *synthetic observation displacement*; GNSS dropout; recovery; recorded real-world nominal drive. Never represent a synthetic scenario as an observed field attack.
3. **Playback controls:** pause, scrub, slow-motion, jump to decision/event, and exactly repeat a seeded scenario.
4. **Trust state:** ACCEPT / DOWNWEIGHT / COAST / UNAVAILABLE / RECOVERING, alongside the evidence that caused the choice and which features are unavailable in recorded data.
5. **Uncertainty and service state:** covariance footprint, seconds since a trusted update, position error shown only in evaluator mode, and prominent UNAVAILABLE when accuracy is not defensible.
6. **Evidence strip:** pre-update innovation/NIS, satellite count and C/N0 if present, policy action, current time; at the end show RMSE, P95, max error, fault recall, clean false-positive rate, 95% empirical coverage and usable-output fraction.
7. **Counterfactual split screen:** same exact recorded input, old Shield vs ordinary fusion vs candidate policy, with original failures displayed intact.

Visual polish is important but subordinate to reproducible evidence: synchronized camera tracking, route trails, restrained color coding, graceful timing, responsive dark UI, elegant subtitles for screen recording. No fabricated real-time satellite imagery or invented attack detection.

## Engineering improvement: Fail-Safe Trust Policy v2

The current research gap is not 'another ML accuracy point'; it is the **cost of false measurement rejection and unsupervised inertial drift**.

Build a candidate *policy*, not a new full receiver:
- Maintain existing detector features and explicit feature-availability masks.
- Separate **evidence of inconsistency** from **operational decision** and **confidence to report a usable position**.
- For mild conflicts, attempt bounded measurement downweighting; for persistent conflicts, apply monitored rejection and finite coasting; for long gaps, declare position unavailable rather than returning a plausible-looking but unsupported fix.
- Include hysteresis and conservative reacquisition checks to avoid rapid toggling or uncontrolled lockout.
- Distinguish degraded-but-usable from unavailable. Do not present 'UNAVAILABLE' as recovered accuracy.
- Make outputs explainable: rule, observed feature, age of last accepted fix, covariance, and policy choice.
- Any external aiding (wheel speed, map matching, smartphone motion) is an **optional new sensor with its own model and evaluation**, not assumed ground truth.

**Core outcome to test:** Can v2 reduce catastrophic **usable-looking** error and harmful false rejection without materially worsening coverage, recall, or ordinary-route accuracy? If the answer is no, present the failure and explain it.

## Reuse / build boundary

- Retain existing `src/gnss_shield/` implementation, datasets, report-generation scripts, and measurement provenance.
- Export a stable epoch-by-epoch JSON/Parquet playback contract from Python. Avoid rewriting GNSS math in frontend code.
- Keep the working Streamlit research dashboard. Add an optional self-contained visual frontend in **React + MapLibre GL JS + Plotly**, reading exported traces. A quick iteration may stay entirely in Streamlit/Plotly if this gives a reliable demo sooner.
- Use **Aceinna/gnss-ins-sim** (MIT) for additional GPS/IMU motion and sensor scenarios after checking coordinate/time conventions: https://github.com/Aceinna/gnss-ins-sim
- Use **MapLibre GL JS** (BSD-3-Clause) for interactive route and 3D environment presentation: https://github.com/maplibre/maplibre-gl-js
- Look at **GNSS Guardian** for presentation inspiration and possible labelled-dataset discovery, but **do not copy code/assets without checking its licence**: https://github.com/szyraf/gnss-guardian
- Use **Stanford GPS Lab's spoofing-detection** (MIT, MATLAB) as methodological reading or optional baseline, with paper attribution: https://github.com/stanford-gps-lab/spoofing-detection
- For demo maps, retain proper data/tile attribution. Do not bulk-download `tile.openstreetmap.org` tiles for offline video; use permitted/self-hosted map data or record a legitimately rendered browser session.

## Implementation queue (dependency order, not dates)

1. **Freeze the baseline:** run existing synthetic, recorded, signal, hash and regression checks; archive results and scenario seeds. Preserve old policy outputs.
2. **Playback contract:** export time, route coordinates, estimates per policy, uncertainty, decision, evidence fields, usable state and evaluator-only truth/labels.
3. **Mission Control UI:** one synchronized map, timeline and event inspector; deliver one seed-reproducible synthetic scene and one actual recorded scene first.
4. **Policy v2:** implement finite-coast/state handling, explicit degraded/unavailable output, measured recovery behavior and audit logs. Keep existing fusion as an untampered control.
5. **Benchmark:** paired existing seeds plus genuinely unseen scenarios/sessions, all policies on identical observations; report family-level failures, severe tails, service availability, false rejects, actual confidence coverage and time-to-detection/recovery.
6. **Presentation:** pre-cache permitted visual assets, add deterministic replay mode, create concise on-screen captions, capture one full-screen 60–75 second walkthrough; retain raw table/CSV backup for questions.

## Deliverable acceptance tests

- A replay consistently renders all trajectories and synchronized decisions from the saved evidence files with no backend randomness.
- Synthetic ground truth and fault masks never reach runtime detection/policy functions.
- Recorded scenes explicitly say **"nominal recording; no confirmed spoofing labels"** and mark unavailable feature channels.
- No hidden catastrophic error: full-timeline RMSE/P95/max error and usable-output fraction are reported together.
- An experiment can recreate the same policy decision from its seed, input files and frozen configuration.
- The new policy does not claim improvement unless paired held-out metrics support it. Failure handling remains a worthwhile educational result.
- The application launches locally without paid APIs, without RF emissions and without an internet connection for the scientific computation. Background map tiles are optional presentation assets.

## Demo scene order — 60–75 seconds

- **0–8 s: Hook.** "GPS says you're here. Your motion sensors disagree. Which would you trust?" Show moving vehicle and overlapping routes.
- **8–22 s: Controlled fault.** Start a clearly labelled *synthetic observation-fault scenario*. GNSS estimate separates; signal/evidence panel reacts.
- **22–36 s: Three decisions.** Show raw GNSS, ordinary fusion, legacy Shield; reveal a case where rejection causes excessive drift.
- **36–51 s: Candidate response.** Rewind identical replay. Show v2 downweight/coast/UNAVAILABLE behavior with auditable causes; never claim that blanking the position improves physical accuracy.
- **51–64 s: Real evidence.** Cut to the actual UrbanNav nominal recording and original severe-failure bars. Explain what still needs validation.
- **64–75 s: End frame.** "GNSS Shield: Detect uncertainty. Decide safely. Prove the outcome." Show baseline and v2 metrics only if computed.

## Two subject-specific narratives from one build

- **Cyber Security:** a cyber-physical *measurement integrity and decision-policy* problem. Anomaly ≠ proven malicious intent; a false positive can cause denial of useful position.
- **Space Technology and Applications:** a *satellite-based navigation user-segment reliability* problem. Satellite ranging, geometry, terrestrial signal quality, inertial aiding, continuity and uncertainty. Do not claim spacecraft guidance.

## Examiner conversation starters

- "Why can rejecting suspicious GPS be *more dangerous* than accepting imperfect GPS?"
- "Would you rather report a wrong precise location—or admit the position is unknown? How do you quantify that trade-off?"
- "If five detectors agree using the same measurements, do you have five independent pieces of evidence?"
- "Why does success on synthetic faults fail to prove resilience on a real drive?"

**Scope freeze:** First ship a compelling *truthful comparison*. Only then add v2, then optional new sensing/datasets and cinematic polish. There is no need to build a complete software radio receiver to make this an excellent college demonstration.
