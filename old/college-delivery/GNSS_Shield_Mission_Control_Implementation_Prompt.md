# Implementation Prompt — GNSS Shield: Live Satellite Mission Control and Cyber Defense

You are the lead systems architect, full-stack engineer, simulation engineer, and cybersecurity analyst for an existing project named **GNSS Shield**. **Inspect the entire repository and its existing documentation, code, tests, datasets, and reports before making changes.** Use the repository as the source of truth; do not replace functioning research logic with visual mockups.

## 1. Project context to preserve

The README describes a local, CPU-only Python lab for unreliable GNSS, IMU-assisted navigation, anomaly detection, deterministic simulation, digital I/Q analysis, and recorded navigation replay. It also contains a separate **Satellite Shield** uplink experiment for simulated command delivery under flooding and narrowband interference.

Existing entry points include `start.bat` (GNSS dashboard at `127.0.0.1:8501`), `start-satellite.bat` (Satellite Shield at `127.0.0.1:8502`), Python CLI commands, synthetic experiments, a recorded UrbanNav GNSS/IMU/SPAN replay, optional TEXBAT I/Q excerpts, and evaluations/reports. Preserve these workflows, exports, tests, reproducibility, and offline operation. The existing **Signal lab** is separate from the navigation-estimate pipeline; do not falsely connect their measurements. UrbanNav is **not** a labeled spoofing-positive test set. Existing recorded evaluations do **not** prove general spoofing protection, and Shield can fail badly during sustained GNSS rejection because of inertial drift. Keep these facts visible in the upgraded interface and documentation.

## 2. Primary objective

Transform the project into a visually compelling, technically credible **interactive satellite-network mission control and GNSS cybersecurity digital twin**. The interface must feel like a premium aerospace operations console, but every prominent number, graph, link state, and defense verdict must correspond to real simulation state or transparently labeled recorded data.

The user should be able to watch a simulated Earth/space constellation, see data moving continuously between satellites, ground stations, receivers, and other explicitly modeled nodes, introduce a **synthetic unknown hostile entity** that corrupts GNSS measurements or disrupts modeled links, and watch a layered cyber-defense system detect, investigate, mitigate, and evaluate the incident in real time. Provide one unified guided demonstration in addition to expert tools.

**Implement this in the repository, not just as a design or architectural write-up.** If a subsystem is not feasible with the current code, implement the most defensible simulated alternative and label its fidelity honestly.

## 3. Main UI and aesthetic direction

- Build a responsive, dark, premium mission-control interface with disciplined typography, subtle glass-like panels, restrained accent colors, readable plots, smooth transitions, and clear visual hierarchy. Avoid clutter, excessive animation, nonfunctional decoration, or a generic black-and-green “hacker” aesthetic.
- Center the experience on an interactive **3D Earth/globe** with a fallback **2D network view**. Allow rotation, zoom, click-to-inspect, focus-on-node, filter by object type, satellite orbit trails, coverage footprints, receiver tracks, and a time scrubber.
- Display satellites, GNSS receivers, ground stations, communication relays (only when explicitly modeled), and potential adversarial emitters as separate node types. Node positions and links must derive from the scenario simulation, not arbitrary animation.
- Animate telemetry packets or pulses **only on active, supported links**. Show disconnected nodes as disconnected, with dropped/queued packets or rerouting where the modeled protocol supports it. Do not imply continuous transmission across nonexistent links.
- Provide a clear and consistent color/shape legend for normal, degraded, suspicious, compromised, isolated, recovering, and unavailable states. Include color-blind-friendly cues.
- Dockable or switchable panels: **Live Constellation**, **Network Topology**, **Telemetry**, **Attack & Incident Timeline**, **Defense Engine**, **Navigation Tracks**, **Signal Evidence**, **System Health**, **Experiments**, and **Evaluation**.
- Include an accessible guided tour and fullscreen presentation/demo mode. Tooltips must explain technical terms without hiding underlying measurements.

