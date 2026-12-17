# Satellite Shield: implementation plan

Original plan prepared 18 November 2026. See the [lab guide](SATELLITE_SHIELD_GUIDE.md) for implemented features and remaining differences from this plan.

## 1. Final project

Build a software laboratory in which ground transmitters generate messages and complex baseband signals, a modeled space channel mixes and impairs those signals, and a virtual satellite receives, verifies and conditionally executes commands.

Three capabilities are in scope:

1. **Secure satellite receiver:** actual decoding, cryptographic integrity/authentication, replay protection, command permissions and spacecraft-state checks.
2. **Flood-resilient verification:** bounded receiver resources and an experimental uncertainty-aware admission/scheduling policy, measured against strong conventional controls.
3. **Interference-resistant link:** keyed frequency hopping, implemented in the waveform/channel path with timing and reacquisition behavior, measured against a fixed-frequency link.

The experiment is the communication and verification process itself. Interface plots expose its outputs; prerecorded decisions or visual motion do not substitute for receiver computation.

Use **Satellite Shield** as the provisional experiment name. Retain the existing GNSS application and raw evidence. The new uplink subsystem has its own modules, configurations, artifacts and results; the old navigation detector is not a satellite command receiver.

## 2. Research foundation and claim

The [research review](SATELLITE_UPLINK_RESEARCH.md) and its [evidence ledger](../reports/research/satellite-uplink-2026-11-18/EVIDENCE.md) are the supporting record.

| Foundation | Planned use | Claim boundary |
| --- | --- | --- |
| CCSDS SDLS and NASA command-safety guidance | Security associations, integrity/authentication, replay state and command interlocks | Simplified framing is CCSDS-informed; no compliance claim without implementing and checking the full required procedures |
| Secure Task Offloading and Resource Allocation, 2026 | Adapt authentication/admission/resource coupling to command verification under receiver overload | Source architecture authenticates at a HAPS; ours is a new simulation adaptation, not an exact reproduction |
| P-MDTA, 2025/2026 | Investigate normalized physical residuals and temporal consistency | Full method was not accessible; exact reproduction requires obtaining it. A simpler clearly documented method can be implemented independently |
| Physical-layer and spectrum-security literature | Hopping and channel-quality evidence, with explicit acquisition/recovery assumptions | No universal anti-jam or physical-identity guarantee |
| SATversary and related counterevidence | Include mimicry, poor channel conditions and false rejection | Physical-layer evidence never replaces mandatory cryptographic execution checks |

Primary research question:

> Can uncertainty-aware verification scheduling and a protected frequency-agile link improve delivery of legitimate satellite commands during forged-message floods and interference, without unacceptable false rejection, latency or processing cost?

Treat the scheduler and hopping as separate experimental factors. A complete system result alone cannot identify which component helped. No world-first or measured improvement claim is made before evaluation.

## 3. Concrete simulation boundary

- One virtual satellite command receiver, initially one authorized ground station, later a second authorized station with separate credentials and permissions.
- Multiple unauthorized sources; configurable legitimate traffic, forged frames, captured-frame replay and interference.
- A reproducible synthetic LEO pass with documented station locations, propagation delay, power and relative motion. Start with an analytic model; public orbital elements are optional later inputs.
- Actual message bytes, authenticated frames and generated complex I/Q samples for short waveform experiments.
- A causal receiver estimating timing/carrier and decoding from the mixed received samples.
- A discrete-event simulator for longer or higher-load experiments, calibrated against waveform results and measured processing costs. Mark these as coupled model results, not continuous waveform decoding.
- A small spacecraft state machine: operating mode, payload power, telemetry selection and a simulated configuration setting. This is sufficient to demonstrate safe command execution without inventing a full spacecraft dynamics simulator.
- All experiment execution local and offline. No physical RF transmitter is required.

Initial channel assumptions: additive noise, delay, Doppler, oscillator error, power variation and overlapping transmissions. Document whether fading, sampling offsets or receiver clipping are included. A linear channel cannot establish resistance to RF front-end saturation.

Runtime may know configured station geometry, approved keys, its own clock/navigation model and receiver estimates. Generator source identities, exact injected impairments and attacker/legitimate labels belong to the evaluator. Unknown or noisy evidence is not automatically malicious.

## 4. Receiver architecture

```mermaid
flowchart TD
    A[Authorized and unauthorized transmitters] --> B[Frame construction and baseband modulation]
    B --> C[Space channel: delay, Doppler, noise, collisions and interference]
    C --> D[Channel selection / dehopping and acquisition]
    D --> E[Timing and carrier estimation / demodulation / decoding]
    E --> F[Bounded parsing and structural checks]
    F --> G[Admission and verification scheduler]
    G --> H[Cryptographic authentication and freshness]
    H --> I[Identity permissions and mission-state interlocks]
    I --> J[Execute permitted command and acknowledge]
    D --> L[Bounded runtime audit]
    G --> L
    H --> L
    I --> L
    J --> L
    T[Evaluator-only labels and injected truth] --> K[Metrics and paired comparisons]
    L --> K
```

