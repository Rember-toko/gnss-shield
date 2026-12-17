"""Run a paired synthetic study and generate a reproducible Markdown report."""
from collections import defaultdict
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from gnss_shield.uplink.contracts import Config
from gnss_shield.uplink.experiment import compare, exportable, run


def main():
    root = Path(__file__).resolve().parents[1]
    output = root / 'artifacts/uplink/study.json'
    report = root / 'reports/uplink/RESULTS.md'
    groups = defaultdict(list)
    runs = []
    for seed in (1901, 1902, 1903, 1904, 1905):
        base = Config(duration_s=6, seed=seed, flood_per_slot=10, queue_size=8)
        for scenario in ('clean', 'flood', 'matched_flood', 'narrowband', 'partial_band',
                         'broadband', 'combined'):
            for result in compare(replace(base, scenario=scenario)):
                config = result['config']
                groups[scenario, config['policy'], config['hopping']].append(result['metrics'])
                runs.append(exportable(result))
    diagnostics = {}
    for scenario in ('tamper_replay', 'unsafe_commands', 'collision', 'clock_drift', 'benign_drift'):
        result = run(Config(scenario=scenario), capture=False)
        diagnostics[scenario] = result['metrics']['verdicts']
        runs.append(exportable(result))
    lines = ['# Satellite Shield synthetic study', '',
             'Five paired seeds (1901–1905) per condition. Each run offered 12 eligible commands. '
             'Percentages are descriptive over this synthetic scenario set.', '',
             '| Scenario | Scheduler | Link | Delivered | Disallowed executions | Verification attempts per run |',
             '| --- | --- | --- | --- | --- | --- |']
    for (scenario, policy, hopping), metrics in groups.items():
        delivered = sum(m['delivered'] for m in metrics)
        generated = sum(m['generated'] for m in metrics)
        unsafe = sum(m['unauthorized_executions'] for m in metrics)
        cost = np.mean([m['verification_attempts'] for m in metrics])
        lines.append(f'| {scenario} | {policy} | {"Hopping" if hopping else "Fixed"} | '
                     f'{delivered}/{generated} ({delivered/generated:.1%}) | {unsafe} | {cost:.1f} |')
    lines.extend(['', 'Paired differences in delivery percentage points. Ranges describe the '
                       'five individual seed differences.', '',
                  '| Scenario | Comparison | Mean | Seed range |', '| --- | --- | --- | --- |'])
    for scenario in dict.fromkeys(key[0] for key in groups):
        for label, baseline, candidate in (
                ('Scheduler at fixed frequency', ('conventional', False), ('candidate', False)),
                ('Hopping with conventional scheduling', ('conventional', False), ('conventional', True)),
                ('Integrated vs. conventional fixed', ('conventional', False), ('candidate', True))):
            delta = [100 * (b['delivery_fraction'] - a['delivery_fraction'])
                     for a, b in zip(groups[scenario, *baseline], groups[scenario, *candidate])]
            lines.append(f'| {scenario} | {label} | {np.mean(delta):+.1f} | {min(delta):+.1f} to {max(delta):+.1f} |')
    lines.extend(['', 'Single-seed diagnostic cases:', ''])
    for scenario, verdicts in diagnostics.items():
        lines.append(f'- **{scenario}** — ' + ', '.join(f'{label}: {count}' for label, count in verdicts.items()))
    lines.extend(['', 'Flood tests offer independently decoded sample windows as a batch to the queue. '
                       'Collision tests mix two signals in the same window. Queue latency is measured in '
                       'simulation epochs. Standard flood fixtures offer the legitimate frame last and give '
                       'invalid frames different carrier offsets. Matched flood shuffles arrival order and '
                       'uses the same injected carrier offset for all frames. '
                       'Interference tests use fixed total interference power and up to eight channel frequencies. '
                       'These modeling choices limit generalization. The JSON export contains individual verdicts, '
                       'configuration hashes, evaluator data and host runtime.', ''])
    output.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(runs, allow_nan=False), encoding='utf-8')
    report.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {len(runs)} runs to {output} and {report}')


if __name__ == '__main__':
    main()
