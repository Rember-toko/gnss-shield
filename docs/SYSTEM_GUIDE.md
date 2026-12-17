# Understanding GNSS Shield

Browse the [dashboard screenshot gallery](SCREENSHOTS.md) for the individual media files. The repository includes the [project defense slides](../output/college/Presentation.pptx) with speaking notes. The [README](../README.md) covers clean installation and the GitHub verification workflow.


Use the [HTML interface walkthrough](../output/college/Interface-walkthrough.html) for a five-minute demo route, speaking pointers, and downloadable annotated screenshots of the unified console. The [printable PDF](../output/college/Interface-walkthrough.pdf) includes the same screenshots and notes with a linked table of contents.

For a recorded demonstration, play the [narrated walkthrough](../output/college/Mission-narrated.mp4) or step through the [full 121-frame recording](../output/college/Mission-full-replay.mp4). Each frame in the full recording corresponds to its mission second. The [threshold study](../output/college/Motion-threshold-study.pdf) compares five NIS limits using the same observations on each trajectory.

For a first run, follow the [ten-page operator guide](../output/college/Operator-guide.pdf). The [technical report](../output/college/Technical-report.pdf) includes the full scenario-level comparison.

GNSS Shield is a local navigation laboratory. It shows what happens when satellite positioning becomes unreliable, how an inertial sensor can help, and where protection fails. Open **start-mission-control.bat** for the unified console.

For virtual satellite command reception, see the [Satellite Shield lab guide](SATELLITE_SHIELD_GUIDE.md). This guide covers the GNSS navigation laboratory.

For the college demonstration, launch **start-mission-control.bat**. Select a receiver, seek a scene and inspect its decision in Evidence. Navigation tracks show delivered estimates. Evaluation compares onboard estimates to the synthetic reference. [Mission control guide](MISSION_CONTROL.md)

## The basic idea

**GNSS** provides absolute position from satellites. **IMU** measures motion using accelerometers and gyroscopes. GNSS can be wrong; IMU-only positioning gradually drifts. A **fusion filter** combines their strengths. A **detector** checks whether incoming measurements disagree with the expected motion or satellite geometry. The **Shield policy** decides whether to accept, reduce the influence of, or reject a GNSS update.

The important distinction is that detecting an anomaly does not prove spoofing. Buildings, sensor faults, timing mistakes and ordinary noise can also cause disagreement.

```mermaid
flowchart LR
    S[Simulated GNSS and IMU] --> P[Validate units and time]
    R[Recorded GNSS and IMU] --> P
    P --> D[Check measurement consistency]
    P --> F[Predict motion and fuse GNSS]
    D --> A[Accept, downweight or reject]
    A --> F
    F --> U[Dashboard: tracks, errors, uncertainty]
    T[Reference truth: evaluation only] --> E[Measure position errors]
    F --> E
    E --> U
```

Reference truth measures whether the result was good. It must never tell the live filter where to go or when an anomaly starts.

## Two navigation modes

**Simulation** creates a route, satellite measurements and noisy IMU data from a repeatable seed. Scenarios include clean reception, multipath, bad satellite measurements, gradual error, GNSS loss and recovery. Because the route is generated, its exact truth is known.

**Recorded replay** uses the UrbanNav drive: real receiver fixes, about 400 IMU samples per second and a separate SPAN reference. Its results show what the implementation actually does on one urban session. This is not a labelled real spoofing attack test. Real fusion uses the sensor's recorded orientation; it is an AHRS-aided position filter, not a new full attitude estimator.

Changing a seed changes a synthetic experiment. Selecting a recorded receiver changes which real receiver is replayed. These are different sources of evidence and should not be mixed into one accuracy claim.

## Read the three tracks

| Track | Behavior | What it helps you judge |
| --- | --- | --- |
| Naive GNSS | Uses available fixes; holds the last position during gaps | What GNSS alone provides |
| Unprotected fusion | Combines motion sensing with every valid GNSS fix | Whether fusion itself helps |
| Shield | Checks consistency before accepting GNSS | Whether protection helps beyond ordinary fusion |

Shield can be worse. A false rejection can force long inertial coasting; that can cause much more drift than accepting an imperfect fix. Look at error, coverage, uncertainty and time spent rejecting—not just a detector score.

## What happens in one update

1. Read timestamped IMU samples and predict movement.
2. When GNSS arrives, compare it with that prediction.
3. Evaluate available evidence. Synthetic satellite observations support residual checks; a recorded position fix alone does not provide those satellite residuals.
4. Accept, downweight or reject the update.
5. Save position, covariance, decision and evidence for the dashboard.

