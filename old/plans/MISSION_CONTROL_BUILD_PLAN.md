# GNSS Shield Mission Control: build plan

Status: superseded as the next-project recommendation by the user's revised satellite-uplink verification goal. Retained as historical planning; no new UI or policy is implemented by this document. See [satellite uplink research and proposed project](SATELLITE_UPLINK_RESEARCH.md).

## Outcome

Build a local, interactive navigation simulation that an examiner can understand in one minute and explore during questions. A moving vehicle follows a route; satellite-derived positioning becomes unreliable; ordinary fusion and Shield respond differently; the screen explains each response and shows its consequences.

The first release succeeds by making the existing experiment understandable and presentable. A candidate policy is a later, independently evaluated addition. A successful presentation does not depend on proving that candidate better.

This plan translates `GNSS_Shield_Next_Iteration.md` into work against the current repository. It preserves the simplified runtime described in `BUILD_SCOPE.md`.

## What we can reuse

| Existing component | Reuse | Remaining work |
| --- | --- | --- |
| `sim.py`, `nav.py`, `detect.py` | Seeded observations, positioning, inertial prediction and protection | Export consistent presentation data; preserve existing policy behavior |
| `evaluate.py` | Identical-input method comparisons, tracks, covariance, logs, metrics, NPZ/Parquet exports | Add a versioned playback adapter and candidate comparison |
| `fusion.py`, `recorded.py` | Real GNSS/IMU replay, separate reference evaluation, original failures | Export the same playback format, with timestamps and absent features explicit |
| `app.py` | Working Streamlit research dashboard and simulation playback | Keep available as the research/debugging view |
| `scripts/check.py`, `scripts/report.py` | Required verification and measured reports | Extend when new runtime features exist |
| Existing data and provenance | Recorded session, source hashes and historical results | Freeze baseline copies before regenerating reports |

Important naming issue: `EvidencePolicy` already implements a confirmation revision, and reports already use “confirmation-v2”. The new candidate must have an unambiguous internal ID such as `failsafe_candidate_v1`. Display methods as **Legacy Shield**, **Current Shield**, and **Candidate Shield**, with their exact IDs/configuration in Details. Do not silently replace the current method or relabel its results as the new candidate.

## Presentation design

Use a dark, restrained Mission Control screen with colored routes and a collapsible control sidebar, consistent with the existing interface preference.

```text
GNSS SHIELD        Synthetic simulation · seed 42        Replay time
------------------------------------------------------------------
Scenario / Run  |                           | Navigation state
Demo / Explore |     ROUTE SIMULATION      | Current action + reason
               |     moving vehicle       | Measurement evidence
Method toggles |     uncertainty ellipse  | GNSS / IMU availability
               |     comparison trails    | Age of accepted update
------------------------------------------------------------------
Play / Pause    Reset    Speed    Previous / Next event    Timeline
------------------------------------------------------------------
Position error / uncertainty over time     End-of-run comparison
```

The center is the focus. Show a clear vehicle marker, route trails, a scale in metres and restrained motion. Default to three visible estimates: GNSS, ordinary fusion and Current Shield. Reference truth is an explicitly labelled evaluator overlay. Legacy and candidate comparisons are selectable; provide an all-method comparison view without making five overlapping trails the default.

Offer two modes:

- **Guided demo:** a deterministic sequence with short captions, event jumps and a final comparison. No parameter editing during playback.
- **Explore:** select a scenario, seed and limited fault/sensor settings, run it, then inspect the saved result. Changing parameters creates a new experiment; scrubbing never reruns the filter.

Use an offline local-coordinate route scene first. A schematic environment must be labelled illustrative; building shapes must not imply an implemented ray-tracing or propagation model. Keep a full-route overview beside any vehicle-following camera so severe divergence remains visible. Error charts must retain their complete range, with any zoom clearly indicated.

Geographic maps and 3D buildings are optional polish. Scientific replay must remain usable without tiles or internet access.

## Technology decision

Recommended target: a small dedicated React/TypeScript presentation frontend, using saved Python outputs, while retaining Streamlit for research. This gives the presentation a smooth playback clock, consistent layout and guided sequences without moving navigation mathematics into the browser.

