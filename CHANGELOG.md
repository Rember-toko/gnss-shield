# Change log

## Public repository and submission links

- Added the repository URL to the poster, paper, report and defense presentation. Verified the clickable link in all four exported PDFs and confirmed their page counts.
- Updated the PowerPoint in the repository. Kept the named academic files, third-party reference PDFs and raw recordings in local storage.

## College demonstration media

- Added 26 standalone captures for the Mission Control, recorded replay, signal evidence and command-uplink views. The gallery links the captures and both existing demo videos.
- Verified the 62-test suite, both launchers, the offline workflow, dependencies and four local source checksums. Refreshed the measured reports. The academic references and student submission files are kept in the local workspace.

## 2026-12-17 - College submission package

- Added a Mission Control capture to the repository README, terminal setup instructions and a GitHub Actions workflow that invokes `scripts/check.py`. Verification now records the Python version instead of the local executable path.
- Prepared an A4 academic report using the prior RVCE report as a layout reference, and revised the nine-slide PowerPoint with speaker notes. Academic report files and PDF previews are delivered locally under `output/submission/`. The repository includes the supplemental technical report and PowerPoint.
- Relocated the superseded HTML, legacy PowerPoint and generated elective page previews into `old/college-delivery/superseded/`. Kept local authoring previews, logs and raw research captures out of Git. Source recordings and acquisition hashes were preserved.
- A clean Windows Python 3.11 install passed 62 tests, both launch checks, the offline workflow, dependency checks and all four present source checksums. Refreshed reports with `scripts/report.py`. Rendered the ten-page report and nine-slide deck for visual review. The existing scientific limits on recorded validation still apply.

## 2026-11-30 - Printable interface walkthrough

Exported the HTML guide as a [26-page A4 PDF](output/college/Interface-walkthrough.pdf) with the same 26 annotated screenshots, speaking pointers and five-minute demo route. Added a linked table of contents and page numbers for print. Individual PNG downloads are available from the HTML edition.

Rendered all PDF pages for visual review and verified the screenshot count, section destinations and page bounds. The required project checks passed and the measured reports were refreshed.

## 2026-11-30 - HTML interface walkthrough

Added [Interface-walkthrough.html](output/college/Interface-walkthrough.html) for the unified college demo. It explains the four workspaces and five Mission Control views, with a five-minute presentation route and 26 annotated screenshots from the local app. The screenshots are embedded for offline use and can be downloaded individually as annotated PNGs. The guide captures the seed-42 synthetic scenarios, prepared UrbanNav replay, generated and recorded I/Q displays, and the virtual command uplink comparison.

Verified all embedded images, highlights, in-page links, image enlargement, annotated PNG export and the 390 px layout in Edge. The required project checks passed, including four source checksums. Refreshed the measured reports with `scripts/report.py`.

## 2026-11-23 - Mission recordings and threshold sensitivity study

Captured the seed-42 Unknown disturbance dashboard at every epoch from 0 through 120 using Step and verified receiver status, report sequence, usability and coast time. Encoded a silent 1 fps MP4 and matched every decoded frame to its source epoch. Published a 110-second walkthrough with local synthesized English narration, selectable subtitles, and an evaluator comparison with Gradual drift.

Exposed the existing motion NIS limit as an optional filter argument, retaining the default in the runtime console. Added scripts/research/motion_threshold_study.py. From the project root run it with the project Python environment and the full saved synthetic suite. Each of 90 trajectories shares observations across five limits. Verified saved default tracks, decisions, flags and usability. Published a two-page study, aggregate JSON and 450 paired CSV rows. At 5.99 versus the default 13.82, the suite gained 173 detected fault epochs and 294 false-alert epochs. Findings are descriptive and synthetic.

Verified 62 tests, startup, offline workflow, dependencies and four source checksums. Refreshed measured reports. Checked video duration, streams, narration signal, decoded visuals and PDF pagination.

## Expanded college report and operator guide

