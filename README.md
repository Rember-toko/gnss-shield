# GNSS Shield

A local, CPU-only lab for understanding unreliable GNSS, IMU-assisted navigation and the limits of anomaly detection. It includes a repeatable simulator, digital I/Q analysis and real recorded navigation replay. No hardware, RF transmission, paid APIs or cloud account is required.

![Mission Control showing the seed-42 synthetic navigation demonstration](docs/images/mission-control.png)

## College demonstration

Run **start-mission-control.bat** and open **http://127.0.0.1:8503**. On a new Windows machine, run **setup.bat** first. The default seed-42 mission compares two receivers under a shared synthetic constellation. Use the scene bookmarks to inspect the navigation decision at 36 s, the coast limit at 72 s and the measured outcome at 120 s. Recorded replay, signal evidence and the command-uplink experiment are accessible from the sidebar.

The [mission brief and five-minute demonstration](docs/MISSION_CONTROL.md) cover the research question, architecture, trace schema, presentation sequence and fidelity limits.

## Project materials

[Browse the dashboard screenshot gallery](docs/SCREENSHOTS.md). The two videos below cover the narrated walkthrough and the full second-by-second replay.

- [HTML interface walkthrough with annotated screenshots and speaking pointers](output/college/Interface-walkthrough.html)
- [Printable interface walkthrough (PDF)](output/college/Interface-walkthrough.pdf)
- [Narrated mission walkthrough with English captions (1 min 50 s)](output/college/Mission-narrated.mp4)
- [Full dashboard recording, one frame per simulated second (2 min 1 s)](output/college/Mission-full-replay.mp4)
- [Motion threshold sensitivity study](output/college/Motion-threshold-study.pdf) and [450 paired results](reports/motion-threshold/paired-runs.csv)

- [Detailed technical report and statistical results (14 pages)](output/college/Technical-report.pdf)
- [Illustrated operator guide and practice exercises (10 pages)](output/college/Operator-guide.pdf)
- [Project defense slides (PowerPoint)](output/college/Presentation.pptx)

## Start

Install Python 3.11 and run **setup.bat** once. Open **start-mission-control.bat** to launch the local console on port 8503. Use the sidebar for Recorded replay, Signal evidence and Command uplink. `--check`, `--no-browser` and `--port` are supported. Keep the console open while presenting.

The standalone GNSS dashboard on port 8501 remains available through `.venv\Scripts\python scripts/launch.py`. Its Simulation workspace exposes additional filter comparisons. The standalone command lab can be opened with `.venv\Scripts\python -m gnss_shield.uplink dashboard`. The older shortcuts and elective report editions are in [the archive](old/college-delivery).

### Terminal setup

With Python 3.11, from the repository root on macOS or Linux:

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
python scripts/launch_mission.py
```

Run `python scripts/check.py` inside the project environment for the same baseline checks used by GitHub Actions. A fresh clone runs the synthetic and generated I/Q workflows. Recorded checks also run when prepared recordings are available.

## Commands

Run from the project directory using its Python environment:

```powershell
.venv\Scripts\python -m gnss_shield.cli doctor
.venv\Scripts\python -m gnss_shield.cli simulate --family recovery --seed 42
.venv\Scripts\python -m gnss_shield.cli train
.venv\Scripts\python -m gnss_shield.cli evaluate --suite synthetic
.venv\Scripts\python -m gnss_shield.cli evaluate --suite recorded
.venv\Scripts\python -m gnss_shield.cli iq features --window-ms 20
.venv\Scripts\python scripts/check.py
.venv\Scripts\python scripts/report.py
```

`train` fits and calibrates the one synthetic anomaly model; there is no duplicate calibration command. `evaluate --suite smoke` is a shorter synthetic check and overwrites the synthetic comparison artifacts; use `synthetic` for the full saved suite. `full` runs synthetic and available recorded comparisons. The published reports are readable immediately. To refresh the figures and reports from a fresh clone, run the full synthetic suite and prepare and evaluate UrbanNav first. The report builder reads the generated replay tables.

## Recorded data

The prepared UrbanNav session contains real GNSS/NMEA, 400 Hz IMU and SPAN reference files, about 132.4 MB. It is not a labelled spoofing attack test. Files are local, checksum-verified and ignored by Git.

On a fresh installation, explicitly acquire and prepare it:

```powershell
.venv\Scripts\python -m gnss_shield.cli data fetch --source urbannav --budget-gb 0.5
.venv\Scripts\python -m gnss_shield.cli data preprocess --source urbannav
.venv\Scripts\python -m gnss_shield.cli evaluate --suite recorded
.venv\Scripts\python -m gnss_shield.cli data verify
```

The optional TEXBAT 20 ms excerpt is a separate 2 MB signal-analysis input. Its research-use terms request no redistribution. Fetch explicitly with `data fetch --source texbat --budget-gb 0.01`; metadata and hashes are retained. No generic unimplemented dataset downloader or deletion command is advertised.

## Results and limitations

- [Detection revision, paired results and trade-offs](reports/DETECTION_REVIEW.md)
- [Current evaluation](reports/FINAL_EVALUATION.md)
- [Real fusion results, including severe Shield failures](reports/REAL_FUSION.md)
- [Recorded source and timing audit](reports/REAL_SESSION_VALIDATION.md)
- [Build scope and what was removed](docs/BUILD_SCOPE.md)
- [Optional research reproduction and source licenses](docs/RESEARCH.md)

The simulator can demonstrate mitigation, but the recorded drive does **not** establish a real protection improvement. Long GNSS rejection can make inertial drift much worse; unusable predictions are flagged and full errors remain reported. Noise, attitude and sensor-offset assumptions are explicit. No guaranteed detection, certified integrity, independent-drive generalization or real spoofing-positive positioning result is claimed.

## Files

Replay's **Checks at this second** shows measured evidence and limits. Shaded fault periods are simulation annotations only. Solid tracks are service-usable estimates; dotted unreliable predictions retain their full error scores. The modeled 95% ellipse can be overconfident. Revised Shield confirms moderate motion conflicts before rejection; extreme conflicts and unresolved satellite-range faults reject immediately. Fresh synthetic results show lower mean position error and fewer false alarms, with lower fault-epoch recall; this is a trade-off, not stronger validated spoofing detection.

```text
start-mission-control.bat / setup.bat      launch / install
src/gnss_shield/           simulator, detector, filters, I/Q, CLI and UI
configs/                  small generation preset, sources and fusion settings
tests/                    deterministic math, contracts and functional checks
scripts/                  launch, verify, acquire and report
scripts/research/         optional historical baseline tools
docs/                     simple guide, scope and original specification
reports/                  measured results; logs/ and archive/ separate history
data/raw/                 original recordings, not committed
data/manifests/           source URLs, permissions and hashes
artifacts/                derived replay tables and exports, not committed
```

The original larger specification is preserved at [docs/reference/GNSS_Shield_Project_Plan.md](docs/reference/GNSS_Shield_Project_Plan.md). The maintained build follows the user's later request to simplify around working features.