An accepted waveform, decoded frame, authenticated message and executed command are distinct events. Reports must retain that distinction.

### Security and state

- Use a vetted authenticated-encryption implementation, with AES-GCM as the initial design choice subject to dependency/version review during implementation. Do not implement cryptographic primitives ourselves.
- Authenticate relevant addressing, protocol/session fields, sequence number and payload. A claimed sender/key ID selects a candidate context; it does not prove identity.
- Define a bounded binary frame format: version, destination, security-association/session identifier, sequence, length, encrypted command payload and authentication tag. A channel CRC may be included but cannot replace the tag.
- Scope keys per sender/session/direction. Define nonce construction, uniqueness and restart behavior before writing encryption code. Never silently reset a counter under an unchanged encryption key.
- Use a documented bounded anti-replay window. Preliminary rejection checks must not mutate authenticated state. Commit replay state only after successful verification; define consumption semantics for authenticated but unauthorized commands so retries cannot execute them repeatedly.
- Deduplicate command execution and bind authenticated acknowledgments to command/session identifiers. ACK loss, retransmission and duplicate receipt must not create duplicate state changes.
- Define authenticated key/session transition and receiver restart recovery. A demonstration reset must create a fresh session or restore valid persisted state; it must not reopen stale traffic.
- Enforce opcode permissions, argument bounds and state prerequisites. Use safe virtual commands such as PING, REQUEST_STATUS, SET_TELEMETRY_RATE and SET_PAYLOAD_POWER. Illustrate a two-step privileged configuration change if useful; all effects remain simulated.

## 5. Flood-resilient verification design

First implement a competent bounded conventional receiver. Limit frame size, acquisition search work, queues, verification work and diagnostic storage. There must be explicit reasons for drop, timeout and deferred work; the logging path itself must survive load.

Then add the experimental scheduler:

- Inputs: receiver-estimated carrier/physical residuals with uncertainty, measurement availability, recent consistency history, queue occupancy, waiting time and remaining processing budget.
- Actions: VERIFY, DEFER or DROP. These control resource use; they do not establish sender authenticity.
- Compare a simple fixed-threshold physical gate with an uncertainty-normalized temporal score. Begin with a lightweight accumulator/EWMA; introduce a particle filter only if the full source method and measured benefit justify it.
- Reserve a configurable share of verification effort for uncertain observations, and expire deferred frames. Test whether this prevents benign-model-error lockout; do not promise service under arbitrary load.
- Before authentication, use bounded resources for untrusted work. After authentication, enforce station quotas and fair service using verified identities.
- Copied IDs, security-association spoofing and physically similar signals are required adversarial cases. Per-claimed-ID limits alone are not a solution.
- Track legitimate starvation and recovery, not only the fraction of rejected attack frames.

Account for acquisition, feature extraction, scheduling, cryptography, parsing and logging in total cost. If the scheduler costs more than authenticating the frames directly, retain that result and simplify the candidate. Synthetic signal parameters must not make source classification trivially separable.

## 6. Interference-resistant link design

Use **keyed frequency hopping** as the committed first technique. Direct-sequence spreading is a possible later comparison, not a requirement to complete this build.

- Start with a fixed-frequency BPSK reference link. Define sample rate, symbol rate, pulse shaping, preamble, frame size and receiver search bounds through a small CPU feasibility experiment, then freeze the baseline configuration.
- Add a finite channel set and keyed deterministic hopping schedule derived from session context and time/slot state. Use separate key material/domain separation for hopping and message authentication.
- Apply channel selection and interfering energy in the received-signal model. In waveform mode, represent frequency placement/mixing/filtering in the samples or a documented equivalent channelized model; do not simply grant a packet success because its hop number differs from an attack label.
- State the synchronization/bootstrap assumptions. Begin with provisioned session and approximate slot synchronization; add bounded clock drift, missed slots and guarded reacquisition.
- Hopping state and key/session changes must remain consistent between ends. Loss of synchronization must produce observable service loss and bounded recovery attempts, never bypass authentication.
- Evaluate narrowband fixed interference, partial-band interference and broadband interference. Include a bounded reactive/observing interferer model if feasible; distinguish it from an interferer that already knows the secret schedule.
- Match legitimate transmit power, offered traffic, coding and deadlines across comparisons. Report total occupied/hopping bandwidth and channel resources explicitly; hopping uses additional spectral opportunity and must not be presented as free gain.
- Separate fixed-total-power and fixed-power-spectral-density interferer sweeps where relevant. State jammer power, occupied bandwidth, duty cycle and response assumptions.
- Show severe interference causing failure. Frequency hopping does not ensure reception when all usable channels are overwhelmed or the front end saturates.

