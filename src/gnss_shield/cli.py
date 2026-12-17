"""Uniform local entry point. All network work is explicit under data fetch."""
import argparse
from pathlib import Path
import importlib
import json
import subprocess
import sys
import yaml


def output(value):
    from .evaluate import write_json
    write_json('artifacts/last-command.json',value)
    print(Path('artifacts/last-command.json').read_text())


def main():
    p=argparse.ArgumentParser(description='GNSS Shield offline integrity laboratory')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor')
    sub.add_parser('dashboard')
    b=sub.add_parser('baseline'); b.add_argument('operation',choices=['reproduce'])
    sub.add_parser('train',help='fit and independently calibrate the synthetic detector')
    e=sub.add_parser('evaluate'); e.add_argument('--suite',choices=['smoke','synthetic','recorded','full'],default='smoke')
    s=sub.add_parser('simulate'); s.add_argument('--config'); s.add_argument('--family',default='recovery'); s.add_argument('--seed',type=int,default=42)
    iq=sub.add_parser('iq'); iq.add_argument('operation',choices=['inspect','features']); iq.add_argument('--source',choices=['synthetic','texbat'],default='synthetic'); iq.add_argument('--window-ms',type=float,default=20); iq.add_argument('--engine',choices=['fixture','nemesis'],default='fixture')
    d=sub.add_parser('data'); d.add_argument('operation',choices=['list','inspect','fetch','verify','preprocess','stats']); d.add_argument('--source',default='texbat'); d.add_argument('--budget-gb',type=float,default=.5); d.add_argument('--subset',default='cleanStatic'); d.add_argument('--window-ms',type=float,default=20); d.add_argument('--start-s',type=float,default=0); d.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    if a.command=='doctor':
        results={}
        for name in ('numpy','scipy','pandas','sklearn','pyarrow','streamlit','plotly','pynmea2'):
            try:
                mod=importlib.import_module(name); results[name]=dict(status='ok',version=getattr(mod,'__version__','upstream pin'))
            except Exception as exc: results[name]=dict(status='unavailable',error=str(exc))
        output(results)
        if any(r['status']!='ok' for r in results.values()): sys.exit(1)
    elif a.command=='dashboard':
        app=Path(__file__).with_name('app.py')
        subprocess.run([sys.executable,'-m','streamlit','run',str(app),'--server.address','127.0.0.1','--browser.gatherUsageStats','false'],check=True)
    elif a.command=='baseline':
        import runpy
        if not Path('upstream/gnss-integrity').exists():
            print('Optional research baseline is not installed. See docs/RESEARCH.md.'); return
        runpy.run_path('scripts/research/reproduce_baseline.py',run_name='__main__')
        print('Reports: reports/baseline_recorded.json and baseline_hybrid.json')
    elif a.command=='train':
        from .evaluate import fit_default
        model=fit_default(); output(dict(status='fitted_and_clean_calibrated',threshold=model.threshold,train_groups=model.train_groups,calibration_groups=model.calibration_groups))
    elif a.command=='simulate':
        if a.config:
            from .generator import stream_generate
            output(stream_generate(yaml.safe_load(Path(a.config).read_text(encoding='utf-8-sig'))))
        else:
            from .evaluate import experiment
            r,*_=experiment(a.family,a.seed,export='artifacts/demo'); output(r)
    elif a.command=='evaluate':
        from .evaluate import suite
        if a.suite in ('smoke','synthetic','full'):
            df=suite(smoke=a.suite=='smoke'); print(df.groupby('mode').rmse_m.mean().to_string())
        if a.suite in ('recorded','full'):
            from .sources import recorded_iq_report
            records=recorded_iq_report()
            if not records: print('SKIPPED: dataset missing; run data fetch --source texbat --budget-gb 0.01')
            if Path('data/manifests/urbannav-medium.json').exists():
                from .recorded import audit_session
                from .fusion import evaluate_recorded
                audit_session(); real=evaluate_recorded()
                output({name:{method:value['test_after_prefix']['horizontal_rmse_m'] for method,value in row['metrics'].items()} for name,row in real['receivers'].items()})
                print('Recorded replay complete. Shield is experimental; failures and validity limits are retained in reports/real_fusion.json.')
            else:
                print('SKIPPED: real paired GNSS/IMU navigation dataset missing; see configs/sources.yaml acquisition links')
    elif a.command=='iq':
        from .iq import generated_window,features,acquire
        if a.source=='texbat':
            from .sources import recorded_iq_report
            output(recorded_iq_report())
        else:
            iq,fmt,obs=generated_window(a.window_ms,engine=a.engine); result=features(iq,fmt.sample_rate_hz)
            acquisition=acquire(iq,fmt.sample_rate_hz,obs[0].prn)
            import numpy as np
            Path('artifacts/iq').mkdir(parents=True,exist_ok=True)
            np.savez_compressed('artifacts/iq/analysis.npz',iq=iq,**result,correlation=acquisition.pop('correlation'))
            output(dict(engine=a.engine,format=vars(fmt),features={k:v for k,v in result.items() if k not in ('frequency_hz','psd')},acquisition=acquisition))
    elif a.command=='data':
        from .sources import registry,verify,fetch_texbat,recorded_iq_report
        if a.source=='urbannav' and a.operation in ('fetch','preprocess'):
            if a.operation=='fetch':
                if a.dry_run:
                    output(dict(source='UrbanNav-HK-Medium-Urban-1',required_archive_bytes=132403880,
                                cap_bytes=500000000,roles=['GNSS observations/NMEA archive','IMU CSV','reference truth'],
                                instructions='python scripts/fetch_urbannav.py; no ROS bag required'))
                else:
                    if a.budget_gb<.5: p.error('UrbanNav acquisition requires its documented 0.5 GB storage ceiling; use --budget-gb 0.5')
                    subprocess.run([sys.executable,'scripts/fetch_urbannav.py'],check=True)
            else:
                from .recorded import audit_session
                output(audit_session())
            return
        if a.operation=='list': output(registry())
        elif a.operation=='inspect': output(registry()[a.source])
        elif a.operation=='verify':
            results=verify(); output(results)
            if any(not r['valid'] for r in results): sys.exit(1)
        elif a.operation=='fetch':
            if a.source!='texbat':
                print(f'SKIPPED: direct-download adapter unavailable; review {registry()[a.source]["homepage"]}')
                return
            output(fetch_texbat(a.subset,a.budget_gb,a.window_ms,a.start_s,a.dry_run))
        elif a.operation=='preprocess': output(recorded_iq_report())
        elif a.operation=='stats': output(dict(manifests=[str(x) for x in Path('data/manifests').glob('*.json')],cache_bytes=sum(p.stat().st_size for p in Path('data/raw').rglob('*') if p.is_file())))

if __name__=='__main__': main()
