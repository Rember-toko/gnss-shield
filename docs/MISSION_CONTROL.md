# Mission control implementation brief

## Question and demonstration

When GNSS disagrees with inertial motion, what can the receiver infer, which updates does it accept, and what happens to its navigation error? Demonstrate one repeatable synthetic incident, inspect its decision, then compare with a recorded drive.

## Gap assessment before implementation

The existing simulator already generates ECEF satellite positions, masked pseudoranges, receiver trajectories and IMU samples. The evidence policy already reports thresholds, reasons, mitigation, coast time and usability. UrbanNav supplies recorded fixes and IMU with an independent position reference. The command uplink has its own frame and queue simulator. The missing pieces are shared receiver geometry, backend delivery state, a synchronized constellation display and a classroom workflow spanning these experiments.

## Sequence

1. Reuse the measurement generator and causal filters. Assemble deterministic epoch records and a separate evaluation table.
2. Model directed range availability and one terrestrial telemetry report per receiver per second. Keep the last received record visible with its age during isolation.
3. Render a globe, clock, evidence matrix and evaluation charts from those records. Reuse the recorded, signal and uplink workspaces.
4. Test replay boundaries, common geometry, missing data, recovery, presentation controls and offline startup. Record observed performance and fidelity limits.

## Architecture

```mermaid
flowchart LR
    S[Seed and scenario] --> G[Shared ECEF constellation]
    G --> A[RX-A ranges and IMU]
    G --> B[RX-B ranges and IMU]
    A --> F[WLS and inertial filters]
    B --> F
    F --> P[Onboard estimates and decisions]
    P --> T[Terrestrial delivery model]
    T --> O[Last received report per node]
    O --> C[Operator console]
    G --> C
    P --> E[Instructor evaluation]
    R[Synthetic reference trajectory and fault labels] --> E
    E --> V[Error comparison]
```

Python computes 121 one-second epochs once per seed and preset. Each receiver has its own trajectory, sensor noise, origin and filter state. The second receiver uses the first receiver's satellite ECEF positions. Each session owns a monotonic playback clock. At the requested 1 Hz display cadence the Streamlit fragment reads the current epoch, with a maximum of 121 stored epochs per receiver and twelve recent timeline transitions displayed. Slow rendering can skip displayed seconds while the trace retains every sample. Pause freezes mission time. Reset stops and rewinds. Stepping and seeking pause the clock. Streamlit carries UI updates over its local connection.

## Five-minute demonstration

| Time | Action | What the examiner can check |
| --- | --- | --- |
| 0:00 | Open the default mission and select Baseline. Rotate the globe, then switch to Network topology. | Ten synthetic satellites supply ranges to two receivers. Only the receivers send reports to the station. |
| 0:45 | Jump to Disturbance window. Inspect Evidence for RX-A, then RX-B. | Read the innovation and its limit. Compare with the range residual. Mutually consistent ranges can still disagree with inertial motion. RX-B supplies a separately simulated comparison. |
| 1:45 | Jump to Sustained response, then Return window. | Rejection removes the absolute position correction. The coast limit can expire before the filter accepts a fix again. |
| 2:30 | Jump to Assessment and select Evaluation. | Compare raw GNSS, ordinary fusion and Shield against the synthetic trajectory. Missed detections and unusable estimates remain in the scoring history. |
| 3:15 | Choose Link isolation, then Sustained response. | RX-A's report sequence freezes while RX-B remains reachable. At Assessment the current reports return. |
| 4:00 | Open Recorded replay, select M8T and experimental Shield. | After the fixed prefix the recorded Shield RMSE exceeds 8 km. Discuss inertial drift and the absence of spoofing-positive labels. |

For projection, collapse the sidebar and use the browser's fullscreen command (F11 on Windows). For an untimed presentation, use bookmarks and Step. The separate Command uplink workspace runs the original comparison on demand. Signal evidence opens the original digital sample analysis.

