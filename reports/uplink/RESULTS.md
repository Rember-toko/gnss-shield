# Satellite Shield synthetic study

Five paired seeds (1901–1905) per condition. Each run offered 12 eligible commands. Percentages are descriptive over this synthetic scenario set.

| Scenario | Scheduler | Link | Delivered | Disallowed executions | Verification attempts per run |
| --- | --- | --- | --- | --- | --- |
| clean | conventional | Fixed | 60/60 (100.0%) | 0 | 12.0 |
| clean | conventional | Hopping | 60/60 (100.0%) | 0 | 12.0 |
| clean | candidate | Fixed | 60/60 (100.0%) | 0 | 12.0 |
| clean | candidate | Hopping | 60/60 (100.0%) | 0 | 12.0 |
| flood | conventional | Fixed | 0/60 (0.0%) | 0 | 48.0 |
| flood | conventional | Hopping | 0/60 (0.0%) | 0 | 40.8 |
| flood | candidate | Fixed | 60/60 (100.0%) | 0 | 48.0 |
| flood | candidate | Hopping | 60/60 (100.0%) | 0 | 48.0 |
| matched_flood | conventional | Fixed | 21/60 (35.0%) | 0 | 48.0 |
| matched_flood | conventional | Hopping | 18/60 (30.0%) | 0 | 37.6 |
| matched_flood | candidate | Fixed | 23/60 (38.3%) | 0 | 48.0 |
| matched_flood | candidate | Hopping | 18/60 (30.0%) | 0 | 39.2 |
| narrowband | conventional | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| narrowband | conventional | Hopping | 43/60 (71.7%) | 0 | 8.6 |
| narrowband | candidate | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| narrowband | candidate | Hopping | 43/60 (71.7%) | 0 | 8.6 |
| partial_band | conventional | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| partial_band | conventional | Hopping | 26/60 (43.3%) | 0 | 5.2 |
| partial_band | candidate | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| partial_band | candidate | Hopping | 26/60 (43.3%) | 0 | 5.2 |
| broadband | conventional | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| broadband | conventional | Hopping | 0/60 (0.0%) | 0 | 0.0 |
| broadband | candidate | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| broadband | candidate | Hopping | 0/60 (0.0%) | 0 | 0.0 |
| combined | conventional | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| combined | conventional | Hopping | 0/60 (0.0%) | 0 | 35.2 |
| combined | candidate | Fixed | 0/60 (0.0%) | 0 | 0.0 |
| combined | candidate | Hopping | 39/60 (65.0%) | 0 | 41.6 |

Paired differences in delivery percentage points. Ranges describe the five individual seed differences.

| Scenario | Comparison | Mean | Seed range |
| --- | --- | --- | --- |
| clean | Scheduler at fixed frequency | +0.0 | +0.0 to +0.0 |
| clean | Hopping with conventional scheduling | +0.0 | +0.0 to +0.0 |
| clean | Integrated vs. conventional fixed | +0.0 | +0.0 to +0.0 |
| flood | Scheduler at fixed frequency | +100.0 | +100.0 to +100.0 |
| flood | Hopping with conventional scheduling | +0.0 | +0.0 to +0.0 |
| flood | Integrated vs. conventional fixed | +100.0 | +100.0 to +100.0 |
| matched_flood | Scheduler at fixed frequency | +3.3 | -8.3 to +16.7 |
| matched_flood | Hopping with conventional scheduling | -5.0 | -16.7 to +8.3 |
| matched_flood | Integrated vs. conventional fixed | -5.0 | -16.7 to +16.7 |
| narrowband | Scheduler at fixed frequency | +0.0 | +0.0 to +0.0 |
| narrowband | Hopping with conventional scheduling | +71.7 | +16.7 to +91.7 |
| narrowband | Integrated vs. conventional fixed | +71.7 | +16.7 to +91.7 |
| partial_band | Scheduler at fixed frequency | +0.0 | +0.0 to +0.0 |
| partial_band | Hopping with conventional scheduling | +43.3 | +25.0 to +75.0 |
| partial_band | Integrated vs. conventional fixed | +43.3 | +25.0 to +75.0 |
| broadband | Scheduler at fixed frequency | +0.0 | +0.0 to +0.0 |
| broadband | Hopping with conventional scheduling | +0.0 | +0.0 to +0.0 |
| broadband | Integrated vs. conventional fixed | +0.0 | +0.0 to +0.0 |
| combined | Scheduler at fixed frequency | +0.0 | +0.0 to +0.0 |
| combined | Hopping with conventional scheduling | +0.0 | +0.0 to +0.0 |
| combined | Integrated vs. conventional fixed | +65.0 | +16.7 to +83.3 |

Single-seed diagnostic cases:

- **tamper_replay** — COMMAND_EXECUTED: 24, REPLAY_REJECTED: 23, AUTH_FAILED: 23
- **unsafe_commands** — PERMISSION_DENIED: 8, INTERLOCK_BLOCKED: 8, COMMAND_EXECUTED: 8
- **collision** — COMMAND_EXECUTED: 12, AUTH_FAILED: 12
- **clock_drift** — COMMAND_EXECUTED: 12, PREAMBLE_NOT_ACQUIRED: 11, DECODE_LENGTH_FAILED: 1
- **benign_drift** — COMMAND_EXECUTED: 24

Flood tests offer independently decoded sample windows as a batch to the queue. Collision tests mix two signals in the same window. Queue latency is measured in simulation epochs. Standard flood fixtures offer the legitimate frame last and give invalid frames different carrier offsets. Matched flood shuffles arrival order and uses the same injected carrier offset for all frames. Interference tests use fixed total interference power and up to eight channel frequencies. These modeling choices limit generalization. The JSON export contains individual verdicts, configuration hashes, evaluator data and host runtime.
