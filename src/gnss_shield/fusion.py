"""AHRS-aided real GNSS/IMU fusion; reference truth is evaluator-only.

All native 400Hz samples contribute to causal piecewise-constant preintegration.
The 9-state linear time-varying filter estimates ENU position, velocity and
body accelerometer bias. Recorded AHRS attitude is an external measurement,
not a newly estimated full strapdown attitude or a spoofing-proof heading.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation
from scipy.stats import chi2
import yaml
from .nav import lla_to_ecef, enu_rotation
from .recorded import strictly_increasing, align_epochs, RECEIVERS
from .detect import Policy, EvidencePolicy
from .evaluate import write_json


def normal_gravity(latitude_deg, height_m):
    s=np.sin(np.deg2rad(latitude_deg))**2
    return 9.7803253359*(1+.00193185265241*s)/np.sqrt(1-.00669437999013*s)-3.086e-6*height_m


@dataclass
class Runtime:
    utc_origin_ns: int
    imu_time_s: np.ndarray
    body_to_enu: np.ndarray
    specific_force: np.ndarray
    gnss_time_s: np.ndarray
    antenna_enu_m: np.ndarray
    origin_lla: tuple
    gravity_m_s2: float


def runtime_inputs(imu, fixes):
    """Inputs are native IMU and receiver fixes; never reference-evaluation tables."""
    if any('reference' in c or 'truth' in c for c in fixes.columns):
        raise ValueError('runtime fixes must not contain evaluator truth')
    stamps=imu.utc_unix_ns.to_numpy(dtype=np.int64)
    strictly_increasing(stamps,'IMU time')
    epoch=int(stamps[0]); t=(stamps-epoch)/1e9
    q=imu[[f'orientation_{c}' for c in 'xyzw']].to_numpy()
    if not np.isfinite(q).all() or np.max(abs(np.linalg.norm(q,axis=1)-1))>.01:
        raise ValueError('finite normalized xyzw attitude required')
    r=Rotation.from_quat(q).as_matrix()
    force=imu[[f'specific_force_{c}_m_s2' for c in 'xyz']].to_numpy()
    if not np.isfinite(force).all(): raise ValueError('missing IMU force; do not interpolate silently')
    gt=fixes.utc_unix_s.to_numpy()-epoch/1e9
    strictly_increasing(gt,'GNSS time')
    origin=tuple(fixes[['latitude_deg','longitude_deg','height_ellipsoid_m']].iloc[0])
    base=lla_to_ecef(*origin); rot=enu_rotation(origin)
    position=(np.array([lla_to_ecef(*lla) for lla in fixes[['latitude_deg','longitude_deg','height_ellipsoid_m']].to_numpy()])-base)@rot.T
    return Runtime(epoch,t,r,force,gt,position,origin,normal_gravity(origin[0],origin[2]))


class Preintegrator:
    def __init__(self,time_s,rotations,force,gravity,max_gap=.02):
        strictly_increasing(time_s,'preintegration time')
        self.t=np.asarray(time_s); self.r=np.asarray(rotations)
        if self.r.shape!=(len(self.t),3,3) or np.asarray(force).shape!=(len(self.t),3):
            raise ValueError('IMU dimensions invalid')
        if not np.isfinite(force).all() or not np.isfinite(rotations).all():
            raise ValueError('nonfinite IMU')
        dt=np.diff(self.t)
        if dt.max()>max_gap: raise ValueError('IMU gap exceeds supported bound')
        a=np.einsum('nij,nj->ni',self.r,force)-np.array([0.,0.,gravity])
        self.u=np.c_[self.r.reshape(-1,9),a]
        self.integral=np.vstack([np.zeros(12),np.cumsum(self.u[:-1]*dt[:,None],axis=0)])
        weights=(self.t[1:]**2-self.t[:-1]**2)/2
        self.first_moment=np.vstack([np.zeros(12),np.cumsum(self.u[:-1]*weights[:,None],axis=0)])

    def at(self,time):
        if time<self.t[0]-1e-8 or time>self.t[-1]+1e-8:
            raise ValueError('IMU integration cannot extrapolate')
        j=min(len(self.t)-1,max(0,int(np.searchsorted(self.t,time,side='right')-1)))
        dt=time-self.t[j]
        return (self.integral[j]+self.u[j]*dt,
                self.first_moment[j]+self.u[j]*(time**2-self.t[j]**2)/2)

    def interval(self,start,end,accel_density,bias_rw):
        if end<=start: raise ValueError('positive propagation interval required')
        ai,am=self.at(start); bi,bm=self.at(end)
        integral=bi-ai; moment=bm-am; weighted=end*integral-moment
        dt=end-start; ir=integral[:9].reshape(3,3); wr=weighted[:9].reshape(3,3)
        f=np.eye(9); f[:3,3:6]=np.eye(3)*dt; f[:3,6:]=-wr; f[3:6,6:]=-ir
        u=np.r_[weighted[9:],integral[9:],np.zeros(3)]
        q=np.zeros((9,9)); eye=np.eye(3); qa=accel_density**2; qb=bias_rw**2
        q[:3,:3]=eye*qa*dt**3/3; q[:3,3:6]=q[3:6,:3]=eye*qa*dt**2/2
        q[3:6,3:6]=eye*qa*dt
        # Continuous bias-noise integral with the interval-average rotation.
        # Within-interval attitude/noise coupling is a declared approximation.
        r=ir/dt; rr=r@r.T
        q[:3,:3]+=rr*qb*dt**5/20; q[:3,3:6]+=rr*qb*dt**4/8
        q[3:6,:3]=q[:3,3:6].T; q[3:6,3:6]+=rr*qb*dt**3/3
        q[:3,6:]=-r*qb*dt**3/6; q[6:,:3]=q[:3,6:].T
        q[3:6,6:]=-r*qb*dt**2/2; q[6:,3:6]=q[3:6,6:].T
        q[6:,6:]=eye*qb*dt
        return f,u,q

    def rotation_at(self,time):
        j=int(np.searchsorted(self.t,time,side='right')-1)
        if j<0 or time>self.t[-1]: raise ValueError('attitude outside recorded interval')
        return self.r[j]


class PositionFilter:
    def __init__(self,position,r,config):
        self.x=np.r_[position,np.zeros(6)]
        self.p=np.diag(np.r_[np.diag(r),np.full(3,config['initial_velocity_sigma_m_s']**2),np.full(3,config['initial_bias_sigma_m_s2']**2)])

    def predict(self,f,u,q):
        self.x=f@self.x+u; self.p=f@self.p@f.T+q
        self.p=(self.p+self.p.T)/2

    def innovation(self,position,r):
        v=position-self.x[:3]; s=self.p[:3,:3]+r
        return float(v[:2]@np.linalg.solve(s[:2,:2],v[:2])),float(np.linalg.norm(v[:2]))

    def update(self,position,r):
        h=np.zeros((3,9)); h[:,:3]=np.eye(3)
        k=np.linalg.solve(self.p[:3,:3]+r,self.p[:3,:]).T
        self.x+=k@(position-self.x[:3])
        a=np.eye(9)-k@h
        self.p=a@self.p@a.T+k@r@k.T; self.p=(self.p+self.p.T)/2


def frame_check(data,prefix_seconds=120):
    """GNSS/IMU-only consistency check; no yaw correction fitted against truth."""
    j=np.searchsorted(data.imu_time_s,data.gnss_time_s,side='right')-1
    good=(j>=0)&(j<len(data.imu_time_s))&(data.gnss_time_s<=data.imu_time_s[-1])
    t=data.gnss_time_s[good]; pos=data.antenna_enu_m[good]; j=j[good]
    step=5; d=pos[step:,:2]-pos[:-step,:2]; duration=t[step:]-t[:-step]
    speed=np.linalg.norm(d,axis=1)/duration
    forward=data.body_to_enu[j[step:],:2,1]
    angle=np.rad2deg(np.arctan2(forward[:,0]*d[:,1]-forward[:,1]*d[:,0],np.sum(forward*d,axis=1)))
    mask=(t[step:]<prefix_seconds)&(speed>3)&(duration<6)
    median=float(np.median(np.abs(angle[mask]))) if mask.any() else None
    vertical=np.einsum('nij,nj->ni',data.body_to_enu,data.specific_force)
    prefix=data.imu_time_s<prefix_seconds
    up=float(np.median(vertical[prefix,2]))
    return dict(declared_convention='body-to-ENU xyzw; body +Y is vehicle forward',
                supporting_motion_windows=int(mask.sum()),prefix_median_forward_course_disagreement_deg=median,
                prefix_median_rotated_force_up_m_s2=up,gravity_model_m_s2=data.gravity_m_s2,
                consistent=median is not None and median<15 and abs(up-data.gravity_m_s2)<1,
                yaw_or_clock_fitted_to_reference=False,
                limitation='capture configuration not archived; default ENU is supported by documentation and prefix consistency, not independently certified')


def run_runtime(data,config):
    """Three matched methods on one clock; no truth or annotations accepted."""
    integ=Preintegrator(data.imu_time_s,data.body_to_enu,data.specific_force,data.gravity_m_s2,config['max_imu_gap_s'])
    # UTC integer-second output clock derived from sensors, not reference timestamps.
    epoch_s=data.utc_origin_ns/1e9
    grid=np.arange(np.ceil(epoch_s+data.imu_time_s[0]),np.floor(epoch_s+data.imu_time_s[-1])+1)-epoch_s
    fix_on_grid=np.rint(data.gnss_time_s+epoch_s)-epoch_s
    if np.any(abs(fix_on_grid-data.gnss_time_s)>1e-4):
        raise ValueError('this receiver adapter requires integer-second NMEA epochs')
    mapping={round(float(t),6):j for j,t in enumerate(fix_on_grid)}
    r=np.diag([config['gnss_sigma_horizontal_m']**2]*2+[config['gnss_sigma_vertical_m']**2])
    antenna=np.asarray(config['antenna_in_body_m']); span=np.asarray(config['span_in_body_m'])
    filters={}; policy=EvidencePolicy(max_coast_s=config['max_unassisted_coast_s'])
    legacy_policy=Policy(); last=None; held=None; rows=[]; last_shield_update=None
    for t in grid:
        j=mapping.get(round(float(t),6)); available=j is not None
        rot=integ.rotation_at(t)
        fix=data.antenna_enu_m[j]-rot@antenna if available else None
        if not filters:
            if not available: continue
            filters={name:PositionFilter(fix,r,config) for name in ('unprotected','shield','legacy_shield')}
        if last is not None:
            f,u,q=integ.interval(last,t,config['acceleration_noise_density'],config['body_bias_random_walk'])
            for filt in filters.values(): filt.predict(f,u,q)
        last=t
        shield=filters['shield']
        nis,discrepancy=shield.innovation(fix,r) if available else (None,None)
        before_coast=t-last_shield_update if last_shield_update is not None else 0.
        decision=policy.decide(available,nis,False,False,True,discrepancy,coast_s=before_coast)
        old=filters['legacy_shield']
        old_nis,old_discrepancy=old.innovation(fix,r) if available else (None,None)
        legacy=legacy_policy.decide(available,old_nis,False,False,True,old_discrepancy)
        if available:
            filters['unprotected'].update(fix,r)
            held=fix
            if decision.action in ('ACCEPT_GNSS','DOWNWEIGHT_GNSS'):
                shield.update(fix,r/max(decision.trust or .05,.05))
                last_shield_update=t
            if legacy.action in ('ACCEPT_GNSS','DOWNWEIGHT_GNSS'):
                old.update(fix,r/max(legacy.trust or .05,.05))
        coast=t-last_shield_update if last_shield_update is not None else np.inf
        sigma=float(np.sqrt(np.trace(shield.p[:2,:2])))
        row=dict(utc_unix_s=t+epoch_s,t_rel_s=t,gnss_available=available,
                 status=decision.status,action=decision.action,nis=nis,
                 imu_available=True,nis_limit=float(chi2.ppf(.999,2)),
                 evidence='; '.join(decision.evidence),shield_coast_s=coast,
                 shield_horizontal_sigma_m=sigma,
                 shield_position_usable=coast<=config['max_unassisted_coast_s'] and sigma<=config['max_horizontal_sigma_m'])
        # Export all tracks at the same nominal SPAN reference point.
        for name,position in [('naive_hold',held),*[(k,v.x[:3]) for k,v in filters.items()]]:
            for axis,value in zip('enu',position+rot@span): row[f'{name}_{axis}_m']=float(value)
        for name,filt in filters.items():
            for a in range(2):
                for b in range(2): row[f'{name}_cov_{a}{b}_m2']=float(filt.p[a,b])
        rows.append(row)
    if not rows: raise ValueError('no fixes inside IMU interval')
    return pd.DataFrame(rows)


def score_track(track,truth,data,prefix_seconds):
    """Only the evaluator receives reference positions; no feedback into runtime."""
    ix,keep,_=align_epochs(track.utc_unix_s,truth.utc_unix_s)
    frame=track.loc[keep].copy()
    origin=lla_to_ecef(*data.origin_lla); rot=enu_rotation(data.origin_lla)
    ref=(np.array([lla_to_ecef(*lla) for lla in truth[['latitude_deg','longitude_deg','height_ellipsoid_m']].to_numpy()])-origin)@rot.T
    reference=ref[ix[keep]]
    frame[['reference_e_m','reference_n_m','reference_u_m']]=reference
    results={}
    for name in ('naive_hold','unprotected','shield','legacy_shield'):
        pos=frame[[f'{name}_{a}_m' for a in 'enu']].to_numpy()
        delta=pos-reference; error=np.linalg.norm(delta[:,:2],axis=1)
        frame[f'{name}_error_m']=error
        result={}
        for window,mask in [('full',np.ones(len(frame),bool)),('test_after_prefix',frame.t_rel_s.to_numpy()>=prefix_seconds)]:
            e=error[mask]
            part=dict(epochs=int(mask.sum()),horizontal_rmse_m=float(np.sqrt(np.mean(e**2))),p95_m=float(np.quantile(e,.95)),maximum_m=float(e.max()))
            if name!='naive_hold':
                cov=np.stack([frame[[f'{name}_cov_00_m2',f'{name}_cov_01_m2']].to_numpy(),frame[[f'{name}_cov_10_m2',f'{name}_cov_11_m2']].to_numpy()],axis=1)
                maha=np.einsum('ni,nij,nj->n',delta[mask,:2],np.linalg.inv(cov[mask]),delta[mask,:2])
                part['nominal_95pct_horizontal_coverage']=float(np.mean(maha<=chi2.ppf(.95,2)))
            result[window]=part
        results[name]=result
    return results,frame


def evaluate_recorded(config_path='configs/recorded-fusion.yaml'):
    config_bytes=Path(config_path).read_bytes(); config=yaml.safe_load(config_bytes)
    folder=Path('artifacts/recorded/urbannav-medium')
    imu=pd.read_parquet(folder/'imu-native.parquet')
    report=dict(provenance='recorded',session='UrbanNav-HK-Medium-Urban-1',config=config,
                config_sha256=hashlib.sha256(config_bytes).hexdigest(),receivers={},
                model='9-state AHRS-aided position/velocity/body-acceleration-bias filter; consumes all IMU samples via preintegration',
                policy_revision='confirmation-v2: two moderate conflicts, immediate extreme/residual rejection, explicit stale/missing evidence; legacy replay retained',
                ml='unavailable: real fix-level data has no compatible residual/signal ML schema; no fabricated features',
                evidence_scope='one nominal urban session, no confirmed attack labels; temporal suffix is not an independent drive',
                covariance='assumed GNSS sigma and process noise; empirical coverage reported, not certified integrity bounds')
    runtime_results=[]
    # Finish sensor-only calculations before even loading reference truth.
    for receiver in RECEIVERS:
        fixes=pd.read_parquet(folder/f'{receiver}-fixes.parquet')
        data=runtime_inputs(imu,fixes); check=frame_check(data,config['prefix_seconds'])
        if not check['consistent']:
            raise ValueError(f'frame consistency gate failed: {receiver}: {check}')
        runtime_results.append((receiver,data,check,run_runtime(data,config)))
    truth=pd.read_parquet(folder/'reference-truth.parquet')
    for receiver,data,check,track in runtime_results:
        metrics,frame=score_track(track,truth,data,config['prefix_seconds'])
        output=folder/f'{receiver}-fusion.parquet'; frame.to_parquet(output,index=False)
        report['receivers'][receiver]=dict(frame_check=check,metrics=metrics,
              gnss_available_epochs=int(track.gnss_available.sum()),output_epochs=len(track),
              shield_state_counts=track.status.value_counts().to_dict(),
              available_fix_rejection_fraction=float(np.mean(track.loc[track.gnss_available,'action']=='REJECT_GNSS')),
              shield_position_usable_fraction=float(track.shield_position_usable.mean()),
              failure_reporting='full-timeline errors include unusable/coasting predictions; no failure is hidden by validity masking',
              spoofing_recall='not identifiable: no attack labels',
              output_path=str(output))
    write_json('reports/real_fusion.json',report)
    return report