## 4. Credible space and network simulation

Create a configurable synthetic constellation and network environment:

- Multiple GNSS-like satellites with configurable orbital planes, orbital periods, visibility, satellite health, clock errors, and signal quality. Prefer a validated propagation library if practical; otherwise declare that orbital motion is an illustrative approximation. Never label synthetic orbital positions as live real satellites.
- Configurable ground stations and multiple receivers at distinct geographical locations. Some may be isolated; some may be connected through **modeled terrestrial or satellite communication links**. Support selecting any two nodes to inspect their path, link status, latency, delivery rate, and disconnect reason.
- Use line-of-sight, elevation/visibility, link status, latency, capacity, packet loss, interference, and routing assumptions where relevant. Expose the model assumptions and simulation fidelity.
- Distinguish accurately between **GNSS navigation signals (satellite broadcast to receivers)**, **receiver-to-backend telemetry**, and **satellite-command uplinks**. GNSS satellites should not casually form an arbitrary peer-to-peer messaging mesh. Inter-satellite links may be shown only for a separately configured communications-relay constellation.
- Integrate the existing Satellite Shield **flooding** and **narrowband-interference** experiments as a separate, clearly identified command-uplink scenario, while sharing the mission-control visualization framework.
- Simulate several receivers or vehicles concurrently, including trajectories and receiver-specific navigation uncertainty. Allow adding/removing nodes or choosing presets without restarting the whole application.

## 5. Continuous live data stream and playback

- Build a deterministic simulation clock supporting **Run, Pause, Resume, Stop, Reset, Step, Replay, 1×/2×/5×/10× speed**, plus timeline scrubbing and repeatable random seeds.
- Implement a continuous event/telemetry stream from Python simulation logic to the browser, e.g. FastAPI + WebSockets or Server-Sent Events where appropriate. Keep computation and visual rendering decoupled. Reuse existing calculation engines instead of duplicating them in JavaScript.
- Stream time-stamped messages for satellite state, receiver measurements, link events, GNSS/fusion estimates, detector evidence, defense verdicts, mitigation actions, and alerts. Give events stable IDs, scenario IDs, node IDs, and explicit provenance (`synthetic`, `recorded`, or `derived`).
- Target configurable simulation updates around 1–5 Hz and smooth client-side visual interpolation; optimize for a modest CPU-only Windows laptop. Do not promise exact refresh rates before benchmarking.
- Show live rolling plots and bounded event logs without page reloads. Implement bounded buffers, backpressure, reconnection handling, synchronized clocks, and download/replay of a full event trace.
- A paused or disconnected backend must never silently appear live. Display stale-data indicators and system heartbeat/latency.

## 6. Synthetic unknown-entity attack laboratory (simulation only)

Add a **controlled, offline, software-only adversary simulator**. The hostile actor starts as an **UNKNOWN ENTITY** with intentionally hidden synthetic metadata. Operators must infer what happened from evidence instead of being handed a fake exact identity.

Provide configurable **simulated** scenarios:

1. Normal operation and realistic benign faults/multipath.
2. Sudden GNSS position deception affecting one receiver.
3. Gradual, low-rate position drift intended to test detector sensitivity.
4. Replay-like or stale-measurement behavior and inconsistent time/clock indications.
5. Localized multi-receiver effects versus isolated single-receiver anomalies.
6. Mixed faults: spoofing-like measurement inconsistency plus ordinary sensor noise, outages, and intermittent recovery.
7. In the **separate Satellite Shield uplink lab**, simulate flooding or narrowband interference and its effects on command delivery.

Show an incident storyline: **baseline → suspicious measurements → evidence accumulation → alert → investigation → containment/mitigation → recovery → post-incident assessment**. For each scenario expose high-level controls such as start time, duration, affected receivers, severity, randomness seed, and recovery behavior. Record ground truth internally for evaluation, but keep the adversary's simulated origin concealed in normal operator mode; reveal it only in analyst/instructor mode or after the incident. Distinguish observed evidence, model inference, and scenario ground truth.

