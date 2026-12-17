"""Shared-input comparisons, session-separated fitting and reproducible reports."""
from pathlib import Path
import json
import time
import hashlib
import joblib
import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score
from .sim import generate, FAMILIES
from .nav import InertialFilter
from .detect import DEFAULT_MOTION_NIS_LIMIT, observations, train_model, Policy, EvidencePolicy

MODES=('unprotected_fusion','statistics_only','ml_only','hybrid_shield','legacy_shield','no_imu_gate','no_smoothing','fixed_covariance','oracle_reference')


def write_json(path, value):
    def clean(v):
        if isinstance(v,dict): return {str(k):clean(x) for k,x in v.items()}
        if isinstance(v,(list,tuple,np.ndarray)): return [clean(x) for x in v]
        if isinstance(v,np.integer): return int(v)
        if isinstance(v,(float,np.floating)): return float(v) if np.isfinite(v) else None
        if isinstance(v,np.bool_): return bool(v)
        return v
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(clean(value),indent=2,allow_nan=False),encoding='utf-8')


def fit_default(path='models/hybrid.joblib'):
    train_seeds=tuple(range(100,108)); cal_seeds=tuple(range(200,205))
    # Entire independently seeded trajectories, never adjacent random windows.
    train=[observations(generate('clean_clear_sky',s)[0])['features'] for s in train_seeds]
    cal=[observations(generate('clean_clear_sky',s)[0])['features'] for s in cal_seeds]
    model=train_model(train,cal,train_seeds,cal_seeds)
    Path(path).parent.mkdir(parents=True,exist_ok=True); joblib.dump(model,path)
    write_json('reports/model_provenance.json',dict(features=model.feature_names,train_groups=train_seeds,calibration_groups=cal_seeds,target_clean_epoch_fpr=.01,threshold=model.threshold,raw_iq_features_used=False))
    return model


def get_model():
    return joblib.load('models/hybrid.joblib') if Path('models/hybrid.joblib').exists() else fit_default()


def run_filter(m,obs,model,mode,oracle_annotations=None, *, motion_nis_limit=DEFAULT_MOTION_NIS_LIMIT):
    """Runtime path has no truth object; oracle labels enter only explicit reference."""
    if mode not in MODES: raise ValueError('unknown policy')
    if mode=='oracle_reference' and oracle_annotations is None: raise ValueError('oracle is evaluator-only')
    scores=model.scores(obs['features'])
    n=len(m.t); track=np.full((n,2),np.nan); cov=np.full((n,2,2),np.nan)
    rows=[]; filt=None; last_update=None
    policy=(EvidencePolicy(motion_nis_limit=motion_nis_limit) if mode=='hybrid_shield'
            else Policy(smoothing=mode!='no_smoothing', motion_nis_limit=motion_nis_limit))
    use_fde=mode not in ('unprotected_fusion','ml_only','oracle_reference')
    fixes=obs['fde_fixes'] if use_fde else obs['fixes']
    covs=obs['fde_cov'] if use_fde else obs['cov']
    for i,t in enumerate(m.t):
        available=np.isfinite(fixes[i]).all() and np.isfinite(covs[i]).all()
        if filt is None:
            if not available:
                rows.append(dict(t_rel_s=t,status='UNKNOWN',action='PREDICT_ONLY',nis=np.nan,
                                 trust=np.nan,evidence='initial fix unavailable',uncertainty_valid=False,
                                 gnss_available=False,imu_available=bool(np.isfinite(m.accel_body_m_s2[i]).all()),
                                 anomaly_flag=False,position_usable=False)); continue
            filt=InertialFilter(fixes[i],covs[i])
        imu_valid=True
        if i>0: imu_valid=filt.predict(float(t-m.t[i-1]),m.accel_body_m_s2[i],m.yaw_rate_rad_s[i])
        nis=filt.innovation(fixes[i],covs[i])[1] if available else None
        coast=float(t-last_update) if last_update is not None else 0.
        res_bad=obs['dof'][i]>0 and obs['residual'][i]>chi2.ppf(.999,obs['dof'][i]) and obs['excluded'][i]<0
        ml_bad=np.isfinite(scores[i]) and scores[i]>model.threshold
        if mode=='oracle_reference':
            decision=policy.decide(available,None,bool(oracle_annotations[i]),False,imu_valid)
        elif mode=='unprotected_fusion':
            decision=policy.decide(available,None,False,False,imu_valid)
        else:
            decision=policy.decide(available,nis if mode not in ('ml_only','no_imu_gate') else None,
                                   res_bad if mode!='ml_only' else False,
                                   ml_bad if mode!='statistics_only' else False,imu_valid,
                                   float(np.linalg.norm(fixes[i]-filt.x[:2])) if available and mode not in ('ml_only','no_imu_gate') else None,
                                   bool(use_fde and obs['excluded'][i]>=0),
                                   **(dict(coast_s=coast) if mode=='hybrid_shield' else {}))
        if available and decision.action in ('ACCEPT_GNSS','DOWNWEIGHT_GNSS'):
            scale=1. if mode=='fixed_covariance' else 1/max(decision.trust or .05,.05)
            filt.update(fixes[i],covs[i]*scale)
            last_update=float(t)
        track[i]=filt.x[:2]; cov[i]=filt.p[:2,:2]
        coast_after=float(t-last_update) if last_update is not None else 0.
        sigma=float(np.sqrt(np.trace(filt.p[:2,:2])))
        anomaly=(decision.status in ('SUSPECT','REJECT','DEGRADED') or
                 (decision.status=='UNKNOWN' and any('navigation_anomaly' in x for x in decision.evidence)))
        rows.append(dict(t_rel_s=t,status=decision.status,action=decision.action,nis=nis,
                         trust=decision.trust,evidence='; '.join(decision.evidence),uncertainty_valid=decision.uncertainty_valid,
                         gnss_available=available,imu_available=imu_valid,nis_limit=policy.motion_nis_limit,
                         residual_statistic=obs['residual'][i],residual_dof=int(obs['dof'][i]),
                         residual_limit=float(chi2.ppf(.999,obs['dof'][i])) if obs['dof'][i]>0 else np.nan,
                         satellite_excluded=int(obs['excluded'][i]),ml_score=scores[i],ml_limit=model.threshold,
                         coast_s=coast_after,position_sigma_m=sigma,anomaly_flag=anomaly,
                         position_usable=decision.uncertainty_valid and coast_after<=30 and sigma<=50))
    return track,cov,pd.DataFrame(rows),scores