For real replay, many high-rate IMU samples are integrated between GNSS fixes. **Gravity must be removed in the correct coordinate frame.** The code cannot treat a stationary accelerometer's roughly 9.8 m/s² upward reading as vehicle acceleration.

## I/Q is a separate experiment

I/Q means two digital sample components representing a radio signal. The I/Q view computes actual sample power, spectrum and a bounded GPS code-correlation search. It can use a small generated C/A fixture or a recorded TEXBAT excerpt.

**The current system does not decode those samples into the navigation tracks.** Navigation and I/Q are separate branches. The generated fixture is a signal-processing demonstration, not a full satellite constellation or a radio transmitter.

## Interpreting the screen

- **Position error:** distance from the evaluator's reference position. Lower is better, but compare methods over the same times.
- **RMSE:** one summary of position error; large mistakes have more influence.
- **Covariance / uncertainty:** the filter's model of how uncertain it is. Check its measured coverage; it can be overconfident.
- **Innovation / NIS:** how surprising a new GNSS fix is relative to the predicted position and assumed uncertainty.
- **Recovery:** cautious GNSS reacceptance after rejection. This is a difficult part of the design, not proof that a returning fix is trustworthy.
- **CLEAN:** no selected test currently objects. It does not mean guaranteed spoof-free.

## A short walkthrough

Open **Checks at this second** to see motion agreement, satellite range consistency and the signal-feature baseline, with actual measured values and limits. Missing evidence is labelled unavailable. These checks share measurements and are not independent votes or spoofing probabilities.

A first moderate motion conflict reduces GNSS influence; a second consecutive conflict rejects it. Extreme motion disagreement or an unresolved satellite-range fault rejects immediately. Missing IMU means UNKNOWN, not a confirmed attack. Five consistent recovery fixes and the existing distance limit guard re-entry. These are engineering rules, not safety guarantees.

The shaded fault interval comes from simulation truth for explanation only. The runtime detector never sees it. A modeled 95% ellipse shows uncertainty at the replay position; it can underestimate real error. After more than 30 seconds without an update, excessive modeled uncertainty, or missing motion evidence, the prediction is marked unusable: the route becomes dotted and the confident position marker disappears. Full-run scores still include these predictions. Recorded replay offers an epoch inspector, with absent ML and range checks labelled unavailable.

The revision reduced average position error and false alarms on fresh synthetic runs but also reduced fault-epoch recall. Recorded protection remains unreliable. See [the paired review](../reports/DETECTION_REVIEW.md) for results and limitations.

1. For this dedicated GNSS dashboard walkthrough, run `.venv\Scripts\python scripts/launch.py` and keep the console open.
2. Choose Signal returns (the `recovery` scenario), run it and press Play. The default seed is 42; method and seed are available under More options.
3. Try gradual deception or mixed faults. Observe that protection can fail.
4. Open Recorded replay and select the alternate F9P receiver. Compare real tracks and coverage. Treat experimental Shield output cautiously.
5. Open Signal lab to inspect signal samples. Remember that this branch is separate from positioning.

Use the collapsible left sidebar for navigation and experiment controls. Collapse it to give the graphs more space. The interface is black, white and grey; chart colours distinguish the tracks. Simulation settings apply when you press Run scenario. The full route appears first. Play/Pause, Reset, Full route and the slider share one time index for the route, error cursor and current decision. Error scores summarize the complete run using RMSE, not just the selected time; lower is better. Main-screen states show what is happening and a plain-language reason, while exact codes remain in Details. Open More options in the sidebar when needed. Downloads use one file selector and one Download button; Position results CSV contains coordinates and errors.

No data download or bulk synthetic generation should start merely because the dashboard opens. If a small synthetic detector model is missing, the demo can fit it locally on first use.

## Where to look in the code

| File | Responsibility |
| --- | --- |
| `src/gnss_shield/sim.py` | Generate repeatable navigation scenarios |
| `contracts.py`, `recorded.py` | Validate and load the measurements |
| `nav.py` | Coordinate conversion, satellite positioning and synthetic inertial filter |
| `detect.py` | Features, anomaly model and accept/reject policy |
| `fusion.py` | High-rate recorded IMU/GNSS fusion and its evaluator |
| `iq.py` | Digital signal readers, spectrum and code correlation |
| `evaluate.py` | Synthetic comparisons and metrics |
| `app.py`, `cli.py` | Dashboard and command-line entry points |

