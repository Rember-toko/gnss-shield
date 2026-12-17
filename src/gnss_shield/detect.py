"""Causal observable features, clean-group calibration and policy state machine."""
from dataclasses import dataclass
import numpy as np
from scipy.stats import chi2
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from .contracts import Decision
from .nav import wls, exclude_fault, enu_rotation, lla_to_ecef

DEFAULT_MOTION_NIS_LIMIT = float(chi2.ppf(.999, 2))

FEATURES = ('mean_cn0', 'std_cn0', 'delta_cn0', 'satellite_count', 'residual_per_dof')


def observations(m):
    """Does not accept Truth; no labels or scenario identities reach detector input."""
    n=len(m.t); rot=enu_rotation(m.origin_lla_deg_m); origin=lla_to_ecef(*m.origin_lla_deg_m)
    fixes=np.full((n,2),np.nan); cov=np.full((n,2,2),np.nan)
    residual=np.full(n,np.nan); dof=np.zeros(n,int); excluded=np.full(n,-1,int)
    fde_fixes=fixes.copy(); fde_cov=cov.copy(); features=np.full((n,len(FEATURES)),np.nan)
    last_cn0=None
    for i in range(n):
        finite=m.cn0_dbhz[i][np.isfinite(m.cn0_dbhz[i])]
        mean=float(finite.mean()) if len(finite) else np.nan
        delta=mean-last_cn0 if last_cn0 is not None else 0.
        if np.isfinite(mean): last_cn0=mean
        try:
            raw=wls(m.satellites_ecef_m[i],m.pseudorange_m[i],m.sigma_m[i],origin)
            state,p,r,residual[i],dof[i]=raw
            fixes[i]=((state[:3]-origin)@rot.T)[:2]
            cov[i]=(rot@p[:3,:3]@rot.T)[:2,:2]+np.eye(2)*.05
            selected,j=exclude_fault(m.satellites_ecef_m[i],m.pseudorange_m[i],m.sigma_m[i],origin,lambda df:chi2.ppf(.999,df))
            fde_fixes[i]=((selected[0][:3]-origin)@rot.T)[:2]
            fde_cov[i]=(rot@selected[1][:3,:3]@rot.T)[:2,:2]+np.eye(2)*.05
            if j is not None: excluded[i]=j
        except (ValueError,np.linalg.LinAlgError):
            pass
        features[i]=[mean,np.std(finite) if len(finite) else np.nan,delta,
                     np.isfinite(m.pseudorange_m[i]).sum(), residual[i]/dof[i] if dof[i]>0 else np.nan]
    return dict(fixes=fixes,cov=cov,fde_fixes=fde_fixes,fde_cov=fde_cov,residual=residual,dof=dof,excluded=excluded,features=features)


@dataclass
class Model:
    scaler: object
    forest: object
    threshold: float
    feature_names: tuple
    train_groups: tuple
    calibration_groups: tuple
    target_clean_epoch_fpr: float

    def scores(self, features):
        if features.ndim != 2 or features.shape[1]!=len(self.feature_names):
            raise ValueError('feature schema mismatch')
        good=np.isfinite(features).all(axis=1)
        scores=np.full(len(features),np.nan)
        if good.any(): scores[good]=-self.forest.score_samples(self.scaler.transform(features[good]))
        return scores


def train_model(training, calibration, train_groups, calibration_groups, target=.01):
    if set(train_groups)&set(calibration_groups):
        raise ValueError('overlapping scenario groups')
    x=np.vstack(training); c=np.vstack(calibration)
    x=x[np.isfinite(x).all(axis=1)]; c=c[np.isfinite(c).all(axis=1)]
    if len(x)<20 or len(c)<20: raise ValueError('insufficient clean calibration')
    scaler=StandardScaler().fit(x)
    forest=IsolationForest(n_estimators=100,random_state=17,n_jobs=1).fit(scaler.transform(x))
    scores=-forest.score_samples(scaler.transform(c))
    return Model(scaler,forest,float(np.quantile(scores,1-target)),FEATURES,tuple(train_groups),tuple(calibration_groups),target)