Published a 14-page technical report and 10-page operator guide at the existing PDF paths. Recomputed all seven mission presets at seed 42. Added the range solution, inertial update, recovery timeline, pooled detection denominators, recorded coverage, console exercises, troubleshooting and trace interpretation. Rendered both PDFs and checked page bounds, extracted text and section bookmarks. Preserved checksum-matched copies of the previous eight-page report and three-page guide under old/college-delivery/first-edition/.

## 2026-11-23 - College report, guide and presentation

- Published an eight-page statistical report, three-page operator guide and nine-slide offline HTML presentation under `output/college/`. Converted the HTML layout into modern and legacy PowerPoint files with presenter notes. The presentation uses editable text and embedded graphic panels. Browser transitions apply in HTML.
- Moved `output/pdf/` to `old/college-delivery/elective-reports/`, the original root implementation prompt to `old/college-delivery/`, and `start.bat` and `start-satellite.bat` to its `launchers/` directory. Updated their working-directory paths and active documentation. Setup and unified mission launch remain at the root.
- Verified 61 tests, both startup checks, offline workflows, package consistency and four file checksums. Refreshed measured reports. Rendered both PowerPoint formats with LibreOffice and checked all nine slides, confirmed PDF page counts and checked HTML keyboard navigation. Microsoft PowerPoint playback was not tested.

## 2026-11-23 - Project file cleanup

Deleted 43 temporary PNG report previews under `old/tmp/pdfs/`, 53 generated Python bytecode files under `src/`, `scripts/` and `tests/`, and the round-trip test export `artifacts/check/mission-trace.json`. Total removed file contents were 5,100,418 bytes. The archived installation environments remain in place after automatic review blocked bulk directory removal. Project verification passed 61 tests, both startup checks, offline workflows, dependency consistency and four source checksums.

## 2026-11-23 - Mission control college demonstration

- Added the local mission launcher on port 8503, seven seeded presets, two independently simulated receivers sharing ECEF satellite geometry, an offline globe and directed topology. Default generator inputs and existing launchers remain compatible.
- Integrated time-synchronized telemetry, last-received report age, filter evidence, local tracks, evaluator-only errors, guided bookmarks and verified JSON trace replay. Reused the recorded, I/Q and command uplink workspaces.
- Added the mission brief, architecture, data contract, five-minute walkthrough and Natural Earth attribution. Reused the installed dependencies.
- Verification passed 61 tests, both launch checks, socket-blocked workflows, package checks and four recording checksums. Refreshed reports. Edge browser checks covered playback, topology, evidence, trace round trip and a narrow viewport.
- The seed-42 synthetic run rejected GNSS at 36 s and marked RX-A position unavailable by 72 s. Peak Shield error was 6.68 m in that run. UrbanNav remains unlabeled for spoofing; the recorded M8T failure is retained. The network uses preset links and same-epoch telemetry delivery. Browser rendering can skip epochs. See docs/MISSION_CONTROL.md and reports/mission-benchmark.json.

## 2026-11-18 — Satellite Shield comparison dashboard

- Replaced the default technical workbench with scenario selection, severity and two receiver results. Summarized legitimate command losses by stage and displayed verdict counts for command verification and permissions.
- Added six-level severity sweeps over three paired seeds with CSV export. The flooding preset matches carrier offsets and shuffles arrivals. The interference presets hold scheduling fixed to isolate hopping.
- Moved I/Q, spectrum, receiver events, queue data and raw exports into Technical details. Updated the README and lab guide. The dashboard uses the existing sample-level simulator and its original scenarios.
- The project checks and report refresh passed. Dashboard interaction checks covered clean delivery, replay verdicts, severity changes, narrowband and flooding sweeps, and reconciliation of loss counts. With the default seeds, narrowband delivery diverged at 0 dB (0/18 fixed, 17/18 hopping). The matched flood delivered 2/18 on both schedulers at 24 extra frames per epoch.

## 2026-11-18 — Satellite Shield waveform laboratory