**Safety boundary:** No RF transmission, SDR broadcasting, real GNSS spoofing/jamming setup, public-device targeting, operational attack instructions, or live-network interference. Manipulate only synthetic measurements and isolated lab events.

## 7. Multi-layer cyber defense with transparent verification

Build a modular evidence-driven defense pipeline, ideally reusing the project's existing detectors, fusion filters, and evaluation framework:

- **Layer A — GNSS plausibility:** sudden jumps, unrealistic speed/acceleration, time discontinuities, clock irregularities, and satellite geometry/visibility plausibility.
- **Layer B — GNSS measurement consistency:** available pseudorange/innovation residuals, Doppler consistency, signal-strength/C/N0-like simulated features, satellite-to-satellite consistency, and receiver autonomous integrity checks where supported. Never claim to measure a feature absent from the underlying dataset or simulator.
- **Layer C — Independent sensor cross-check:** IMU dead reckoning, vehicle-dynamics constraints, GNSS-versus-IMU innovation, and explicit handling of sensor bias/drift.
- **Layer D — Spatial/network corroboration:** consistency across nearby receivers, where modeled and communicatively reachable; compare against relevant shared environmental events and independent references without assuming they are infallible.
- **Layer E — Statistical/ML anomaly detection:** reuse the existing trained synthetic model and calibration; expose scores, thresholds, model version, calibration source, and uncertainty. Do not claim the synthetic model was validated against genuine spoofing-positive recordings.
- **Layer F — Secure telemetry / communications checks:** provenance, freshness, sequence numbers, integrity/authentication **if actually implemented in the lab**, link-health anomalies, replay/stale messages, and clear separation between transport security and GNSS-signal authenticity.
- **Layer G — Decision and risk manager:** combine independent evidence into transparent **Normal / Watch / Suspected / High risk / Unavailable** states. Support hysteresis, confidence limits, user-tunable thresholds, reason codes, and false-alarm tradeoffs. Never imply that stacking weak correlated checks guarantees security.

For every verdict, display a **Verification Matrix** with each layer's latest input, measured value, threshold/reference, pass/warn/fail/unavailable state, last-update timestamp, and reasoning. Allow clicking through to raw traces and explanations. Distinguish **unavailable evidence** from passed checks.

Support bounded mitigation policies: mark GNSS untrusted, down-weight or reject suspect updates, fall back to inertial/alternative estimates when justified, warn on growing uncertainty, and transition to **navigation unavailable** once position quality is no longer safe to report as service-usable. Preserve continuous plotted error and confidence, including failed estimates: never hide worst-case drift or silently clamp error.

## 8. Operator workflow and visual storytelling

Ship at least these presets:

- **Healthy constellation:** continuous traffic, moving satellites, receiver navigation, baseline metrics.
- **Unknown signal intrusion:** one receiver gradually deviates, verification layers disagree, evidence accumulates, warning/containment is shown, and uncertainty evolves.
- **Regional anomaly:** multiple receivers exhibit correlated disruptions; illustrate what can and cannot be inferred about source and scope.
- **Link isolation and recovery:** a node becomes unreachable, telemetry shows stale/dropped data, and normal connectivity resumes if modeled.
- **Satellite Shield command uplink:** flooding/narrowband scenarios comparing command delivery, clearly separate from GNSS spoofing.
- **Recorded-data comparison:** replay the prepared UrbanNav GNSS/IMU/SPAN data with baseline fusion versus experimental Shield and prominently note the lack of spoofing-positive labels.

Provide a **guided demo** with scene bookmarks, clear annotations, incident timeline, satellite/receiver focus transitions, synchronized charts, and preloaded deterministic seeds. Keep analyst controls separate from the clean presentation view.