Read README.md for current commands, CHANGELOG.md for changes, and the reports for measured results. The original specification describes a larger research ambition; the maintained application is simplified around these working parts. AGENTS.md carries the change-log requirement into future project work.


## Deeper technical walkthrough

### Start with the question, then choose the evidence

Use Simulation to ask whether a method responds to a known injected fault. Use Recorded replay to ask whether it behaves sensibly on actual sensor data. Use Signal lab to ask what can be measured in digital samples. These are three experiments, not stages of an implemented receiver. Historical hybrid experiments use recorded-derived features with synthetic navigation; they belong in a separate evidence category.

The two elective reports in `old/college-delivery/elective-reports/` share the same technical scope, equations and experiments. The Space Technology and Applications version emphasizes user-segment positioning and continuity. The Cyber Security version emphasizes measurement integrity, threat assumptions and defensive-response failures. Each HTML embeds its figures and CSS; its PDF preserves the ordered A4 layout.

### 1. Understand what a satellite fix estimates

The simplified corrected-range model is `rho_i = norm(s_i - r) + b + error_i`, where satellite and receiver positions are ECEF metres and `b = c * clock_error_seconds`. Four unknowns require at least four usable satellites. The solver iteratively estimates the three receiver coordinates and clock offset. It weights each residual by its assumed range sigma, rather than treating every satellite equally.

The residual sum `J = sum((residual_i / sigma_i)^2)` is compared with a nominal chi-square threshold with `m - 4` degrees of freedom. With no positive residual degrees of freedom there is no redundant consistency check. Single-satellite exclusion searches a bounded set of leave-one-out solutions. It can help isolate inconsistent ranges but cannot prove authenticity: a coherent false position can remain geometrically consistent.

ECEF is Earth-centred; ENU is local east, north and up. The local transform is `p_enu = R * (r_ecef - origin_ecef)`. Never subtract latitude/longitude degrees and call the result metres. For NMEA, convert mean-sea-level altitude to ellipsoidal height using geoid separation before WGS84 conversion.

### 2. Follow one prediction and update

The synthetic filter estimates seven quantities: east/north position, east/north velocity, yaw and two acceleration biases. It rotates bias-corrected body acceleration into the navigation frame and predicts:

```text
p_next = p + v*dt + 0.5*a*dt^2
v_next = v + a*dt
P_predicted = F*P*F_transpose + Q
innovation = measured_position - predicted_position
S = H*P_predicted*H_transpose + R
NIS = innovation_transpose * inverse(S) * innovation
```

`P` is modeled state covariance, `Q` process noise, `R` measurement covariance and `H` the position observation matrix. The Kalman gain balances predicted and measurement uncertainty. The code uses a Joseph-form covariance correction for numerical consistency. Numerical consistency does not establish that the model captures real errors.

Recorded fusion has nine states: three-dimensional ENU position, velocity and body accelerometer bias. It uses the recorded AHRS orientation rather than integrating a new attitude estimator. High-rate specific force is rotated, gravity removed, then preintegrated between GNSS updates. This differs from passing a one-second acceleration sample into the planar simulator filter. A stationary gravity-bearing reading must not become vehicle acceleration.

An uncorrected constant acceleration bias gives position error approximately `0.5 * bias * elapsed_time^2`. At 0.01 m/s^2, 30 seconds produces about 4.5 m of position error under this simplified calculation. Attitude error and changing bias can add more. Thus rejecting a good GNSS fix can make protection worse than ordinary fusion.

### 3. Read the checks without inventing a probability

The synthetic ML features are mean C/N0, standard deviation, causal change in mean C/N0, satellite count and residual per degree of freedom. A standardized clean-trained IsolationForest produces an anomaly score; the calibration threshold is its clean 99th percentile. The nominal 1% calibration target is not a promise of 1% false alarms in urban or shifted conditions. Whole-trajectory training seeds 100?107, calibration seeds 200?204 and fresh evaluation seeds 410?414 are separated.

Horizontal NIS uses two dimensions. Its nominal 0.999 chi-square threshold is approximately 13.8155. Revised Shield downweights the first moderate conflict and rejects a second consecutive conflict; NIS at least 100 or an unresolved residual fault rejects immediately. Downweighting inflates measurement covariance through `R_used = R / max(trust, 0.05)`. Trust is an engineering control weight, not a probability that a receiver is honest.