- Added an offline uplink workbench, a Windows launcher, a CLI and a repeatable paired study. The receiver decodes generated BPSK I/Q, authenticates frames with AES-GCM, rejects replay and enforces command permissions and state interlocks. Accepted commands produce verifiable acknowledgments.
- Added bounded conventional and carrier consistency schedulers, plus fixed and keyed hopping links. Scenarios cover noise, drift, overlapping waveforms, altered and replayed frames, forbidden commands, verification overload and narrowband, partial-band and broadband interference.
- Added a matched-carrier flood with shuffled arrival order to challenge the standard flood fixture. The synthetic study reports both outcomes, processing counts and limitations under reports/uplink/RESULTS.md.
- Updated the main guides and project entry points. Verified all 46 relocated files against the archive manifest by size and SHA-256. The dashboard interaction check generated a clean run and rendered the four comparison configurations. The required verification workflow passed 56 existing tests, offline uplink checks, environment checks and four source hashes.
- Flood load is batched from independent sample windows. The separate collision scenario sums waveforms. Queue latency is simulated, replay snapshots are in memory, and the calibrated event model and durable session recovery from the original plan remain unimplemented.

## 2026-11-18 — Satellite Shield build started; baseline and organization

- Required pre-change verification passed: existing tests, startup, offline workflows, dependency consistency and four source hashes. Saved baseline verification/results/lock in old/baseline-2026-11-18.
- Reversibly relocated superseded plans, illustrative mockups and temporary PDF material into old/. The relocation manifest records source paths, sizes and SHA-256; no recordings or source hashes were removed.
- Added vetted cryptography 50.0.2 (with cffi/pycparser pins) for AES-GCM after checking the official versioned API documentation. No custom cryptographic primitive is introduced. Implementation and new verification are in progress.

## 2026-11-18 — Combined Satellite Shield implementation plan

- Added docs/SATELLITE_SHIELD_BUILD_PLAN.md for the user's selected combination: secure satellite command receiver, flood-resilient verification and interference-resistant link. Keyed frequency hopping is included in scope, with synchronization/recovery and fixed-link comparisons.
- Defined causal sample-level and calibrated event-model simulation boundaries, cryptographic/replay/command-state invariants, bounded resource policies, research baselines/ablations, evaluation metrics and phased exit gates. No empirical gain or exact reproduction of abstract-only methods is claimed.
- Updated README, SYSTEM_GUIDE, BUILD_SCOPE and the research review to distinguish the selected future build from current functionality. Verification: documentation/local-link checks only; no runtime/dependency changes, new benchmark runs, or scripts/check.py and scripts/report.py execution for this planning-only revision.

## 2026-11-18 — Satellite uplink security research and revised project direction

- Recorded the user's clarified simulation goal: generated transmissions to a virtual satellite receiver with layered verification and multi-source flooding/interference experiments. Marked the earlier Mission Control plan as superseded without deleting it or changing the existing GNSS application.
- Added docs/SATELLITE_UPLINK_RESEARCH.md and a dated source/claim ledger with raw research responses under reports/research/satellite-uplink-2026-11-18. Reviewed public CCSDS/NASA/ESA mechanisms, selected operational examples, recent original research, direction-of-link differences and access limitations; verified three paper DOIs through Crossref.
- Recommended a cryptographic/freshness/authorization baseline and a separately evaluated uncertainty-aware resource-admission candidate. Explicitly distinguished RF interference, message authentication, replay, processing overload and command safety; no improvement or global novelty is claimed.
- Updated README and SYSTEM_GUIDE proposal links. Verification: documentation/source-reference checks only; no runtime, dependency, dataset, recording or measured-result changes. scripts/check.py and scripts/report.py were not rerun for this research-only work.

## 2026-11-18 — Proposed scientific presentation layout

- Added output/design/mission-control-layout.html as an illustrative interface preview with Simulation, Evidence inspector and Experiment results views. Example phase selection illustrates accept, coast, unavailable and recovery states; no scientific computation or measured scores are represented by the preview traces.
- Kept evaluator overlays, runtime evidence, service status and full-timeline evaluation distinct in the proposed layout. This preview does not change the application or its dependencies.
- Verification: markup readback and interaction-reference review; no browser visual QA, runtime check or report regeneration was performed for this concept artifact.