Start the route scene with local ENU coordinates rendered in SVG or canvas, plus synchronized charts. Add MapLibre only if geographic context materially improves the recorded scene. Select and verify exact frontend package versions and licences during implementation; the next-iteration document's libraries are proposals, not newly validated dependencies.

Build frontend assets once and serve them locally. The delivered demo should not require a frontend development server, a Node installation, an API key or a network connection. Extend the launcher with a documented presentation option while preserving the working Streamlit start path. Confirm the exact launcher interface during implementation.

If the frontend toolchain delays the first working scene, implement that scene in Streamlit/Plotly against the same playback contract. Do not create a second scientific implementation.

## Implementation milestones

### 1. Preserve and verify the baseline

- Save existing comparison outputs, configurations, model hash, code identity and source hashes in a dated, immutable baseline directory before commands that overwrite reports.
- Run the required check and report workflow, retaining its results separately from the historical evidence.
- Reproduce one synthetic recovery scene and the recorded alternate-F9P scene. Include M8T or standalone F9P as a visible severe-failure comparison.
- Record whether any expected artifact or recording is missing. Do not download data automatically at startup.

Exit: reproducible baseline evidence and an inventory of the exact files the demo will consume. Preserve historical metrics even if current reproduction differs.

### 2. Create one playback contract

Add a Python export module, provisionally `src/gnss_shield/playback.py`, with a thin CLI command and validation. JSON is the browser format; existing Parquet/NPZ files remain useful scientific artifacts.

Each scene bundle contains:

- **Manifest:** schema version, synthetic/recorded/hybrid category, input hashes, seed where applicable, configuration/model hashes, policy IDs, coordinate origin/frame, units and time convention.
- **Runtime epochs:** relative time, optional UTC time, per-method position and covariance, measurement availability, action, evidence/reason code, feature-availability mask, accepted-update age and service status.
- **Evaluator sidecar:** aligned reference positions, synthetic fault annotations, per-method errors, event annotations and scored metrics. Never pass this file to a runtime policy.
- **Metrics metadata:** full versus suffix window, denominators, missing/alignment counts and raw-fix versus held-position semantics.

Represent absent values as null with a reason, never zero or invented evidence. Export raw GNSS availability separately from held GNSS positions. Do not interpolate across measurement outages or unavailable service to create apparently valid fixes. Rendering may interpolate a vehicle between valid adjacent samples; evidence and policy state always refer to actual epoch timestamps.

Exit: one synthetic and one recorded bundle validate, and their exported positions, decisions and metrics match the Python source artifacts.

### 3. Ship the presentable simulation MVP

Build the Mission Control screen, single replay clock, play/pause/reset/speed/scrub controls, event navigation, method visibility, evidence inspector and evaluator toggle. Pause playback during inspection and preserve the selected timestamp.

Initial scene collection:

| Scene | Teaching purpose |
| --- | --- |
| Clean reception | Explain route, sensors and ordinary fusion |
| Urban multipath | Show that disagreement can be benign |
| Gradual synthetic displacement | Show slowly developing error and detection limitations |
| GNSS dropout and recovery | Show finite coasting, drift and recovery |
| Recorded UrbanNav replay | Show actual sensor evidence and original protection failures |

Use existing scenario generators where possible. Verify which existing family represents each teaching case before adding a new scenario. Label coherent synthetic displacement as such; defer a new generator if needed until the core demo works.

Show unavailable channels explicitly. A recorded scene carries “Nominal recording; no confirmed spoofing labels.” Fault recall and clean false-positive rate are unavailable there, because confirmed attack/fault labels do not exist.

Exit: a fresh local launch can play a complete synthetic scene and recorded scene offline, and a viewer can identify the selected method, decision, evidence and error window without opening documentation.

### 4. Add the fail-safe candidate

Implement a separate candidate module, provisionally `src/gnss_shield/trust_policy.py`. Share it across synthetic and recorded adapters where their evidence supports the same rule. Keep different sensor/filter models explicit.

Separate three outputs:

1. Evidence: what measurements disagree, what is missing and which threshold was crossed.
2. Action: accept, bounded downweighting, reject/predict or guarded reacquisition.
3. Service: usable, degraded or unavailable, with reason and modeled uncertainty.

Expose ACCEPT, DOWNWEIGHT, COAST, UNAVAILABLE and RECOVERING as presentation states derived from those outputs. A recovery state must not automatically imply a usable position.

