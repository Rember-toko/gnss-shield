# Satellite uplink verification: research and proposed project

Research date: 18 November 2026. Status: research/recommendation, not implemented functionality.

Subsequent scope decision: the user selected the secure receiver, flood-resilient verification and interference-resistant link together. The [implementation plan](SATELLITE_SHIELD_BUILD_PLAN.md) commits all three; references to optional hopping below describe the earlier research recommendation, not the selected implementation scope.

This is the user's revised direction: simulated terrestrial transmitters send actual generated messages and baseband waveforms through a modeled channel to a virtual satellite receiver. The receiver verifies them through multiple layers and measures what happens under spoofing, replay, flooding and interference. This replaces the earlier Mission Control presentation proposal as the next-project recommendation. The existing GNSS application remains intact.

## Recommendation

Build **Satellite Shield: Layered Telecommand Verification Under Spoofing and Flooding**.

Use a standards-informed cryptographic command receiver as the baseline. Investigate an additional uncertainty-aware, resource-budgeted admission policy using receiver-observed signal consistency and queue state. Every executed command must still pass cryptographic verification, freshness, authorization and mission-state checks. Evaluate whether the additional policy preserves legitimate command delivery under overload without creating excessive false rejection.

An optional second experiment adds keyed channel hopping or spreading to study interference resilience. Authentication and anti-jamming answer different questions; neither should be represented as solving the other.

This is a defensible college project and a plausible extension/reproduction study. The review does not establish a globally novel algorithm, and combining published layers is not by itself evidence of novelty.

## 1. What the satellite is protecting

Choose a satellite's **telemetry, tracking and command (TT&C) uplink**, specifically command reception. A regenerative/onboard command receiver can decode and authorize incoming commands. Do not generalize that behavior to every communications payload: a transparent relay and its endpoints have different security boundaries.

Radio energy within the receive antenna pattern and passband can reach the receiver whether the sender is authorized or not. The receiver may fail to acquire it, fail to decode it, reject its frame, reject its authentication, or refuse its command. These are separate outcomes. A rejected message can still have consumed spectrum, receiver time and processing capacity. CCSDS explicitly excludes RF jamming and unwanted-signal processor denial of service from the protection offered by SDLS itself [S2, section 3.1.2.2].

Use precise terms in the project:

- **Impersonation/spoofing:** a transmitter or message claims an authorized identity.
- **Replay:** an earlier valid transmission is resent outside the permitted freshness semantics.
- **Flooding:** enough traffic arrives to exhaust queues, verification capacity or service bandwidth.
- **Jamming/interference:** overlapping waveform energy reduces acquisition or decoding performance.
- **Unsafe authenticated command:** the sender passes authentication but lacks permission, or the requested action is unsafe in the current mission state.

Unknown is not a synonym for malicious. An invalid tag establishes failure of authentication, not the sender's intent; a damaged legitimate transmission may also fail verification.

## 2. Publicly documented real-world defense families

There is no public inventory of every satellite's protections. Some implementation details are proprietary or classified, and missions differ. The following is a supported taxonomy, with deployment, standards and proposals kept distinct.

