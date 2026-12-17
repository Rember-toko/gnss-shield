# Detection and depiction review

## Decision and measured trade-off

Keep a small confirmation rule and explicit missing-evidence handling. Do not claim stronger spoofing recognition: lower false alarms and position error come with lower fault-epoch recall. The legacy policy is retained in research comparisons, without adding another everyday UI option.

Rules were chosen after reviewing the earlier seed-42 and recorded failures, then frozen before fresh synthetic seeds 410–414: 9 families × 2 conditions × 5 seeds = 90 paired runs. No tuning followed these results. Training seeds 100–107 and calibration 200–204 remain separate. The recorded drive has already been inspected; its suffix is not an independent holdout.

| Policy | Mean run RMSE m | Pooled clean-epoch FPR | Pooled fault-epoch recall | Missed fault events |
| --- | --- | --- | --- | --- |
| legacy_shield | 15.683 | 27.9% | 74.0% | 10 |
| hybrid_shield | 14.915 | 22.6% | 45.2% | 10 |

The total recall above mixes response changes with status semantics: legacy prolonged dropout stays DEGRADED (counted positive), while revised stale dropout becomes UNKNOWN (not a spoofing alert). For a comparison restricted to epochs with GNSS fixes available:

| Policy | GNSS-present clean-epoch FPR | GNSS-present fault-epoch recall |
| --- | --- | --- |
| legacy_shield | 27.9% | 70.9% |
| hybrid_shield | 22.6% | 42.9% |

Revised RMSE is better in 13, unchanged in 71, and worse in 6 of 90 runs. These descriptive synthetic results are not field validation. Recall includes declared navigation, signal-quality and dropout faults; it is not a confirmed-spoofing recognition rate. Flags count SUSPECT/REJECT/DEGRADED, plus UNKNOWN with actual navigation-anomaly evidence; missing information alone is not a positive spoofing decision. Recovery status remains excluded, consistently for both policies. Full errors include unusable predictions.

Recorded suffix horizontal RMSE:

| Receiver | Legacy Shield m | Revised Shield m |
| --- | --- | --- |
| ublox.m8t.GC | 8577.453 | 8288.501 |
| ublox.f9p.splitter | 4.475 | 4.475 |
| ublox.f9p | 430.226 | 430.226 |

The M8T result remains catastrophic. The nominal alternate F9P and standalone F9P results do not improve. No reliable real protection gain is demonstrated.

## Small runtime changes

- A first moderate motion disagreement (13.815 < normalized innovation < 100) cautiously downweights GNSS; a second consecutive disagreement rejects it. Extreme innovation (>=100) or an unresolved range-consistency fault rejects immediately. These are engineering thresholds, not calibrated attack probabilities.
- With missing IMU evidence, the system reports UNKNOWN and cautiously uses GNSS instead of claiming an independent motion check. The position is marked unusable. Existing five-fix recovery and 25m discrepancy checks remain.
- More than 30 seconds without an update, or modeled horizontal sigma above 50m, marks the position unusable. The unknown state and the dotted track expose that loss of service; all raw errors remain scored.

## Depiction and removed overkill

The monochrome UI and collapsible left panel remain. Colored tracks retain distinct line styles. Replay now explains each available check with measured value and threshold, shows a modeled 95% position ellipse, shades evaluator-only injected faults, and summarizes response latency, missed events and false alarms. An unavailable position has no confident current-position marker. Recorded replay explicitly marks absent satellite-residual/ML evidence as unavailable. Checks are not summed into a made-up probability or treated as independent votes.

Dropped a scalar cumulative-NIS candidate before shipping: g=max(0,g+min(NIS,20)-3), threshold 8. In the seed-42 development probe it failed to alarm during the gradual fault and also alarmed on benign urban multipath. No new detector package, deep model, receiver stack or path planner was added.

## Research grounding and gaps

[Kujur, Khanafseh and Pervan, Optimal INS Monitor for GNSS Spoofer Tracking Error Detection](https://rosap.ntl.bts.gov/view/dot/79801), DOI 10.33012/navi.629, studies accumulated innovation monitoring with a richer position-domain method. It motivated reviewing temporal evidence; the small rule here does not reproduce that method or inherit its performance claims. The ROSAP metadata was accessible; a separate PMC lead at https://pmc.ncbi.nlm.nih.gov/articles/PMC7454987/ was blocked and was not used as evidence.

Remaining gaps: weak/coherent slow spoofing can evade checks; badly drifting IMU can reject good GNSS; modeled covariance can be overconfident; no authenticated external positioning, real spoofing-positive trial, independent drive or guaranteed rerouting exists. This is anomaly detection and navigation mitigation, not a security protocol or production integrity solution.