Key live metrics: number of visible satellites, number of connected/isolated nodes, message delivery, stream age, GNSS-vs-fusion position divergence, estimated position error (where ground truth exists), detector alert counts, false positives/false negatives (only when labeled ground truth exists), detection delay, navigation availability, and uncertainty growth. Never calculate a ground-truth-dependent metric for an unlabeled recorded session.

## 9. Implementation architecture and integration

1. Audit the repository structure, dependencies, startup scripts, tests, Python APIs, simulator and evaluation semantics. Write a short gap assessment before editing.
2. Keep Python as the authoritative simulation/analytics backend. Introduce a modular event-driven service layer and versioned telemetry schema. Prefer minimal intrusive changes.
3. For high-quality visualization, consider **React + TypeScript + Vite + Three.js/React Three Fiber** for an offline-capable 3D Earth and network topology, plus a Python **FastAPI** event gateway. Other architectures are acceptable if measured to be simpler and equally reliable. Do not require Cesium ion, paid tiles, cloud accounts, or public APIs for the default experience.
4. Preserve the current Streamlit dashboard and existing `start.bat`/`start-satellite.bat` behavior where feasible; add a clearly documented unified launcher, such as `start-mission-control.bat`, without breaking established commands or ports.
5. Add explicit scenario configs, typed event models, reusable components, mock/demo data only as a clearly labeled fallback, data exports, and automated test fixtures.
6. Keep satellite-network visualization and security detection logically separate, joined through timestamped scenario events. Avoid a giant monolithic simulator or frontend component.
7. Document provenance, model assumptions, threat model, limitations, offline setup, demo commands, and differences between simulated and recorded/real data.

## 10. Quality gates and acceptance criteria

- A fresh Windows installation can launch the mission-control experience with clear setup steps, at **zero required recurring cost**, working offline after dependencies are installed.
- The globe and network graph show multiple moving satellites, ground/receiver nodes, changing visibility and links, with no fabricated active streams over disconnected links.
- Telemetry, plots, incidents, defense evidence, and visualization update together from a **single synchronized scenario clock**, without manual refresh.
- An operator can start a synthetic unknown-entity incident, watch multiple verification layers produce evidence and a defensible verdict, and inspect individual rule outcomes.
- Users can compare raw GNSS, ordinary fusion, and experimental Shield estimates; full errors and unreliable fallback states remain visible.
- Users can run existing GNSS scenarios, Satellite Shield experiments, CLI evaluation commands, and recorded replay without regression.
- Label synthetic, derived, recorded, and unavailable information everywhere it matters. Report detection errors/uncertainty honestly, including bad Shield results.
- Provide deterministic tests for event ordering, seeded replay, link-state transitions, pause/resume, stale-data behavior, detector aggregation, mitigation state changes, and backend/frontend contracts.
- Add smoke tests for launchers and benchmark CPU use, UI update latency, memory consumption, and simulated throughput. Record results instead of asserting unmeasured performance.
- Verify responsive layouts, readable typography, no clipping/overlapping elements, accessible interaction and reduced-motion support.

## 11. Execution approach and final deliverables

**Do the work, not merely the planning.** In this order:

1. Inspect existing code/docs/results and inventory reusable components versus gaps.
2. Present a concise system architecture and implementation sequence, then begin implementing immediately; make reasonable choices without stopping for approval.
3. Implement the authoritative scenario clock, event stream, and simulation/network model.
4. Implement the live visual interface and synchronized controls/plots.
5. Implement synthetic unknown-entity incidents and modular, auditable verification/response layers.
6. Integrate existing GNSS simulation, real replay, signal lab, and distinct Satellite Shield uplink experiments honestly.
7. Add demo presets, exports, documentation, tests, and performance checks.
8. Run the existing and new test suites; fix failures where feasible.

Deliver working source code, an updated README, a clear architecture diagram, a scenario/event schema, launcher scripts, a polished guided demonstration, test results, known limitations, and a concise summary of **implemented vs. stubbed vs. future** functions. Do not claim any defense capability that the evidence does not substantiate.