Recovery requires five consistent checks and the existing 25 m discrepancy guard. Growing covariance during an outage must not automatically clear an earlier rejection. This conservative guard can also prevent successful re-anchoring after large drift. Missing IMU produces UNKNOWN, not proof of an attack. Recorded NMEA lacks the synthetic residual and ML features, so those checks are explicitly unavailable.

### 4. Diagnose a bad run step by step

1. Compare GNSS with ordinary fusion first. This isolates whether the motion model helps at all.
2. Compare Shield with ordinary fusion on identical inputs and timestamps. That isolates the protective policy's contribution.
3. Select an error increase and inspect GNSS availability, pre-update NIS, rejection duration and accepted-update age.
4. Check whether missing motion data or large covariance makes the estimate unusable. The 30 s coasting and 50 m modeled-sigma limits are service rules, not accuracy bounds.
5. Inspect recovery. A returning fix can be correct even when a drifting prediction disagrees strongly with it.
6. Keep all errors, including dotted unusable predictions, in full-run metrics. A display flag must not hide a catastrophic result.

For recorded replay, the 120 s prefix supports sensor-only consistency checks. The suffix is the remainder of the same inspected drive; it is not an independent test session. Assumed GNSS sigmas are 3 m horizontal and 5 m vertical. Frame configuration, sensor mounting and process noise remain limitations. The standalone F9P's 131 s gap must remain visible.

### 5. Interpret each graph and metric

Route plots show geometry; error-versus-time plots expose when failures develop. RMSE is `sqrt(mean(horizontal_error^2))`, so severe errors dominate. P95 describes the empirical 95th percentile; it is not a guaranteed bound. Always state whether a result uses available raw fixes or a common full output timeline.

A modeled 95% ellipse uses covariance eigenvectors for orientation and semiaxes `sqrt(5.991 * eigenvalue)`. Check empirical coverage: the fraction of true errors satisfying `error_transpose * inverse(P_horizontal) * error <= 5.991`. Poor coverage means the model is overconfident. An attractive ellipse cannot establish navigation integrity.

FPR is `FP/(FP+TN)` and recall is `TP/(TP+FN)`. Here the positive labels include navigation faults, signal-quality faults and dropout, not just malicious spoofing. UNKNOWN with actual navigation-anomaly evidence can count positive; missing information alone does not. RECOVERING is excluded consistently. Event misses and fault-epoch recall answer different questions.

The fresh 90-run comparison reduces mean run RMSE from 15.683 m to 14.915 m and FPR from 27.9% to 22.6%, while recall falls from 74.0% to 45.2%. Even with GNSS-present epochs only, recall falls from 70.9% to 42.9%. This trade-off must accompany any claim of improvement. Independent units are paired seeded trajectories, not all correlated seconds.

### 6. Understand what Signal lab actually computes

Digital I/Q is `x[n] = I[n] + j*Q[n]`. Mean power is `mean(abs(x)^2)`; the fourth-moment ratio is `mean(abs(x)^4) / mean(abs(x)^2)^2`. Welch PSD shows how sample power is distributed across baseband frequency. Code acquisition mixes candidate Doppler offsets and correlates with a local C/A code using FFTs.

The built-in seed-42 fixture uses PRN 1, 4.092 MHz sampling, 1000 Hz carrier offset and a 129-chip shift. Although the default input is 20 ms, the bounded acquisition diagnostic coherently searches only one millisecond. Default Doppler bins span -6000 to +6000 Hz in 500 Hz steps. Peak-to-second ratio excludes a guard around the winning peak. These are diagnostics, not proof of authentic reception. Neither fixture nor TEXBAT processing produces the navigation tracks.

### 7. Reproduce and defend the results

Run `scripts/check.py` for required verification and `scripts/report.py` to refresh measured summaries. Full synthetic evaluation is distinct from the smoke suite, which overwrites the synthetic comparison artifacts. Keep original recordings, hashes and provenance intact. Optional upstream checkouts and report-authoring packages are not startup dependencies.

To rebuild the elective deliverables, use the project environment for `scripts/build_elective_content.py`, then an authoring Python environment with Playwright and pypdf for `scripts/export_elective_reports.py`. Browser export uses Chromium. Review the output visually after changes. This explicit authoring path is separate from normal start/check/report commands.

For an oral explanation, be ready to answer: why can coherent deception pass residual checks; why can rejection increase error; what evidence is absent in recorded replay; why is the same-drive suffix not independent; and why does lower false-alarm rate not establish stronger attack detection? The honest answer connects the equations, inputs and negative results rather than presenting a single headline score.
