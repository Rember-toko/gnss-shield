from dataclasses import replace
import inspect
import numpy as np
import pytest
from gnss_shield.contracts import gps_to_utc_unix
from gnss_shield.nav import lla_to_ecef,ecef_to_lla,enu_rotation,wls,InertialFilter
from gnss_shield.sim import generate,FAMILIES
from gnss_shield.detect import Policy,observations,train_model
from gnss_shield.evaluate import get_model,run_filter,experiment,detection_metrics
from gnss_shield.iq import IQFormat,read_windows,features,acquire


@pytest.mark.parametrize('lla',[(0.,0.,0.),(6.9271,79.8612,10.),(-45.,-122.,350.),(89.99,30.,1000.)])
def test_wgs84_round_trip(lla):
    np.testing.assert_allclose(ecef_to_lla(lla_to_ecef(*lla)),lla,atol=1e-6)
    r=enu_rotation(lla); np.testing.assert_allclose(r@r.T,np.eye(3),atol=1e-14)


def test_time_conversion_requires_offset():
    with pytest.raises(ValueError): gps_to_utc_unix(2300,0)
    assert gps_to_utc_unix(0,0,0)==315964800
    assert gps_to_utc_unix(2300,200,18)-gps_to_utc_unix(2300,100,18)==100


@pytest.mark.parametrize('family',FAMILIES)
def test_generation_reproducible_and_contracts(family):
    m,t=generate(family,900,30); b,_=generate(family,900,30)
    np.testing.assert_array_equal(m.pseudorange_m,b.pseudorange_m)
    assert m.provenance=='synthetic' and m.reference_frame=='ENU'
    assert not hasattr(m,'truth') and not hasattr(m,'anomalous')
    assert np.min(m.sigma_m)>0
    with pytest.raises(ValueError): replace(m,t=m.t[::-1])
    with pytest.raises(ValueError): replace(m,sigma_m=-m.sigma_m)


def test_geometry_clock_and_wls_failure():
    m,_=generate(seed=900,duration=30); rx=lla_to_ecef(*m.origin_lla_deg_m)+[40,-25,10]
    sat=m.satellites_ecef_m[0]; rho=np.linalg.norm(sat-rx,axis=1)+150
    x,p,r,stat,dof=wls(sat,rho,np.ones(len(rho)),lla_to_ecef(*m.origin_lla_deg_m))
    np.testing.assert_allclose(x,np.r_[rx,150],atol=1e-5)
    assert stat<1e-10 and np.linalg.eigvalsh(p).min()>0
    with pytest.raises(ValueError): wls(sat[:3],rho[:3],np.ones(3),rx)
    with pytest.raises(ValueError): wls(np.tile(sat[0],(6,1)),np.ones(6)*2e7,np.ones(6),rx)


def test_causal_feature_contract():
    m,_=generate(seed=901,duration=30); original=observations(m)
    perturbed=m.pseudorange_m.copy(); perturbed[20:]+=500
    changed=observations(replace(m,pseudorange_m=perturbed))
    np.testing.assert_allclose(original['features'][:20],changed['features'][:20],equal_nan=True)
    assert 'truth' not in inspect.signature(observations).parameters
    assert 'truth' not in inspect.signature(run_filter).parameters
    assert 'seed' not in get_model().feature_names


def test_independent_splits():
    with pytest.raises(ValueError): train_model([np.ones((30,5))],[np.ones((30,5))],[1],[1])
    with pytest.raises(ValueError): experiment(seed=100)
    model=get_model()
    assert not set(model.train_groups)&set(model.calibration_groups)


def test_preupdate_gate_and_covariance_growth():
    f=InertialFilter(np.zeros(2),np.eye(2)); before=f.x.copy()
    nis=f.innovation(np.array([100.,0.]),np.eye(2))[1]
    policy=Policy(); d=policy.decide(True,nis,False,False)
    assert d.action=='REJECT_GNSS'
    np.testing.assert_array_equal(before,f.x)
    start=np.trace(f.p[:2,:2])
    for _ in range(30): f.predict(1.,np.zeros(2),0.)
    assert np.trace(f.p[:2,:2])>start+100
    assert np.linalg.eigvalsh(f.p).min()>-1e-10


def test_guarded_recovery():
    p=Policy(); assert p.decide(True,100.,False,False).status=='REJECT'
    for _ in range(4): assert p.decide(True,1.,False,False).action=='REJECT_GNSS'
    assert p.decide(True,1.,False,False).action=='DOWNWEIGHT_GNSS'
    assert p.decide(True,1.,False,False).status=='CLEAN'


def test_outage_covariance_alone_cannot_clear_gate():
    p=Policy(); p.decide(True,100,False,False)
    for _ in range(10):
        assert p.decide(True,.1,False,False,discrepancy_m=80).action=='REJECT_GNSS'


@pytest.mark.parametrize('endian',['little','big'])
@pytest.mark.parametrize('order',['IQ','QI'])
def test_iq_formats_and_chunks(tmp_path,endian,order):
    vals=np.array([[1,2],[-3,4],[5,-6]],dtype=('<' if endian=='little' else '>')+'i2')
    path=tmp_path/'x.bin'; vals.tofile(path)
    fmt=IQFormat(4e6,'int16_iq',endian,order)
    read=np.concatenate(list(read_windows(path,fmt,2)))
    expect=vals[:,0]+1j*vals[:,1]
    if order=='QI': expect=expect.imag+1j*expect.real
    np.testing.assert_array_equal(read,expect)
    path.write_bytes(b'1')
    with pytest.raises(ValueError): list(read_windows(path,fmt))


def test_actual_psd_and_bounded_acquisition():
    from gnss_shield.iq import generate_ca_code
    code=np.repeat(generate_ca_code(1),4).astype(complex)
    shifted=np.roll(code,317)*np.exp(2j*np.pi*1000*np.arange(len(code))/4.092e6)
    result=acquire(shifted,4.092e6,1,np.arange(-2000,2001,500))
    assert result['code_phase_samples']==317 and result['doppler_hz']==1000
    assert result['peak_to_second']>10
    f=features(shifted,4.092e6)
    assert f['mean_power']==pytest.approx(1.)
    assert f['psd'].max()>0
    with pytest.raises(ValueError): features(np.ones(32),4.092e6)


def test_missing_observations_and_imu():
    m,_=generate('jam_or_dropout',902,30)
    a=m.accel_body_m_s2.copy(); a[12:16]=np.nan
    m=replace(m,accel_body_m_s2=a)
    obs=observations(m)
    track,cov,log,_=run_filter(m,obs,get_model(),'hybrid_shield')
    assert np.isfinite(track).all() and np.isfinite(cov).all()
    assert 'DEGRADED' in set(log.status)
    assert not log.uncertainty_valid.iloc[13]


def test_event_latency_does_not_count_after_event():
    r=detection_metrics([0,1,1,0],[0,0,0,1],np.arange(4.))
    assert r['missed_events']==1 and r['latency_s']==[]


def test_same_input_comparisons_and_real_output(tmp_path):
    report,payload,logs,_=experiment('recovery',903,duration=40,export=tmp_path)
    assert report['provenance']=='synthetic'
    assert report['methods']['hybrid_shield']['horizontal_rmse_m']>0
    assert not np.array_equal(payload['naive_gnss'],payload['hybrid_shield'])
    assert (tmp_path/'metrics.json').exists() and (tmp_path/'hybrid_shield.parquet').exists()