## Trace contract and replay

Download JSON in **Presenter notes and trace export**. In **Playback settings**, restore the file to regenerate its run and compare the entire decoded trace before replay. Cross-version numeric differences can prevent verification. The saved JSON remains independently readable.

| Version 1 field | Meaning |
| --- | --- |
| schema_version, scenario_id, provenance | Version, deterministic preset/seed/duration identifier, and synthetic source |
| satellites_ecef_m | Array indexed by epoch, satellite and Earth-fixed Cartesian axis, in metres |
| origins_lla, ranges_m | Receiver origins in degrees and metres, and measured pseudoranges by receiver, epoch and zero-based satellite index |
| receivers | Per receiver and epoch, derived WLS, ordinary fusion and Shield east/north coordinates in metres, decision inputs, limits, status, action and usability |
| event_id, node_id, sequence, t_rel_s | Stable scenario/receiver/epoch key, emitting receiver, epoch number and seconds from start |
| delivered, received_epoch, age_s | Modeled delivery of this report, last delivered sequence and age in simulation seconds |
| evaluation | Separate synthetic truth in local east/north metres, injected anomaly labels and method-specific horizontal errors |

Missing floats serialize as JSON null. The globe's blue links represent usable range samples in the simulator. The receiver locations use the last delivered Shield estimate. The topology is a scenario-model view and can show onboard range availability during a terrestrial outage. Operator verdicts and tracks use delivered telemetry. Evaluation explicitly uses the complete onboard history.

## Implemented scope and limits

- Seven deterministic presets exercise healthy navigation, position disturbance and recovery, gradual drift, regional disturbance, telemetry isolation, urban reflections and mixed faults. The same calibration and evidence policy drive all runs.
- Satellite motion is a circular approximation with Earth rotation. The view compresses height for readability. Nearby receiver markers overlap at globe scale. The topology and receiver selector resolve them individually. Orbit trails cover only elapsed mission time.
- Telemetry is a directed one-hop connection, with one report per second, same-epoch delivery when connected and drops during the configured outage. Range light time uses satellite ECEF and the last received receiver estimate. It is a geometric approximation. No relay routing, throughput contention or operational RF channel model is present in this navigation view.
- Spatial comparison displays independent receiver verdicts. It does not infer an emitter location or feed another correlated score into the decision. The service-use limits and modeled uncertainty are engineering assumptions.
- Synthetic scenarios label anomaly epochs for scoring. The recorded drive permits position-error evaluation against SPAN. Its spoofing false-positive rate, recall and detection delay are unknown.
- The focused implementation uses preset timing and two moving receivers. Arbitrary constellation design, editable node fleets, packet animation, a separate streaming gateway, transport authentication for the navigation reports, and source attribution are outside this build. There are no placeholder panels for those capabilities.

## Verification on the project Windows machine

On 23 November 2026 the required check passed all 61 tests, both startup checks, outbound-socket-blocked workflows, dependency consistency and four source checksums. The project report generator completed. Edge browser checks exercised play, pause, step, topology, evidence, JSON download and verified restore. A separate 390 × 844 viewport reached the evidence matrix with no document-width overflow. The desktop check at 1440 × 960 recorded no browser page errors.

The seed-42 benchmark prepared 242 receiver epochs in 0.92 s wall time and 0.83 s CPU time after imports and model loading. Preparing and serializing the globe took 0.22 s initially and 0.06–0.07 s in three subsequent samples. The JSON chart was approximately 228 kB; peak Python allocations during trace export were 3.25 MB. These are local samples. An Edge headless browser trial took 11.24 s from navigation to the first chart and 2.28 s for a step followed by visible clock confirmation. Rendering may skip displayed epochs during playback. No fresh-machine install or sustained frame-rate claim was tested in this revision.

[Machine-readable verification](../reports/verification.json) · [Performance measurements](../reports/mission-benchmark.json)
