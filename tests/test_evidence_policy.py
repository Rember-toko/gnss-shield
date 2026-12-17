import numpy as np
from gnss_shield.detect import EvidencePolicy


def test_isolated_moderate_conflict_does_not_create_long_rejection():
    policy=EvidencePolicy()
    assert policy.decide(True,20,False,False).action=='DOWNWEIGHT_GNSS'
    assert policy.decide(True,1,False,False).action=='ACCEPT_GNSS'


def test_persistent_conflict_and_extreme_jump_are_rejected():
    policy=EvidencePolicy()
    policy.decide(True,20,False,False)
    assert policy.decide(True,20,False,False).action=='REJECT_GNSS'
    assert EvidencePolicy().decide(True,100,False,False).action=='REJECT_GNSS'
    assert EvidencePolicy().decide(True,1,True,False).action=='REJECT_GNSS'


def test_motion_threshold_controls_both_confirmation_and_rejection():
    sensitive = EvidencePolicy(motion_nis_limit=6)
    tolerant = EvidencePolicy(motion_nis_limit=23)
    for expected in ('DOWNWEIGHT_GNSS', 'REJECT_GNSS'):
        assert sensitive.decide(True, 9, False, False).action == expected
        assert tolerant.decide(True, 18, False, False).action == 'ACCEPT_GNSS'
    assert tolerant.decide(True, 100, False, False).action == 'REJECT_GNSS'


def test_missing_independent_motion_is_not_called_clean_or_spoofing():
    decision=EvidencePolicy().decide(True,1000,False,False,imu_valid=False)
    assert decision.status=='UNKNOWN'
    assert decision.action=='DOWNWEIGHT_GNSS'
    assert not decision.uncertainty_valid
    assert decision.nis is None


def test_long_coast_is_unknown_but_consistent_recovery_still_possible():
    policy=EvidencePolicy()
    decision=policy.decide(True,1000,False,False,coast_s=40)
    assert decision.status=='UNKNOWN' and not decision.uncertainty_valid
    for _ in range(4):
        assert policy.decide(True,1,False,False,discrepancy_m=1,coast_s=40).action=='PREDICT_ONLY'
    decision=policy.decide(True,1,False,False,discrepancy_m=1,coast_s=40)
    assert decision.status=='RECOVERING' and decision.action=='DOWNWEIGHT_GNSS'


def test_no_measurements_never_claim_a_usable_position():
    from dataclasses import replace
    from gnss_shield.sim import generate
    from gnss_shield.detect import observations
    from gnss_shield.evaluate import run_filter,get_model
    m,_=generate('clean_clear_sky',901,duration=20)
    m=replace(m,pseudorange_m=np.full_like(m.pseudorange_m,np.nan))
    track,cov,log,_=run_filter(m,observations(m),get_model(),'hybrid_shield')
    assert not log.position_usable.any()
    assert np.isnan(track).all()