## 2026-11-18 — Mission Control implementation plan

- Added docs/MISSION_CONTROL_BUILD_PLAN.md after reviewing GNSS_Shield_Next_Iteration.md, the maintained scope, runtime policy/filter/export paths and verification scripts. Prioritized an offline, presentable simulation/replay MVP before a separately evaluated fail-safe candidate.
- Documented reusable components, playback/evaluator separation, proposed presentation layout, milestones, acceptance criteria, indicative effort and evaluation limits. Distinguished the proposed candidate from the existing confirmation-v2 policy naming.
- Linked the proposal from README and SYSTEM_GUIDE, explicitly marking it as planned. No runtime, dependency, recording or measured-result changes.
- Verification: source/document review and documentation checks only; scripts/check.py and scripts/report.py were not run for this planning-only change. Existing numerical results were not revalidated.

## 2026-11-11 — Detection evidence and depiction revision

- Added a two-conflict confirmation rule for moderate motion disagreement; extreme innovation and unresolved residual faults still reject immediately. Missing IMU evidence is UNKNOWN, and stale inertial-only output is explicitly unusable. Existing recovery guards remain. The prior policy stays as `legacy_shield` in research comparisons.
- Preserved pre-revision results in reports/detection_review. Evaluated 90 fresh synthetic runs on seeds 410–414, separate from training/calibration; no post-result retuning. Mean run RMSE changed from 15.683m to 14.915m; 13 better, 71 unchanged, 6 worse. False alarms decrease but fault-epoch recall also decreases. Recorded protection still fails severely. Full errors remain scored.
- Added causal evidence fields and per-epoch inspection, evaluator-only fault shading, response summary, modeled 95% ellipse and dotted unusable predictions with no confident current-position marker. Kept the collapsible left sidebar, monochrome chrome and colored graphs.
- Dropped the scalar cumulative-NIS prototype after it missed the development slow-drift interval and raised benign multipath alerts. Added no runtime dependency or larger model. Research method and limits are recorded in reports/DETECTION_REVIEW.md.
- Added policy edge-case and UI evidence/usability regressions. Required verification passed: 56 tests, startup, offline workflows, dependency consistency and four source hashes; reports/verification.json and reports/logs/shield-tests.txt retain results. Report generation also passed. Screenshot QA remains unavailable.

## 2026-11-11 — Left sidebar restored; controls and button labels reviewed

- Clarified the user's preference: the collapsible control is the left sidebar. Restored workspace navigation and contextual simulation/recorded/signal controls there; the main canvas is reserved for data and results. Expandable technical details remain secondary.
- Corrected the button contrast selector to include form-submit variants. Primary labels explicitly inherit readable dark text on white, including nested text; disabled buttons keep readable grey text and disabled semantics instead of fading their labels away.
- Added plain-language reasons derived from actual detector evidence beside replay decisions. The exact evidence remains in the log; no scenario annotation is substituted for detector output.
- Consolidated download controls into a file selector and one Download button. Added Position results CSV with reference/GNSS/selected coordinates and computed position error. Existing report, settings, log, NPZ and HTML exports remain available.
- Removed the duplicated full research-comparison table from the UI's source-data tab; complete comparisons remain in the downloadable report. Navigation and replay controls each retain a clear input, data-view or output purpose.
- Retained the monochrome interface and coloured graphs. Updated the guide/design notes and expanded functional checks for sidebar placement and exports. Required verification passed: 50 tests, startup checks, network-blocked workflows and package/source checks. The dashboard was restarted and its health check passed; no screenshot QA is claimed.

## 2026-11-11 — Monochrome interface with coloured graphs