def detection_metrics(labels,flags,t,scores=None):
    labels=np.asarray(labels,bool); flags=np.asarray(flags,bool)
    cm=confusion_matrix(labels,flags,labels=[False,True]); tn,fp,fn,tp=cm.ravel()
    onset=np.flatnonzero(labels & ~np.r_[False,labels[:-1]])
    delays=[]; missed=0
    for start in onset:
        end=start
        while end<len(labels) and labels[end]: end+=1
        hits=np.flatnonzero(flags[start:end])
        if len(hits): delays.append(float(t[start+hits[0]]-t[start]))
        else: missed+=1
    seconds=float(np.sum(np.diff(t,append=t[-1]+np.median(np.diff(t)))[~labels]))
    out=dict(confusion_matrix=cm.tolist(),precision=precision_score(labels,flags,zero_division=0),recall=recall_score(labels,flags,zero_division=0),f1=f1_score(labels,flags,zero_division=0),clean_epoch_fpr=fp/max(tn+fp,1),false_alarm_epochs_per_clean_hour=fp/max(seconds,1)*3600,session_false_alarm=bool(fp),latency_s=delays,missed_events=missed,latency_median_s=float(np.median(delays)) if delays else None)
    if scores is not None:
        good=np.isfinite(scores)
        if len(np.unique(labels[good]))==2:
            out.update(roc_auc=float(roc_auc_score(labels[good],scores[good])),pr_auc=float(average_precision_score(labels[good],scores[good])))
    return out


def position_metrics(track,truth,cov=None):
    error=np.linalg.norm(track-truth[:,:2],axis=1); good=np.isfinite(error)
    if not good.any(): return dict(status='unavailable')
    out=dict(horizontal_rmse_m=float(np.sqrt(np.mean(error[good]**2))),median_m=float(np.median(error[good])),p95_m=float(np.quantile(error[good],.95)),max_m=float(np.max(error[good])),error_area_m_s=float(np.sum(error[good])),available_epochs=int(good.sum()),position_3d='unavailable: planar navigation filter')
    if cov is not None:
        d=track[good]-truth[good,:2]
        maha=np.einsum('ni,nij,nj->n',d,np.linalg.inv(cov[good]),d)
        out['nominal_95pct_ellipse_coverage']=float(np.mean(maha<=chi2.ppf(.95,2)))
    return out