| Layer / family | What it checks or protects | Evidence and maturity | Important limit |
| --- | --- | --- | --- |
| Receive antenna pattern, filtering and channel selection | Which directions and frequencies contribute strongly at the receiver | Deployed protected SATCOM includes beamforming and onboard nulling; AEHF is a documented example [S8, S9] | Not sender authentication; strong/in-beam interference can remain |
| Acquisition, synchronization and channel coding | Whether a waveform can be acquired and decoded under noise/impairment | CCSDS separates synchronization/coding from SDLS [S1, S2]; ESA lists resynchronization as a mitigation [S5] | Valid modulation, preamble or CRC is not proof of authorized origin |
| DSSS / frequency hopping / transmission security | Make interception or narrowband interference less effective through spreading or frequency agility | CCSDS guidance and ESA mitigation catalogue [S2, S3, S5] | Requires appropriate receiver bandwidth, synchronization and often protected keys; not unlimited resistance to broadband interference |
| MAC or authenticated encryption | Verify message integrity and possession of the required secret | SDLS standard; NASA command-stack protection guidance; documented Sentinel authentication implementation [S1, S3, S4] | Encryption alone is not a substitute for explicit integrity/authentication; a stolen key changes the threat model |
| Anti-replay state | Reject previously used or out-of-window authenticated messages | SDLS sequence-number procedures; Sentinel logical authentication counters [S1 section 4.2.4.4, S3 annex A1] | Counter persistence, reset, rollover, packet loss and recovery must be designed |
| Key/security-association lifecycle | Bind traffic to a configured security context; provision, activate, renew and revoke keys | SDLS/extended-procedure interfaces, NASA CryptoLib and Sentinel master/session hierarchy and OTAR [S1, S3, S6] | A claimed key ID is not a proven identity; insecure key recovery can defeat the system |
| Command authorization | Restrict an authenticated sender to permitted functions | ESA lists access control, authorization and critical-command authentication [S5] | Authentication alone does not establish command permission |
| Mission-state and safety interlocks | Enforce correct mode, parameters, prerequisite state and command ordering | NASA hazardous-command guidance [S7] | Must use actual modeled state, not merely the opcode or a detector score |
| Overload containment | Bound input handling, processing, storage and downstream access; detect flooding | ESA lists overloading/flooding detection and partitioning [S5]; SDLS identifies availability as a separate problem [S2] | Specific queue/token-budget design below is our proposal, not a claimed universal flight implementation |
| Monitoring, autonomy and secured recovery | Observe unexplained interference and verification failures; retain bounded autonomous operation | NASA interference guidance and backup-command protection; ESA monitoring/autonomy/secure recovery [S4, S5] | A recovery path must not silently bypass authentication |
| Platform/ground protection | Protect keys, boot, software integrity and internal trust boundaries | NASA command generation protection; ESA key isolation, code signing and partitioning [S4, S5] | A link-authenticated frame does not secure an already compromised onboard component |
| Physical-layer authentication (PLA) | Compare channel/hardware features with expected behavior | Research includes Doppler, received power, CSI and RF fingerprints [S10–S14] | Statistical evidence, often direction-specific; not cryptographic proof and not universally deployed |

Concrete operational evidence matters. CCSDS 350.0-G-3 annex A1 describes Sentinel telecommand authentication, its MAC and replay counter, rejected authentication failures, and a master/session key hierarchy. That establishes a documented implementation at the time of that report; it does not prove the configuration of every Sentinel spacecraft today [S3]. NASA's standard requires command-stack protection subject to mission tailoring and requires authentication of backup links when the primary is encrypted [S4]. NASA CryptoLib is implementation evidence, not proof of deployment in every NASA mission [S6].

Adoption is uneven. A 2025 university-smallsat study interviewed eight participants across four clubs and audited three codebases, finding important command-security weaknesses in the studied projects. Its small qualitative sample does not establish a fleet-wide prevalence [S15].

## 3. Research directions worth using

