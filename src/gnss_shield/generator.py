"""Stream independent runs into bounded Parquet partitions with separate truth."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from .sim import generate, FAMILIES
from .evaluate import write_json


def stream_generate(config):
    out=Path(config.get('output_dir','data/synthetic')); out.mkdir(parents=True,exist_ok=True)
    runs=int(config.get('runs',100)); duration=int(config.get('duration_s',120))
    master=int(config.get('master_seed',24017)); cap=int(float(config.get('max_disk_gb',.1))*1e9)
    if not 1<=runs<=100000 or master<0 or cap<=0: raise ValueError('invalid generator limits')
    # Existing files count toward the cap. Never overwrite a prior generation.
    occupied=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
    batch=out/f'batch-{master}'
    if batch.exists(): raise ValueError('batch exists; choose new seed/output directory')
    manifest={'master_seed':master,'generator_version':'0.1.0','config':config,'runs':[],'status':'complete','group_count':0}
    # Account for the growing manifest itself, including nested JSON indentation.
    reserved_manifest=len(json.dumps({**manifest,'status':'stopped_at_storage_cap','group_count':100000,'cache_bytes_including_existing':10**18},indent=2).encode('utf-8'))+256
    if occupied+reserved_manifest>cap: raise ValueError('budget cannot fit manifest')
    batch.mkdir()
    for i in range(runs):
        seed=master+i
        family=FAMILIES[i%len(FAMILIES)]
        m,truth=generate(family,seed,duration)
        n,k=m.pseudorange_m.shape
        obs=pd.DataFrame(dict(t_rel_s=np.repeat(m.t,k),sv_id=np.tile(np.arange(k),n),pseudorange_m=m.pseudorange_m.ravel(),sigma_m=m.sigma_m.ravel(),cn0_dbhz=m.cn0_dbhz.ravel(),sat_x_ecef_m=m.satellites_ecef_m[:,:,0].ravel(),sat_y_ecef_m=m.satellites_ecef_m[:,:,1].ravel(),sat_z_ecef_m=m.satellites_ecef_m[:,:,2].ravel()))
        imu=pd.DataFrame(dict(t_rel_s=m.t,accel_body_x_m_s2=m.accel_body_m_s2[:,0],accel_body_y_m_s2=m.accel_body_m_s2[:,1],yaw_rate_rad_s=m.yaw_rate_rad_s))
        ref=pd.DataFrame(dict(t_rel_s=m.t,east_m=truth.position_enu_m[:,0],north_m=truth.position_enu_m[:,1],up_m=truth.position_enu_m[:,2],anomalous=truth.anomalous,malicious=truth.malicious))
        # Serialize one short run at a time; preflight exact compressed bytes.
        buffers={f'{seed}-observations.parquet':obs.to_parquet(index=False),f'{seed}-imu.parquet':imu.to_parquet(index=False),f'{seed}-truth.parquet':ref.to_parquet(index=False)}
        size=sum(map(len,buffers.values()))
        split='train' if i%20<13 else 'calibration' if i%20<16 else 'test'
        record=dict(seed=seed,source_id='gnss_shield_synthetic',session_id=f'run-{seed}',family=family,split=split,provenance='synthetic',reference_frame='ENU',origin_lla_deg_m=m.origin_lla_deg_m,clock='relative seconds only',imu_convention=m.imu_convention,epoch_count=n,files={name:hashlib.sha256(content).hexdigest() for name,content in buffers.items()})
        encoded=json.dumps(record,indent=2).encode('utf-8')
        record_reserve=len(encoded)+4*(encoded.count(b'\n')+1)+4
        if occupied+size+reserved_manifest+record_reserve>cap:
            manifest['status']='stopped_at_storage_cap'; break
        for name,content in buffers.items(): (batch/name).write_bytes(content)
        occupied+=size; reserved_manifest+=record_reserve
        manifest['runs'].append(record)
    manifest['group_count']=len(manifest['runs']); manifest['cache_bytes_including_existing']=occupied
    write_json(batch/'manifest.json',manifest)
    return dict(status=manifest['status'],group_count=manifest['group_count'],path=str(batch/'manifest.json'),cache_bytes=occupied)