def experiment(family='recovery',seed=42,model=None,duration=120,ood=False,export=None,imu_bias=.006):
    start=time.perf_counter(); model=model or get_model()
    if seed in model.train_groups or seed in model.calibration_groups:
        raise ValueError('evaluation seed overlaps fitted groups')
    m,truth=generate(family,seed,duration,imu_bias,ood); obs=observations(m)
    report=dict(provenance='synthetic',family=family,seed=seed,ood=ood,epoch_count=len(m.t),sampling_hz=1,frame='ENU',methods={},baseline_x3i='separate unchanged upstream hybrid reproduction; no interchangeable input contract')
    naive=obs['fixes'].copy()
    # Explicit zero-order hold during missing fixes; same full timeline as fusion.
    for i in range(1,len(naive)):
        if not np.isfinite(naive[i]).all(): naive[i]=naive[i-1]
    report['raw_fix_available_epochs']=int(np.isfinite(obs['fixes']).all(axis=1).sum())
    report['naive_missing_fix_policy']='hold last available GNSS position; no inertial prediction'
    report['methods']['naive_gnss']=position_metrics(naive,truth.position_enu_m)
    payload=dict(t=m.t,truth=truth.position_enu_m,labels=truth.anomalous,naive_gnss=naive,raw_gnss=obs['fixes'])
    tables={}
    for mode in MODES:
        track,cov,log,scores=run_filter(m,obs,model,mode,truth.anomalous if mode=='oracle_reference' else None)
        flags=log.anomaly_flag.fillna(False).to_numpy(dtype=bool)
        result=position_metrics(track,truth.position_enu_m,cov)
        result['detection']=detection_metrics(truth.anomalous,flags,m.t,scores)
        result['reject_or_degraded_seconds']=int(log.status.isin(['REJECT','DEGRADED']).sum())
        ends=np.flatnonzero(~truth.anomalous & np.r_[False,truth.anomalous[:-1]])
        recovery=[]
        for end in ends:
            hits=np.flatnonzero(log.action.to_numpy()[end:]=='ACCEPT_GNSS')
            recovery.append(float(hits[0]) if len(hits) else None)
        result['recovery_to_normal_update_s']=recovery
        result['position_usable_fraction']=float(log.position_usable.fillna(False).mean())
        report['methods'][mode]=result; payload[mode]=track; payload[mode+'_cov']=cov; tables[mode]=log
        payload[mode+'_usable']=log.position_usable.fillna(False).to_numpy(dtype=bool)
    report['elapsed_s']=time.perf_counter()-start
    if export:
        folder=Path(export); folder.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(folder/'tracks.npz',**payload)
        write_json(folder/'metrics.json',report)
        for mode,log in tables.items(): log.to_parquet(folder/f'{mode}.parquet',index=False)
        pd.DataFrame(dict(t_rel_s=m.t,mean_cn0=obs['features'][:,0],satellites=obs['features'][:,3],residual=obs['residual'],excluded_sv=obs['excluded'])).to_parquet(folder/'satellites.parquet',index=False)
        write_json(folder/'manifest.json',dict(generator_version='0.1.0',seed=seed,seed_streams=['scene','sensor','fault'],family=family,duration=duration,ood=ood,provenance='synthetic',config_hash=hashlib.sha256(f'{family}:{seed}:{duration}:{ood}:{imu_bias}'.encode()).hexdigest(),truth_separate=True))
    return report,payload,tables,obs


def suite(smoke=False):
    model=get_model(); reports=[]
    for ood in (False,True) if not smoke else (False,):
        for family in FAMILIES:
            for seed in ((410,411,412,413,414) if not smoke else (410,)):
                report,*_=experiment(family,seed,model,ood=ood,export=f'artifacts/{family}-{seed}-ood{int(ood)}')
                reports.append(report)
    write_json('reports/synthetic_results.json',reports)
    rows=[]
    for r in reports:
        for mode,v in r['methods'].items():
            rows.append(dict(family=r['family'],seed=r['seed'],ood=r['ood'],mode=mode,rmse_m=v.get('horizontal_rmse_m'),max_m=v.get('max_m'),fpr=v.get('detection',{}).get('clean_epoch_fpr')))
    df=pd.DataFrame(rows); df.to_csv('reports/synthetic_summary.csv',index=False)
    intervals=[]; rng=np.random.default_rng(991)
    for (family,ood),g in df.groupby(['family','ood']):
        p=g.pivot(index='seed',columns='mode',values='rmse_m')
        d=(p.hybrid_shield-p.naive_gnss).to_numpy()
        boot=np.mean(rng.choice(d,size=(2000,len(d)),replace=True),axis=1)
        intervals.append(dict(family=family,ood=bool(ood),independent_groups=len(d),mean_shield_minus_naive_rmse_m=float(d.mean()),bootstrap_95pct_m=np.quantile(boot,[.025,.975]).tolist(),caution='only five trajectories per stratum; descriptive interval' if len(d)<10 else ''))
    write_json('reports/group_intervals.json',intervals)
    return df