- Applied the user's revised preference: black background, white controls/text, grey panels and borders. Graphs keep consistent white/reference, gold/GNSS, cyan/fusion and violet/Shield colours; dash patterns add another way to distinguish tracks. Meaningful warning styling remains intact.
- Kept collapsible sections. The main simulation form now asks only for a scenario and Run; method, repeatable seed and motion-sensor bias are under More options.
- Added a short explanation for each scenario and plain-language names/states. Exact integrity codes/evidence, source data, metrics and downloads remain accessible in Details.
- Renamed the main scores to GNSS only error, Selected method error and Worst error, with RMSE help text. Recorded scores retain their existing time window and warnings.
- Running a scenario now shows the full route immediately; Play replays it from the beginning. Full route replaces the less descriptive End button. Detector and navigation calculations are unchanged.
- Updated the guide and design notes. Targeted UI interaction checks passed; the required verification workflow is being rerun. Browser screenshot QA is still unavailable.

## 2026-11-11 — Dark and simpler dashboard

- Added a supported Streamlit dark theme and minimal toolbar configuration; the local app no longer presents the Deploy/developer control.
- Replaced seven primary tabs and the always-visible simulation sidebar with three focused workspaces: Simulation, Recorded replay and Signal lab. Metrics and controls now belong only to the selected source.
- Added compact scenario controls with an explicit Run scenario action. Detailed integrity, satellite observations, provenance and exports remain available in expandable sections.
- Replaced the independent second animation with one synchronized replay clock: Play/Pause, Reset, End and the slider update the route, error cursor and current integrity decision together.
- Applied explicit dark Plotly backgrounds, consistent reference/GNSS/fusion/Shield colors, system typography and restrained spacing. No internet assets or new dependencies were added.
- Retained negative results, full-run metrics and the experimental Shield warning. A presentation change does not alter detectors, fusion inputs, source data or measured navigation algorithms.
- Verification: targeted AppTest checks passed for simulation controls/replay, recorded receiver/method switching, signal-only metrics and framework theme/toolbar parsing. Required end-to-end verification passed: 49 tests, startup checks, network-blocked workflows and package/source consistency. The local server was restarted and its HTTP health check passed. No connected browser is available for screenshot QA.

This is the running project change log, maintained from the user's request on 2026-11-11. Entries distinguish implemented changes, verification and limitations. Older research history remains in reports/EXPERIMENT_LOG.md. No credentials or raw navigation recordings belong in this log.

## 2026-11-11 — Logging and simplification in progress

- Created this durable change log and docs/SYSTEM_GUIDE.md.
- Real-data fusion implementation now consumes the recorded 400 Hz IMU via preintegration and compares raw GNSS, unprotected fusion and the existing Shield policy. Initial reference-error results are measured, not promised improvements.
- Initial real-data results expose severe Shield lockout/drift on degraded receivers; these failures will be retained. The primary alternate F9P is usable for a fusion comparison, but the existing protection policy is not a validated real-world solution.
- Removing mandatory upstream research dependencies from normal startup. Generated I/Q now has a small, explicitly labelled C/A analysis fixture; optional NEMESIS remains a research adapter. This change is implemented and awaits final regression verification.
- Ongoing work: mark unreliable inertial coasting, simplify commands and documentation, clean generated clutter, then verify the complete local workflow. No cleanup is claimed complete yet.

## 2026-11-11 — Functional build and structure cleanup

