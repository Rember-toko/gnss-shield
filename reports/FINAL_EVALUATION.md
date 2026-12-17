# GNSS Shield — current build

The simplified local system is functional: repeatable synthetic navigation, actual digital I/Q processing, recorded GNSS/IMU replay, uncertainty/decision views and a one-click launcher. Real protection remains experimental and can fail; this is a research/demo tool, not a certified navigation product.

Start with **start-mission-control.bat**. New installations use **setup.bat**. Read [the simple guide](../docs/SYSTEM_GUIDE.md), [change log](../CHANGELOG.md) and [cleanup assessment](../docs/BUILD_SCOPE.md).

## Measured evidence

- Core regression suite: **62 tests passed**; verification.json and logs/shield-tests.txt contain current checks.
- Synthetic comparison artifacts retain 90 scenario/condition runs with five paired trajectory seeds per stratum. Protection is worse in **3 of 18** scenario/condition mean comparisons; details remain in synthetic_results.json and synthetic_summary.csv. More correlated windows are not more independent evidence.
- [Detection revision and paired legacy comparison](DETECTION_REVIEW.md): fresh seeds 410–414 show lower average position error and fewer false alarms, with substantially lower fault-epoch recall. This trade-off does not establish stronger spoofing detection.
- Recorded inputs: 132.4 MB, 314,194 IMU samples, 787 reference epochs; checksums verified. See [source/format audit](REAL_SESSION_VALIDATION.md).
- [Real fusion comparison](REAL_FUSION.md): ordinary fusion on the alternate F9P has about 4m horizontal RMSE in the suffix. Shield worsens that result and can diverge badly on the degraded receivers. Every failure remains in real_fusion.json; unusable predictions are flagged rather than hidden.
- Digital I/Q: deterministic C/A fixture supports real PSD/correlation without upstream installs; the separately acquired TEXBAT excerpt remains usable. This branch does not decode samples into navigation positions.
- Historical unchanged upstream comparisons, original notices and license records are retained as optional research evidence. They are not startup dependencies.

## Scope and limits

The original larger specification is preserved under docs/reference. The user's simplification request narrows the maintained application to the working paths above. Full software receivers, deep learning, generic multi-dataset frameworks, mandatory external simulator adapters and a new full 3D attitude estimator are outside this build. This removes unfinished promises rather than labelling them complete.

No real spoofing-positive positioning experiment, independent-drive generalization, certified protection bounds or guaranteed recovery has been established. Coordinate convention, lever-arm and sensor-noise assumptions are stated in the recorded report. Desktop and narrow-viewport browser checks are documented in docs/MISSION_CONTROL.md. Streamlit AppTest covers receiver and policy changes.