| Work | What is supported by the inspected evidence | Fit for this project | Access / limitation |
| --- | --- | --- | --- |
| **P-MDTA**, online listing December 2025; journal issue February 2026 | Abstract describes Doppler/power preliminary tests and particle-filter trust evolution on STK-simulated data [S10] | Good inspiration for tracking consistency over time instead of independent fixed decisions | DOI metadata verified; full method not obtained. Dataset landing page lists predicted/observed Doppler/power and labels, but files, licence, provenance and results were not validated [S11] |
| **Adaptive Few-Shot CSI PLA**, ICASSP 2026 | Abstract describes tracking a time-varying legitimate CSI baseline and accumulating trust [S12] | Useful later if a meaningful channel-estimation model exists | DOI verified; abstract-level access only. No exact reproduction or directly validated uplink transfer is claimed |
| **Secure Task Offloading and Resource Allocation**, February 2026 deposited manuscript | Full manuscript combines keyed physical-layer tag authentication with admission/resource allocation in an IoT→UAV→HAPS→LEO architecture [S13] | Strong conceptual support for measuring resource/service outcomes after authentication | Authentication is at the HAPS in that architecture; it is not a directly interchangeable satellite TT&C receiver. Assumptions include coordinated relaying and a securely established key |
| **SATversary**, 2025 preprint with a 2026 revision listed | Full paper evaluates fingerprint disruption, spoofing, poisoning and countermeasures against Iridium/SatIQ-style fingerprinting [S14] | Important counterevidence against trusting an RF classifier alone | Downlink receiver setting. Its hardware/channel-emulator experiments are not results for our simulated uplink |
| **Advanced security framework for LEO satellites**, 2024 | Full paper combines PUF-based mutual authentication with dynamic-seed hopping [S16] | Supports a cross-layer reproduction direction if hopping becomes the focus | Its described physical attack model is satellite-to-ground, and a simulated PUF is not hardware unclonability. Avoid claiming direct uplink reproduction |
| **Resilient Spectrum Management…SDR-Based Nanosatellites**, August 2026 | Full chapter proposes spectrum sensing, keyed fallback, AES-GCM and PLA with a validation roadmap [S17] | Very close evidence that integration is a current topic; good source for experimental factors | Explicitly does not report completed experiments. Also means a generic “AES + Doppler + hopping” combination cannot reasonably be claimed new from this review |
| **Trust Without Boundaries**, August 2026 preprint | Authors analyze cFS trust boundaries and use NASA NOS3 for experiments with a malicious onboard component [S18] | Supports adding post-authentication command authorization rather than ending at the radio interface | Insider/component-compromise threat, outside the core external-transmitter experiment; not a blanket claim about all cFS missions |

Crossref confirms the identities of S10, S12 and S16. Search-index dates differ from issue/conference metadata for S10 and S12; use 2026 publication context and record the retrieved version. No comparative percentage from an abstract is adopted as an expected project gain.

Several popular PLA papers authenticate satellites **at ground receivers**, including Doppler/power-based discrimination of legitimate versus illegitimate satellites. Direction matters: transferring that method to a satellite authenticating a ground station needs a new geometry, oscillator model, attacker assumptions and evaluation. It is an adaptation, not automatic validation.

## 4. Candidate project options

| Option | Scientific question | Practical assessment |
| --- | --- | --- |
| Cryptographic command receiver | Do unauthorized, altered, stale and forbidden commands get rejected correctly? | Mandatory baseline; strong educational build, limited research contribution alone |
| **Uncertainty-aware admission under floods** | Can causal physical consistency and resource budgeting preserve authenticated command delivery under overload at lower total cost? | **Recommended extension**; measurable and feasible with the existing Python/DSP stack |
| Authenticated frequency-agile receiver | Does protected hopping/spreading preserve decodable legitimate traffic under modeled interference? | Useful optional second study; extra synchronization and waveform work |
| Deep RF fingerprint classifier | Can waveform fingerprints generalize across devices, channel conditions and unseen sources? | Defer; synthetic fingerprint templates can give misleadingly easy classification and real dataset directions differ |
| PUF / post-quantum / quantum stack | Do alternative key-establishment mechanisms meet a specific threat/implementation constraint? | Not the first build; key establishment does not itself solve interference or floods, and PUF/quantum security cannot be established by idealized software emulation |

The recommended project combines **space-link signal processing, cryptographic telecommand verification, queueing/resource management and command safety**. These are concrete technical topics with individually testable roles.

## 5. Proposed receiver and simulation

### Transmitters and channel

Start with one virtual LEO satellite receiver, one authorized ground station, an optional second authorized station, and multiple unauthorized transmitter processes. Use a documented synthetic pass and known configured station positions. Begin with a reproducible analytic orbit/pass; add real orbital elements only if useful. Satellite-side expected geometry comes from receiver configuration/navigation state, not an untrusted packet's claimed location.

Generate command bytes, frame fields, cryptographic tags and actual complex baseband samples. A practical first waveform is BPSK with a known preamble, bounded frame length and specified pulse shape. Introduce noise, propagation delay, received-power variation, oscillator offset, Doppler and collisions through a causal channel model.

The core signal model is:

`y(t) = sum_i a_i(t) * x_i(t - tau_i(t)) * exp(j * phase_i(t)) + noise(t)`

