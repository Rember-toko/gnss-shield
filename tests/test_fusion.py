import inspect
import numpy as np
import pytest
from gnss_shield.fusion import Preintegrator,PositionFilter,normal_gravity,run_runtime,runtime_inputs


CONFIG=dict(initial_velocity_sigma_m_s=5,initial_bias_sigma_m_s2=.1)


def test_preintegration_removes_gravity_and_handles_partial_intervals():
    t=np.arange(0,2.001,.0025); rotations=np.tile(np.eye(3),(len(t),1,1))
    force=np.tile([2.,0.,9.8],(len(t),1))
    pre=Preintegrator(t,rotations,force,9.8)
    f,u,q=pre.interval(.123,1.823,.25,.002)
    dt=1.7
    np.testing.assert_allclose(u[:3],[dt**2,0,0],atol=1e-10)
    np.testing.assert_allclose(u[3:6],[2*dt,0,0],atol=1e-10)
    assert np.linalg.eigvalsh(q).min()>-1e-12
    np.testing.assert_allclose(f[:3,6:],-np.eye(3)*dt**2/2,atol=1e-10)


def test_rotation_is_body_to_world_not_inverse():
    t=np.arange(0,1.001,.0025)
    rotation=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    pre=Preintegrator(t,np.tile(rotation,(len(t),1,1)),np.tile([1.,0.,9.8],(len(t),1)),9.8)
    _,u,_=pre.interval(0,1,.25,.002)
    np.testing.assert_allclose(u[:6],[0,.5,0,0,1,0],atol=1e-10)


def test_sensor_bias_propagation_and_joseph_covariance():
    t=np.arange(0,1.001,.0025)
    pre=Preintegrator(t,np.tile(np.eye(3),(len(t),1,1)),np.tile([.2,0,9.8],(len(t),1)),9.8)
    filt=PositionFilter(np.zeros(3),np.eye(3),CONFIG); filt.x[6]=.2
    f,u,q=pre.interval(0,1,.25,.002); filt.predict(f,u,q)
    np.testing.assert_allclose(filt.x[:6],np.zeros(6),atol=1e-10)
    filt.update(np.ones(3),np.eye(3))
    assert np.linalg.eigvalsh(filt.p).min()>0


def test_no_extrapolation_or_silent_gap_fill():
    t=np.array([0.,.0025,.1]); r=np.tile(np.eye(3),(3,1,1))
    with pytest.raises(ValueError,match='gap'): Preintegrator(t,r,np.zeros((3,3)),9.8)
    pre=Preintegrator(t[:2],r[:2],np.zeros((2,3)),9.8)
    with pytest.raises(ValueError,match='extrapolate'): pre.at(.1)


def test_prefix_causality_of_preintegration():
    t=np.arange(0,2.001,.0025); r=np.tile(np.eye(3),(len(t),1,1)); a=np.zeros((len(t),3))
    first=Preintegrator(t,r,a,9.8)
    a[t>1]=1000
    second=Preintegrator(t,r,a,9.8)
    for x,y in zip(first.interval(0,.9,.25,.002),second.interval(0,.9,.25,.002)):
        np.testing.assert_allclose(x,y)


def test_runtime_contract_never_accepts_reference_truth():
    assert 'truth' not in inspect.signature(run_runtime).parameters
    assert 'truth' not in inspect.signature(runtime_inputs).parameters
    assert 9.78<normal_gravity(22.3,10)<9.81
