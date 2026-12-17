"""Controlled observation-domain faults only. No hardware or RF output."""
import numpy as np
from .contracts import Measurements, Truth
from .nav import lla_to_ecef, enu_rotation

FAMILIES = ('clean_clear_sky', 'clean_urban_multipath', 'satellite_subset_fault',
            'gradual_navigation_deception', 'coherent_navigation_deception',
            'jam_or_dropout', 'recovery', 'mixed_faults', 'signal_quality_anomaly')


def generate(family='recovery', seed=42, duration=120, imu_bias=.006, ood=False, *,
             origin=(6.9271, 79.8612, 10.), constellation=None):
    if family not in FAMILIES or not isinstance(seed, int) or seed < 0:
        raise ValueError('unknown family or invalid seed')
    if not 20 <= duration <= 3600 or not 0 <= imu_bias <= .5:
        raise ValueError('duration 20..3600 seconds and bias 0..0.5 m/s2 required')
    scene, sensor, fault = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(3)]
    t = np.arange(duration+1, dtype=float)
    n = len(t)
    # Planar changing-curvature motion; exact discrete-time acceleration drives truth.
    yaw = .018*t + .12*np.sin(t/17 + scene.uniform(-.4,.4))
    yaw -= yaw[0]
    speed = 3 + .8*np.sin(t/13)
    profile = seed % 5
    if profile == 0: speed=np.zeros(n); yaw=np.zeros(n)
    elif profile == 1: speed=np.full(n,3.); yaw=np.zeros(n)
    elif profile == 3: speed=2*(1+np.sin(t/10)); yaw*=.5
    elif profile == 4: speed=1+.04*t; yaw*=.25
    if ood:
        speed *= 2; yaw *= 2
    vel = np.c_[speed*np.cos(yaw), speed*np.sin(yaw)]
    acc = np.vstack([np.zeros(2), np.diff(vel, axis=0)])
    pos = np.zeros((n, 3))
    for i in range(1,n):
        pos[i,:2] = pos[i-1,:2] + vel[i-1] + acc[i]/2
    body = np.stack([np.cos(yaw)*acc[:,0]+np.sin(yaw)*acc[:,1],
                     -np.sin(yaw)*acc[:,0]+np.cos(yaw)*acc[:,1]], axis=1)
    biases = sensor.normal(0, imu_bias, 2) + np.cumsum(sensor.normal(0, .0001, (n,2)),axis=0)
    body += biases + sensor.normal(0,.025,(n,2))
    gyro = np.r_[0,np.diff(yaw)] + sensor.normal(0,.0006,n) + sensor.normal(0,.00015)
    rot = enu_rotation(origin); base = lla_to_ecef(*origin)
    # Circular inclined GPS-like orbits, time-varying ECEF; select visible geometry.
    k = 10
    az = np.linspace(0,2*np.pi,k,endpoint=False)+scene.uniform(-.2,.2,k)
    el = scene.uniform(.3,1.25,k)
    los = np.c_[np.cos(el)*np.sin(az),np.cos(el)*np.cos(az),np.sin(el)] @ rot
    initial = base + 23e6*los
    initial *= (26560e3/np.linalg.norm(initial,axis=1))[:,None]
    normals = np.cross(initial, np.roll(initial,1,axis=0))
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    tangent = np.cross(normals,initial)
    phase = t[:,None,None] * 2*np.pi/43082
    sat = initial[None,:,:]*np.cos(phase)+tangent[None,:,:]*np.sin(phase)
    earth_angle = -t*7.292115e-5
    sx=sat[:,:,0].copy(); sy=sat[:,:,1].copy()
    sat[:,:,0]=np.cos(earth_angle)[:,None]*sx-np.sin(earth_angle)[:,None]*sy
    sat[:,:,1]=np.sin(earth_angle)[:,None]*sx+np.cos(earth_angle)[:,None]*sy
    if constellation is not None:
        if constellation.shape != sat.shape:
            raise ValueError('shared constellation must match epoch and satellite dimensions')
        sat = constellation
    rx = base+pos@rot
    elevation = np.arcsin(np.clip(np.einsum('nkj,j->nk',(sat-rx[:,None,:])/np.linalg.norm(sat-rx[:,None,:],axis=2)[:,:,None],rot[2]),-1,1))
    sigma = 1.2/np.maximum(np.sin(elevation),.15)
    if ood: sigma *= 1.8
    rho = np.linalg.norm(sat-rx[:,None,:],axis=2)+80+.03*t[:,None]
    rho += sensor.normal(size=(n,k))*sigma
    cn0 = 44+8*np.log10(np.maximum(np.sin(elevation),.15))+sensor.normal(0,.6,(n,k))
    mask=(t>=duration*.3)&(t<duration*.7)
    if family=='coherent_navigation_deception': mask=t>=duration*.3
    anomalous=np.zeros(n,dtype=bool); malicious=anomalous.copy()
    if family == 'clean_urban_multipath':
        rho[:,:3] += 7*np.abs(np.sin(t[:,None]/9+np.arange(3)))
        cn0[:,:3] -= 5
    elif family == 'satellite_subset_fault':
        rho[mask,0] += 120; anomalous[mask]=True; malicious[mask]=True
    elif family in ('coherent_navigation_deception','gradual_navigation_deception','recovery','mixed_faults'):
        offset=np.zeros((n,3)); magnitude=80.
        if family=='gradual_navigation_deception':
            offset[mask,0]=(t[mask]-duration*.3)*.22
        else:
            offset[mask,0]=magnitude
        fake=rx+offset@rot
        rho += np.linalg.norm(sat-fake[:,None,:],axis=2)-np.linalg.norm(sat-rx[:,None,:],axis=2)
        anomalous[mask]=True; malicious[mask]=True
        if family=='mixed_faults':
            rho[:,:2]+=8*np.sin(t[:,None]/7)
            rho[(t>duration*.48)&(t<duration*.53)]=np.nan
            body[(t>duration*.6)&(t<duration*.62)]=np.nan
    elif family=='jam_or_dropout':
        rho[mask]=np.nan; cn0[mask]=np.nan; anomalous[mask]=True
    elif family=='signal_quality_anomaly':
        cn0[mask]-=15; anomalous[mask]=True
    rho[elevation < np.deg2rad(10)]=np.nan
    return Measurements(t,sat,rho,sigma,cn0,body,gyro,origin), Truth(pos,np.c_[vel,np.zeros(n)],anomalous,malicious,family,seed)
