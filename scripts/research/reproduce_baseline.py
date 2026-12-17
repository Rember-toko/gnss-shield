"""Run the pinned upstream without modifying it; keep synthetic/hybrid provenance."""
import sys
import json
from pathlib import Path
from dataclasses import asdict
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'upstream/gnss-integrity/src'))
from gnss_integrity.pipeline import PipelineConfig, run_pipeline, make_plot
from gnss_integrity.detect import isolation_forest as det


def run():
    from gnss_shield.evaluate import write_json
    root=ROOT/'upstream/gnss-integrity/data/texbat'
    clean=det.load_feature_csv(root/'cleanStatic/features.csv')
    detector=det.train_detector([clean],contamination=.05)
    recorded=[]
    for name in ('ds2','ds3','ds7'):
        frame=det.load_feature_csv(root/name/'features.csv')
        result=asdict(det.evaluate_scenario(detector,frame,name))
        dt=float(np.median(np.diff(frame.fix_time)))
        result['epoch_period_s']=dt
        result['detection_latency_s']=None if result['detection_latency_epochs'] is None else dt*result['detection_latency_epochs']
        result['provenance']='recorded-derived; lineage not independently re-extracted from raw TEXBAT'
        recorded.append(result)
    hybrid=[]
    out=ROOT/'artifacts/baseline'; out.mkdir(parents=True,exist_ok=True)
    for name in ('ds2','ds7'):
        for bounded in (False,True):
            cfg=PipelineConfig(scenario=name,clean_csv=str(root/'cleanStatic/features.csv'),data_root=str(root),attack_duration_s=25 if bounded else None)
            result=run_pipeline(cfg)
            hybrid.append(dict(provenance='hybrid_replay',config=asdict(cfg),metrics=result.metrics))
            make_plot(result,str(out/f'{name}-{bounded}.png'))
    write_json(ROOT/'reports/baseline_recorded.json',recorded)
    write_json(ROOT/'reports/baseline_hybrid.json',hybrid)
    return dict(recorded=recorded,hybrid=hybrid)

if __name__=='__main__':
    run()