Do not add mission-adaptive spectrum selection initially; it introduces sensing cost, coordination and extra causal questions. Finish the keyed-hopping comparison first.

## 7. Implementation phases and exit gates

| Phase | Work and concrete deliverable | Exit gate |
| --- | --- | --- |
| 0. Freeze experiment design | Preserve existing project evidence; define threats, commands, frame contract, clock/session state, costs and metric denominators. Run baseline verification before runtime changes | Written configuration and security invariants; current system status recorded |
| 1. Secure command path | Ground-side frame generation → bounded receiver → real authentication/replay checks → permitted virtual state change → bound ACK | Valid command executes once; tamper, wrong key, replay, forbidden action and invalid parameters do not execute |
| 2. Actual signal chain | BPSK generation, mixed I/Q channel, acquisition/carrier estimation, decode and frame handoff; fixed-frequency receiver | Known clean fixtures decode; impairment curves and collisions arise from received samples; labels cannot influence runtime |
| 3. Conventional flood baseline | Finite buffers, explicit service times, bounded processing/logging, authenticated quotas; event model calibrated from phase 2 | Saturation is measurable and memory remains bounded; all losses have attributable stages |
| 4. Research admission policy | Lightweight uncertainty-aware temporal evidence and queue-aware verification; fixed-threshold and conventional controls | Paired development comparisons include benign drift, copied IDs, model mismatch and total cost; candidate configuration frozen |
| 5. Hopping and recovery | Keyed hopping, channelized interference, drift/missed-slot handling and authenticated recovery | Repeated seeded runs match; narrowband/partial-band/broadband and synchronization failures are visible; fair fixed-link comparison available |
| 6. Integrated evaluation | Factorial scheduler × hopping comparison, held-out runs, ablations, confidence intervals and limitation analysis | Results reproducible with no hidden failures or availability/security conflation; hypotheses accepted, narrowed or rejected by evidence |
| 7. Technical presentation and packaging | Interactive communications test bench, one launcher path, saved configs/exports and a short presenter guide | Fresh offline launch can generate a new transmission and process it live; exported results match the displayed experiment |

Use the first complete secure command path as an early checkpoint. Complete phases 1–3 before judging whether an additional model is necessary. A dependency or source-access problem should not prevent the baseline receiver from working.

## 8. Controlled comparisons

| ID | Receiver protection | Physical link | Purpose |
| --- | --- | --- | --- |
| B0 | Format/CRC only; deliberately insecure control | Fixed | Demonstrate why decoding/CRC is not authentication; isolated from trusted state |
| B1 | Authentication, replay, authorization/interlocks, bounded FIFO | Fixed | Secure baseline |
| B2 | B1 plus conventional load limiting/scheduling | Fixed | Strong flood-control baseline |
| B3 | Same execution checks, candidate admission/scheduling | Fixed | Isolate scheduler contribution |
| B4 | Same conventional scheduling as B2 | Hopping | Isolate hopping contribution |
| B5 | Same candidate scheduling as B3 | Hopping | Integrated system |

Use an independent virtual spacecraft state for each experimental receiver; the insecure control must not contaminate a secure run. B1–B5 share the same final authentication/freshness/authorization requirements.

The main factorial comparison is B2/B3/B4/B5. Run it on shared traffic, source/channel realizations and compatible resource assumptions. Add physical-score and temporal-history ablations. Do not infer secure identity merely from an improved classifier accuracy or an increased dropped-frame count.

## 9. Scenario suite and metrics

Mandatory families:

1. Clean authorized traffic and benign noisy/offset channels.
2. Wrong key, copied authorized identity, tampering and replay.
3. Validly authenticated forbidden command and incorrect state prerequisites.
4. Well-formed invalid-tag floods, burst floods and authorized overactive traffic.
5. Simultaneous waveform collisions and physically similar/mimicking unauthorized sources.
6. Fixed narrowband, partial-band and broadband interference; combined interference plus message flood.
7. Clock drift, link loss, missed hop slots, reacquisition, restart and session/key change.

Primary outcomes:

- Legitimate commands executed before a predeclared deadline, divided by all legitimate commands generated.
- Unauthorized or unsafe executions, and duplicate execution count.
- End-to-end command latency and recovery time; report latency alongside drops, not successful frames alone.
- Conditional false rejection among legitimate successfully decoded frames, plus overall legitimate loss.
- Decoding/frame error rates, queue overflow, admission rejection, authentication/replay/authorization failures and expiry as separate counts.
- Useful authenticated command goodput, bounded memory/queue occupancy and total processing effort.
- Interference tolerance curves under declared J/S, bandwidth and timing assumptions.

