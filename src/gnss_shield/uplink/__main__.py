"""Local command-line entry point for Satellite Shield."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

import yaml

from .contracts import Config, SCENARIOS
from .experiment import compare, exportable, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('run', 'compare', 'dashboard'))
    parser.add_argument('--config', type=Path)
    parser.add_argument('--scenario', choices=SCENARIOS)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--port', type=int, default=8502)
    args = parser.parse_args()
    if args.action == 'dashboard':
        print(f'Satellite Shield is available at http://127.0.0.1:{args.port}', flush=True)
        return subprocess.call([sys.executable, '-m', 'streamlit', 'run',
                                str(Path(__file__).with_name('app.py')),
                                '--server.address', '127.0.0.1', '--server.port', str(args.port),
                                '--browser.gatherUsageStats', 'false'])
    try:
        config = Config(**(yaml.safe_load(args.config.read_text(encoding='utf-8')) or {})) if args.config else Config()
        config = replace(config, **{key: getattr(args, key) for key in ('seed', 'scenario')
                                   if getattr(args, key) is not None})
    except (TypeError, ValueError, OSError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    runs = list(compare(config)) if args.action == 'compare' else [run(config, capture=False)]
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps([exportable(r) for r in runs], indent=2, allow_nan=False),
                            encoding='utf-8')
    print(json.dumps([{'policy': r['config']['policy'], 'hopping': r['config']['hopping'],
                       **r['metrics']} for r in runs], indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