Each `phase_i` contains Doppler/oscillator evolution; delay and gain derive from the configured model. State sample rate, symbol rate, frame duration, bandwidth and assumptions explicitly. Do not simultaneously claim a full RF-front-end model if saturation or nonlinearities are not modeled.

Derive carrier estimates, preamble correlations, decode results and other receiver features from `y`. The policy must not read the transmitter's true class, generator-provided true Doppler or evaluator labels. Predicted legitimate Doppler is permitted from the receiver's own expected geometry; the observed value must be estimated from received samples.

Use sample-level experiments for bounded scenes, and discrete-event packet/queue experiments for large floods. Calibrate the latter from measured waveform outcomes and processing costs, then label it as a coupled abstraction rather than pretending every large run decoded continuous waveforms.

### Verification chain

1. **Acquisition/decoding:** filter, correlate preamble, synchronize, estimate channel/carrier and decode. Distinguish unacquired, undecodable and decoded frames.
2. **Bounded structural checks:** lengths, supported format, frame integrity checks and configured spacecraft/channel/security-association lookup. A CRC catches corruption; it does not authenticate a sender.
3. **Admission candidate:** use signal-consistency uncertainty and queue/processing budget to order or limit verification work. In the baseline, use a straightforward bounded queue without this classifier.
4. **Cryptographic verification:** use a vetted MAC/AEAD implementation, appropriate key context and authenticated header fields. No home-designed cipher and no accepting commands because several heuristic checks agree.
5. **Freshness:** enforce replay state, with any cheap preliminary replay check read-only. Commit replay/nonce/security state only after successful authentication and required verification. SDLS explicitly orders managed sequence-number replacement after verification [S1 section 4.2.4.4].
6. **Authorization and command safety:** map an authenticated identity to permitted opcodes, parameter bounds and virtual spacecraft state. Reject authenticated but impermissible commands. A simulated actuator changes state only here.
7. **Audit and telemetry:** record processing outcomes, reason codes, latency, state transitions and bounded diagnostics. Logging must not itself grow unbounded under floods.

If we use a simplified frame format, describe it as **CCSDS-informed**, not SDLS-compliant. Genuine compliance requires the appropriate frame/procedure implementation and conformance checks. NASA CryptoLib is an optional interoperability/reference target, with its NASA Open Source Agreement 1.3 and third-party dependencies reviewed before incorporation [S6]. Research use does not make every code/data licence unrestricted.

### Experimental contribution

Hypothesis: a queue-aware receiver can use uncertainty-normalized physical consistency to reduce wasted verification work while preserving legitimate command deadlines better than cryptographic verification plus a conventional bounded queue alone.

For example, predicted carrier behavior can be compared with a measured estimate using a residual normalized by expected oscillator, prediction and estimation uncertainty. A sequential accumulator can track persistent deviation. Missing/poor signal evidence must remain uncertain, not become proof of an attacker. An explicit scheduler chooses VERIFY, DEFER or DROP; none of those actions proves identity. Only the later cryptographic and authorization checks permit execution.

Include a small budget for uncertain frames so benign model errors do not create permanent lockout. Treat this as a parameter to evaluate, not a delivery guarantee. Claimed IDs and security-association indexes are spoofable before authentication: an attacker copying the legitimate ID must be in the test suite, and cannot be defeated simply by a per-source label or allowlist.

The candidate might fail. A short symmetric tag may be cheaper to verify than the additional classifier; carrier estimation and acquisition may dominate cost; nearby transmitters may share nearly identical Doppler; attackers may emulate public geometry; stringent physical gating may reject genuine stations. Measure all of these effects. A negative result remains useful if it explains the security/availability trade-off honestly.

## 6. Experiments that make it scientific

Run each defense on the same generated traffic and channel realizations:

- **B0:** format/CRC checks only, retained as an intentionally insecure educational control.
- **B1:** vetted authentication + anti-replay + authorization/interlocks + bounded FIFO queue.
- **B2:** B1 with conventional load limiting/scheduling, without physical-consistency scoring.
- **B3:** the proposed uncertainty-aware admission/scheduling policy, with exactly the same execution gate as B1/B2.
- **B4, optional:** B3 plus protected hopping/spreading under explicitly modeled interference.