class Policy:
    def __init__(self, recovery_count=5, smoothing=True, motion_nis_limit=DEFAULT_MOTION_NIS_LIMIT):
        if not np.isfinite(motion_nis_limit) or motion_nis_limit <= 0:
            raise ValueError('positive finite motion NIS limit required')
        self.motion_nis_limit = motion_nis_limit
        self.bad=0; self.stable=0; self.locked=False
        self.recovery_count=recovery_count if smoothing else 1

    def decide(self, available, nis, residual_bad, ml_bad, imu_valid=True, discrepancy_m=None, fde_excluded=False):
        if not available:
            self.bad+=1; self.locked=True; self.stable=0
            return Decision('DEGRADED' if self.bad>=5 else 'UNKNOWN','PREDICT_ONLY',('GNSS unavailable',),None,None,imu_valid)
        evidence=[]
        if nis is not None and nis>self.motion_nis_limit: evidence.append('navigation_anomaly: pre-update innovation')
        if residual_bad: evidence.append('navigation_anomaly: inconsistent pseudoranges')
        if ml_bad: evidence.append('signal_anomaly: calibrated model')
        if fde_excluded: evidence.append('navigation_anomaly: satellite excluded by residual check')
        hard=(nis is not None and nis>self.motion_nis_limit) or residual_bad
        # Outage covariance growth alone must never clear a previous rejection.
        # Conservative local-demo bound; long outages may remain unidentifiable.
        if self.locked and discrepancy_m is not None and discrepancy_m>25:
            hard=True
            evidence.append('recovery discrepancy exceeds 25 m operating envelope')
        if hard:
            self.bad+=1; self.stable=0; self.locked=True
            return Decision('DEGRADED' if self.bad>=10 else 'REJECT','REJECT_GNSS',tuple(evidence),nis,0.,imu_valid)
        if self.locked:
            self.stable+=1
            if self.stable<self.recovery_count:
                return Decision('RECOVERING','REJECT_GNSS',('consecutive innovation checks pending',),nis,.2,imu_valid)
            self.locked=False; self.bad=0
            return Decision('RECOVERING','DOWNWEIGHT_GNSS',('guarded re-anchoring',),nis,.25,imu_valid)
        self.bad=0
        if ml_bad or fde_excluded:
            return Decision('SUSPECT','DOWNWEIGHT_GNSS',tuple(evidence),nis,.25,imu_valid)
        return Decision('CLEAN','ACCEPT_GNSS',(),nis,1.,imu_valid)


class EvidencePolicy(Policy):
    """Small confirmation rule, explicit missing evidence and bounded coasting.

    A single moderate motion conflict is suspicious, not proof of spoofing.
    Extreme NIS or a residual fault still rejects immediately.
    These engineering limits are not fitted probabilities or integrity bounds.
    """
    def __init__(self, recovery_count=5, smoothing=True, max_coast_s=30., motion_nis_limit=DEFAULT_MOTION_NIS_LIMIT):
        super().__init__(recovery_count,smoothing,motion_nis_limit)
        self.motion_hits=0
        self.max_coast_s=max_coast_s

    def decide(self, available, nis, residual_bad, ml_bad, imu_valid=True,
               discrepancy_m=None, fde_excluded=False, coast_s=0.):
        if available and not imu_valid and not residual_bad:
            self.motion_hits=0; self.stable=0; self.locked=True
            return Decision('UNKNOWN','DOWNWEIGHT_GNSS',
                ('independent motion check unavailable: IMU missing',),None,.1,False)
        motion_bad=nis is not None and np.isfinite(nis) and nis>self.motion_nis_limit
        self.motion_hits=self.motion_hits+1 if available and imu_valid and motion_bad else 0
        if (available and imu_valid and motion_bad and nis<100 and self.motion_hits<2
                and not residual_bad and not self.locked):
            return Decision('SUSPECT','DOWNWEIGHT_GNSS',
                ('navigation_anomaly: motion disagreement awaiting confirmation',),nis,.25,True)
        decision=super().decide(available,nis,residual_bad,ml_bad,imu_valid,discrepancy_m,fde_excluded)
        if coast_s>self.max_coast_s and decision.action in ('REJECT_GNSS','PREDICT_ONLY'):
            return Decision('UNKNOWN','PREDICT_ONLY',decision.evidence+
                ('position unavailable: inertial coasting limit exceeded',),nis,None,False)
        return decision