Reuse the existing confirmation and coasting behavior as the starting baseline, rather than claiming it is new. Make coast age, uncertainty limits, persistence and recovery guards explicit configuration. Address initialization without a fix, missing IMU, irregular timestamps, short/long outages, sustained rejection and repeated recovery failures. Age since any measurement update and age since a qualifying trusted update may differ; define both rather than resetting confidence after every weak update.

Continue recording internal predictions while service is unavailable. Hide the confident vehicle marker for that method and draw the retained prediction with a distinct style. Retain all predictions in full-timeline error metrics.

Develop and freeze candidate configuration on development scenarios before held-out evaluation. Do not use evaluator truth to select runtime actions or tune on the held-out results.

Exit: every transition has a causal explanation; current/legacy outputs remain reproducible; missing data cannot become fabricated confidence.

### 5. Evaluate the candidate fairly

Run all policies on identical observations. Existing seeds 410–414 are regression/development evidence after inspection, not new held-out validation. Reserve new trajectory seeds and stress settings before tuning. A suffix of the existing UrbanNav drive is still the same development session; independent recorded validation requires another session.

Report together:

- Full-timeline RMSE, P95 and maximum error, including unavailable predictions.
- Usable-output fraction and unavailable duration, with time-weighted availability for irregular replay.
- Error while declared usable, plus time above a predeclared application error threshold while declared usable. State the threshold as an experimental criterion, not a certified bound.
- Empirical modeled-95% ellipse coverage, including explicit finite/alignment denominators.
- Synthetic fault recall, clean false positives, clean measurement rejection, missed events and detection/recovery latency. These are different quantities.
- Per-family outcomes and paired run-level differences; avoid treating correlated epochs as independent trials.

Define “materially worse” margins before the held-out run. Availability loss cannot alone establish an accuracy improvement. Preserve failed families and negative comparisons. With no independent new recording, limit the real-data conclusion to development replay behavior.

Exit: an honest comparison table supports either an improvement claim with its trade-offs or a clear explanation of candidate failure.

### 6. Package the demonstration

Provide a deterministic 60–75 second guided sequence: clean route, synthetic fault, response comparison, coasting/unavailable behavior, recorded limitations and final measured results. Show candidate numbers only after evaluation.

Deliver local compiled assets, frozen scene bundles, a launcher option, a short presenter guide, metric CSVs and a screen recording. Video capture tooling stays optional. Keep all necessary visuals local and retain attribution for any permitted map assets.

Exit: the demo works from a fresh launch with networking disabled; the presenter can recover from pause/scrub/reset; a recorded walkthrough and static evidence backup are available.

## Verification and documentation

When implementation begins, extend `scripts/check.py` with meaningful checks for contract validity, evaluator separation, input/output matching, candidate transitions, offline playback and preservation of baseline methods. Check that changing evaluator labels cannot change runtime decisions. Verify missing data, long outages and recorded feature masks. Avoid testing arbitrary visual details that do not protect behavior.

Use browser visual inspection at the intended presentation resolution: text contrast, state legibility, chart synchronization, route divergence, unavailable markers and responsive layout. Functional tests alone do not establish presentation quality.

Run `scripts/check.py` and refresh measured reports through `scripts/report.py` after runtime changes. If report generation needs candidate support, add it explicitly rather than hand-editing generated results. Keep README, SYSTEM_GUIDE, BUILD_SCOPE and CHANGELOG aligned with what actually runs.

This planning change was checked against the current source and documentation. It does not rerun simulations, refresh measured reports or establish current runtime verification.

## Effort and scope controls

Indicative focused engineering effort, subject to baseline/toolchain findings: baseline and export 1–2 days; presentation MVP 2–4 days; candidate and evaluation 2–4 days; packaging and visual QA 1–2 days. These are planning ranges, not delivery promises. The first presentable milestone is the MVP; policy work must not block it.

Defer additional simulator adapters, new datasets, optional sensing, receiver development, larger ML models and cinematic 3D until the MVP is reliable. Aceinna is optional later work because the current synthetic generator already supplies the first demonstration. No RF hardware is needed.

Recommended next action: freeze baseline evidence and export the recovery/seed-42 scene plus an actual recorded scene, then build the synchronized presentation around those files.
