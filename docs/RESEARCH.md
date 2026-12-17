# Optional research reproduction

Normal setup/start/check requires no upstream source checkout. Historical source pins, MIT notices and measured baseline results remain available for inspection.

To recreate the unchanged X3I baseline or optional NEMESIS signal adapter:

```powershell
python scripts/research/bootstrap_upstream.py
.venv\Scripts\python -m pip install --no-deps -e upstream/gnss-integrity -e upstream/nemesis-gnss-sim
.venv\Scripts\python -m gnss_shield.cli baseline reproduce
.venv\Scripts\python -m gnss_shield.cli iq features --engine nemesis --window-ms 20
```

This is explicit network/setup work. The baseline uses recorded-derived features plus a synthetic trajectory and is not an identical-input real-drive protection benchmark. Do not combine its numbers with recorded UrbanNav errors.

`upstream-lock.json` pins the two reproducible optional projects. The original four-project audit and source inventory are retained in reports/archive; original notices remain in reports/licenses. The dependency audit records what was removed from normal setup.

UrbanNav is pinned at e53717a40c94803cd479a140433f6d803b1a0876; its original notice and selected source documents are retained under reports/real_session_audit. Its README explicitly covers linked dataset files with MIT. TEXBAT terms are separate: research use is allowed and redistribution is discouraged. Raw inputs remain local and excluded from Git.

The core GPS C/A code implementation follows the same public signal definition and shift-register method as NEMESIS; its MIT notice is retained. The built-in single-PRN fixture is deliberately described as a signal-analysis fixture, not a full constellation/PVT simulator.

The first implementation's source probes and scripts are archived as text under reports/archive/source. They are evidence of earlier work, not supported runtime commands.