- Finished the 400 Hz recorded-data adapter and causal preintegration; the nine-state filter estimates position, velocity and body accelerometer bias using the sensor's recorded AHRS attitude. Ground truth is loaded only after runtime tracks are computed.
- Compared raw GNSS hold, ordinary fusion and the existing Shield policy over identical full-timeline inputs. Alternate F9P suffix RMSE: 4.011m / 3.962m / 4.475m respectively. Shield also diverges severely on M8T and the standalone F9P outage. These failures are retained without tuning the detector on the reference results.
- Added explicit Shield usability flags after 30s coasting or modeled horizontal sigma above 50m. Full divergent errors are still scored; the flags are operating/display limits, not accuracy guarantees.
- Added real-fusion artifacts and UI comparison. The default recorded plot shows ordinary fusion; experimental Shield is an explicit toggle. Unsupported real ML/satellite features remain unavailable.
- Added a built-in, explicitly labelled single-PRN digital I/Q fixture so ordinary startup/verification needs no upstream repository. Optional NEMESIS and unchanged X3I reproduction are documented separately.
- Removed 19 unused/optional Python packages; generated a 58-distribution core lock. Removed unused Stanford/Aceinna runtime adapters, duplicate calibration and pretend deletion controls, unsupported active dataset entries, oracle/ablation choices from everyday controls, and the large preset from normal configuration.
- Consolidated normal workflows into setup.bat, start.bat, scripts/check.py and scripts/report.py. Moved optional reproduction tools to scripts/research, logs to reports/logs, one-off probes/plans to reports/archive, and the unchanged original specification to docs/reference.
- Automatic approval review rejected the bulk cache deletion with the reason "blocked by policy". Used reversible moves to artifacts/archive/2026-11-11 instead. The first relocation covered 97 cache directories / 1,062.92 MB; no disk-space reclamation is claimed for archiving. Exact records are in reports/cleanup.json. Raw recordings and checksums were preserved.
- Added AGENTS.md so future work maintains this log and the simplified guide. Final core and clean-environment verification results are recorded in reports/verification.json and reports/fresh_core_verification.json.

## 2026-11-11 — Verification completed

- Required workflow passed in the existing environment and a newly installed core-only environment: 46 tests, startup dependency check, network-blocked simulation/I/Q/recorded replay, package consistency, and four source-file checksums.
- The active environment no longer needs any optional upstream package or source checkout. The original dashboard remains on localhost:8501; launcher reuse was verified.
- The temporary fresh-core test environment is also archived after testing; this is a reversible relocation, not deletion. Verification records retain the interpreter location used at test time.
- README.md, docs/SYSTEM_GUIDE.md, docs/BUILD_SCOPE.md and the current evaluation report now describe the simplified application and its measured limitations. Old source/format audit conclusions are superseded by REAL_FUSION.md where appropriate.

- Final metadata cleanup: the active dataset registry contains only TEXBAT and UrbanNav; optional baseline reproduction is documented under research. Validated both source entries after the change.


## 2026-11-12 - Elective reports and deeper guide

- Added two self-contained, paginated A4 HTML reports and corresponding 21-page PDFs under output/pdf: Space Technology and Applications, and Cyber Security. Both retain a common maintained scope with separate elective framing and interpretation.
- Included 19 numbered equation groups, five figures calculated from saved synthetic/recorded evidence and the deterministic I/Q fixture, numerical tables, experimental protocol, source catalogue, assumptions, negative results and future-work boundaries. No new field-validation or attack-detection claim was introduced.
- Added scripts/build_elective_content.py and scripts/export_elective_reports.py for explicit report authoring; no runtime dependency or filter/detector behavior changed. Authoring uses the existing project numerical environment and a separate Python environment with Playwright/Chromium and pypdf. Intermediate chapter content and graph/page images are derived artifacts.
- Expanded docs/SYSTEM_GUIDE.md with equations, state distinctions, policy interpretation, debugging steps, metric/graph reading, signal-analysis boundaries and reproduction instructions. Added report links in README.md.
- Verification: scripts/check.py passed all five check groups, 56 regression tests and four source checksums; scripts/report.py refreshed current evidence summaries. Both exports passed page-count, every-page text and key-result checks; browser layout checks found no overflow. All 42 PDF pages were rendered using Poppler and visually reviewed in a contact sheet. Validation metadata is in output/pdf/validation.json.
- Limitation: these are reports on existing evidence, not new independent experiments. Same-drive recorded suffix is development evidence; real spoofing-positive positioning and reliable recorded protection gains remain unestablished. PyMuPDF rendering was blocked by local application-control policy; Poppler successfully rendered the PDFs instead. Raw recordings and hashes were not changed.