Keep safe execution rules identical in B1–B4, so purported novelty cannot come from weakening the baseline. Compare fixed physical thresholds with the uncertainty-aware candidate as an ablation. Also remove temporal accumulation or queue feedback individually to identify what actually helps.

Required scenarios:

| Scenario | Required observation |
| --- | --- |
| Clean command link | Normal decoding, authentication and execution latency |
| Benign low SNR / frequency drift / pointing or prediction error | False rejection and delayed recovery of legitimate traffic |
| Forged ID and invalid tag, including copied valid ID | Authentication rejection; no privileged queue treatment solely from claimed identity |
| Modified payload/header | Integrity failure; no command-state change |
| Captured valid frame resent | Replay handling; retransmission/idempotency semantics documented |
| Simultaneous unknown-transmitter bursts | Acquisition/collision losses separated from post-decode queue losses |
| Well-formed invalid-tag floods | Verification capacity, queue saturation and legitimate delivery deadlines |
| Authorized but overactive station | Post-authentication quotas and service fairness |
| Validly authenticated forbidden or unsafe command | Authorization/interlock rejection despite valid cryptography |
| Long gap, key change or receiver restart | Freshness/nonce persistence, authenticated recovery and absence of unsafe reset shortcuts |
| Physically similar / geometry-mimicking transmitter | No claim that Doppler alone establishes identity |
| Strong or broadband interference | Visible loss of decode/service; no claimed immunity |

Core metrics: legitimate command delivery before a predeclared deadline; unauthorized/unsafe execution count; conditional false rejection after successful decoding; end-to-end delivery loss; queue delay and overflow; goodput; replay rejection; time to recover; and total processing effort.

Separate waveform losses, admission drops, authentication failures, replay failures, authorization failures and execution outcomes. Measure wall-clock compute on the development machine and use declared modeled verification capacity for the virtual processor. Neither is automatically a space-qualified CPU timing. An operation-count or cost-weighted energy proxy must be labelled a proxy, not physical joules or spacecraft power measurements.

Use independent seeded passes/channel realizations and separate development from held-out settings. Sweep offered load, number of senders, signal quality and interference ratio. Report run-level paired differences and uncertainty, not a single accuracy number or thousands of correlated frames as independent trials. Zero unauthorized executions in a finite experiment is an observed result, not a cryptographic security proof.

## 7. What the final technical demonstration would show

The primary screen should resemble a communications/security test bench: selected transmitter and payload, generated I/Q waveform, spectrum/preamble correlation, estimated Doppler/SNR, decoded frame fields, verification results by stage, queue occupancy, authenticated command execution and virtual spacecraft state.

An examiner can send a legitimate command, alter it, resend a captured frame, or start a bounded synthetic flood. The receiver actually processes the new input and explains the result. A satellite picture or orbit view is optional context. The simulation is the channel, waveform, protocol and receiver execution—not an animated prerecorded decision sequence.

The existing GNSS/IMU policy cannot supply this new receiver. Reuse deterministic experiment tooling, logging, numerical/DSP packages and truth separation. Build a separate uplink module/experiment rather than relabeling the navigation filter. No real transmission hardware is needed for this software experiment.

## 8. Build order after scope selection

1. Define threat model, command set, virtual spacecraft states, frame format and seed/config contract.
2. Implement a minimal legitimate command end-to-end, with real cryptographic checks and explicit state changes.
3. Add actual baseband modulation, channel impairments and acquisition/decoding for that path.
4. Add replay, tamper, unsafe-command and multi-transmitter interference scenarios; establish B1/B2 baselines.
5. Measure costs and choose the lightweight admission candidate; avoid a heavy model until a cost benefit is plausible.
6. Freeze thresholds on development data and run paired held-out comparisons/ablations.
7. Add the technical test-bench interface, reproducible run exports and presentation narrative.
8. Add hopping/spreading only if interference resistance is an explicitly desired second contribution.