Report physical acquisition state, communication-service state and message verdict separately. Appropriate outcomes include ACQUIRING, LINK_DEGRADED or LINK_UNAVAILABLE; AUTH_FAILED, REPLAY_REJECTED or COMMAND_BLOCKED; and COMMAND_EXECUTED. A failed decode is not proof of a malicious transmitter.

Separate development and held-out seeds, pass geometries and impairment/load settings. Use independent runs as statistical units and paired comparisons where possible. Start with smoke runs to validate mechanics, then size the evaluation from measured variability and practical effect targets. Freeze thresholds, deadlines and acceptable benign degradation before held-out evaluation.

Performance claims require observed gains with uncertainty against the appropriate baseline. Zero unsafe executions in the test suite is required for the demonstration, but is not a general cryptographic proof. Any processing-energy estimate must be a declared proxy unless physical energy was measured.

## 10. Software structure and dependencies

Proposed structure, implemented incrementally:

```text
src/gnss_shield/uplink/
    contracts.py     frame/config/runtime/evaluator separation
    security.py      AEAD integration, session/replay state
    commands.py      verified permissions and virtual spacecraft
    waveform.py      modulation, acquisition and decoding
    channel.py       delay/Doppler/noise/interference composition
    hopping.py       schedule, synchronization and recovery
    admission.py     conventional/candidate scheduling
    experiment.py    deterministic orchestration and event model
    evaluate.py      scoring and paired comparisons
    app.py           technical test-bench view
configs/uplink/      frozen baseline, scenario and evaluation settings
tests/uplink/        security, signal, resource and integration checks
artifacts/uplink/    generated runs, traces and manifests
reports/uplink/      measured summaries and comparison figures
```

Add CLI commands under a new `uplink` group; document exact syntax when implemented. Reuse installed NumPy/SciPy, YAML, plotting and Streamlit where suitable. Add one reviewed cryptographic dependency and update the pinned lock/setup checks. No research adapter, STK installation, external dataset or GPU is required for the first complete version. Streamlit/Plotly is the first technical interface; a separate frontend is not a prerequisite.

Run artifacts contain configuration and seed, input/content hashes, implementation identity, stage logs, costs, metrics and separate evaluator truth. Do not export secret keys into ordinary logs or manifests. Use reproducible explicitly marked demonstration credentials/configuration; this is not flight key provisioning.

## 11. Interface and final deliverables

The main technical screen provides:

- A transmitter/command composer and explicitly labeled experimental traffic/interference controls.
- Received waveform, spectrum and preamble/correlation/carrier diagnostics.
- Decoded frame fields with secret material excluded.
- Per-stage verification outcomes and reasons.
- Verification queue, load, drop counters and legitimate command deadline status.
- Hop/channel and synchronization state, plus link degradation/recovery.
- Actual virtual spacecraft state before/after execution.
- Baseline/candidate comparison and run/config exports.

Controls launch real experiments or feed the current simulated receiver. Scrubbing is permitted for inspecting an already completed run, but is not the simulation mechanism. Any live plots are refreshed from the runtime trace, not scripted scenario labels.

Deliver a functioning offline experiment, baseline/candidate scenario suite, reproducible reports, source/assumption notes, a technical walkthrough and optional recorded demonstration. Results must distinguish sample-level, calibrated event-model and any external evidence.

## 12. Verification, effort and scope controls

Extend `scripts/check.py` with relevant uplink checks and a network-blocked clean command/attack/hopping workflow. Include security invariants, label-independence, nonce/restart/replay handling, ACK/idempotency, safe command state transitions, waveform decode fixtures, bounded flood resources and hop drift/recovery. Run the existing GNSS checks as regression protection.

Extend `scripts/report.py` to produce uplink summaries from measured artifacts without overwriting historical GNSS evidence. Preserve dated baseline results before commands that regenerate reports. Keep README, SYSTEM_GUIDE, BUILD_SCOPE and CHANGELOG factual about implemented functionality at every stage.

Indicative effort is several focused development weeks; the signal chain and synchronized hopping are the main uncertainty. After phases 1–2, use measured runtime and integration complexity to estimate the remaining work. Do not trade away crypto correctness or comparator fairness to fit an arbitrary schedule. Defer deep RF fingerprint models, hardware PUFs, full spacecraft dynamics and a complete flight-protocol stack.

This planning revision added documentation only. Local links and document consistency are checked; runtime verification and measured reports are not refreshed until implementation begins.
