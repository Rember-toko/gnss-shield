# Satellite Shield uplink laboratory

Run `start-mission-control.bat`, open http://127.0.0.1:8503 and select **Command uplink**. Choose an experiment, set severity where available, and select **Run comparison**. Both receivers use the same seed and traffic. Each run starts with the payload disabled and the virtual spacecraft in SAFE mode.

1. **Clean link** checks whether both receivers deliver all eligible commands.
2. **Command verification** counts authentication failures, rejected replays and executed commands. **Command permissions** exercises permission and spacecraft-state checks with authenticated inputs.
3. **Flooding** gives transmitters the same carrier offset and shuffles arrivals. Both receivers use a fixed link, so the comparison isolates scheduling.
4. **Narrowband interference** and **Broadband interference** compare fixed frequency with hopping, using the same scheduler on both sides.
5. **Combined stress** changes both defenses together and holds extra frame count constant as interference changes. This fixture uses distinct carrier offsets for the extra frames.

The main result shows legitimate delivery and where eligible commands were lost. **Run severity sweep** measures six levels with three paired seeds each. Each point summarizes 18 eligible commands per receiver. This short exploratory sweep complements the larger study below. **Technical details** contains I/Q, spectrum, verdicts, queue traces, state, evaluator annotations and a JSON download. The CLI retains the full scenario list and four configuration comparison.

```powershell
.venv\Scripts\python -m gnss_shield.uplink run --scenario tamper_replay
.venv\Scripts\python -m gnss_shield.uplink compare --config configs/uplink/demo.yaml --out artifacts/uplink/comparison.json
.venv\Scripts\python scripts/report.py --uplink
.venv\Scripts\python scripts/check.py
```

The modem generates 2,400-symbol/s BPSK sampled at 38,400 samples/s. The receiver selects a channel, estimates residual carrier from samples and uses a public preamble to acquire timing. AES-GCM authenticates the encrypted payload and header. The receiver commits freshness after a valid tag, and command permissions and interlocks protect execution. Successful acknowledgments bind the station, session and sequence. Keys derive from public demonstration seeds within disposable virtual worlds.

Flood stress uses multiple independent I/Q windows per scheduler epoch, with a separate collision scenario that sums waveforms in the same window. Reported simulated latency is queue time. Physical propagation, clock effects and the virtual processor are simplified. The scheduler computes a carrier consistency score and reserves the first verification opportunity each epoch for the oldest frame. Synthetic flood carrier offsets are configured to vary from the authorized transmitter, which can favor this score. Hopping also consumes a wider set of channel frequencies than a fixed link. Interpret gains within the reported conditions.

Supported scope includes sample level runs, synthetic scenarios, in-memory replay snapshot/restore and bounded reacquisition. The proposed calibrated large-scale event model, durable flight session storage, full RF front-end model and protocol conformance are outside the implemented scope. The [study report](../reports/uplink/RESULTS.md) provides paired measurements. [Research references](SATELLITE_UPLINK_RESEARCH.md) and the [implementation plan](SATELLITE_SHIELD_BUILD_PLAN.md) document the original design.