No application implementation, package installation, dataset acquisition or benchmark run was performed during this research. `scripts/check.py` and `scripts/report.py` remain the implementation verification/report workflow; they were not rerun for this documentation-only review.

## 9. Evidence limits and next decision

This review covers the major public defense families and a focused recent research sample. It is not an exhaustive inventory of classified/proprietary systems or every published paper. Exact P-MDTA/CSI reproduction requires full methods; dataset availability and licence are not established by a landing page alone. The strongest primary evidence supports the layered baseline and the distinction between authentication and availability. The proposed admission policy remains a hypothesis.

Recommended scope: **one virtual satellite command receiver; actual synthetic baseband transmissions; mandatory cryptographic/freshness/safety layers; a resource-aware physical-admission experiment; optional anti-jam hopping as a second study.** This directly matches the revised simulation goal without promising a complete satellite digital twin.

Detailed source locators, access status and recorded retrievals: [research evidence ledger](../reports/research/satellite-uplink-2026-11-18/EVIDENCE.md).

## Source key

- **S1:** [CCSDS 355.0-B-2, Space Data Link Security Protocol](https://ccsds.org/Pubs/355x0b2.pdf), July 2022.
- **S2:** [CCSDS 350.5-G-2, SDLS Summary of Concept and Rationale](https://ccsds.org/Pubs/350x5g2.pdf), January 2024.
- **S3:** [CCSDS 350.0-G-3, Application of Security to CCSDS Protocols](https://ccsds.org/Pubs/350x0g3.pdf), March 2019.
- **S4:** [NASA-STD-1006A](https://standards.nasa.gov/sites/default/files/standards/NASA/A/0/2022-07-15-NASA-STD-1006A-Approved.pdf), July 2022.
- **S5:** [ESA SPACE-SHIELD mitigation catalogue](https://spaceshield.esa.int/mitigations/space/).
- **S6:** [NASA CryptoLib documentation](https://nasa-cryptolib.readthedocs.io/en/latest/Home.html), [repository](https://github.com/nasa/CryptoLib), [licence](https://github.com/nasa/CryptoLib/blob/dev/LICENSE).
- **S7:** [NASA Software Engineering Handbook: Hazardous Commands](https://swehb.nasa.gov/spaces/SWEHBVC/pages/109969539/8.22+-+Hazardous+Commands).
- **S8:** [U.S. Space Force AEHF factsheet](https://media.defense.gov/2022/Apr/08/2002973439/-1/-1/1/AEHF%20FACTSHEET.PDF), current-as-of date August 2021.
- **S9:** [Northrop Grumman AEHF payload/antenna description](https://investor.northropgrumman.com/news-releases/news-release-details/northrop-grumman-delivers-aehf-flight-4-antenna-precision), September 2013.
- **S10:** [Yang et al., P-MDTA](https://doi.org/10.1109/jiot.2025.3640226), 2025 online listing / 2026 issue; abstract-level access.
- **S11:** [P-MDTA simulation dataset landing page](https://ieee-dataport.org/documents/p-mdta-satellite-link-authentication-simulation-dataset), July 2025 record.
- **S12:** [Yang et al., Adaptive Few-Shot CSI PLA](https://doi.org/10.1109/icassp55912.2026.11464382), ICASSP 2026; abstract-level access.
- **S13:** [Flores et al., Secure Task Offloading and Resource Allocation](https://zenodo.org/records/18696461), February 2026 deposited manuscript.
- **S14:** [Smailes et al., SATversary](https://arxiv.org/html/2506.06119v2), 2025 preprint / 2026 revision listing.
- **S15:** [McAmis et al., Unencrypted Flying Objects](https://www.usenix.org/system/files/vehiclesec25-mcamis.pdf), USENIX VehicleSec 2025.
- **S16:** [Abdrabou et al., Advanced Security Framework](https://link.springer.com/article/10.1186/s13638-024-02417-w), November 2024.
- **S17:** [Karahan and Barın, Resilient Spectrum Management and Secure Communication Framework](https://www.intechopen.com/online-first/1257193), August 2026.
- **S18:** [Vanlyssel et al., Trust Without Boundaries](https://arxiv.org/html/2608.14532), August 2026 preprint.
