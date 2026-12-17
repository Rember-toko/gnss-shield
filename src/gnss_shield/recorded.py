"""Strict UrbanNav session audit and raw receiver evaluation, with no fusion claims."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import zipfile
import numpy as np
import pandas as pd
import pynmea2
from .nav import lla_to_ecef, enu_rotation
from .evaluate import write_json

TRUTH_COLUMNS = ('utc_unix_s','gps_week','gps_tow_s','lat_deg','lat_min','lat_sec',
                 'lon_deg','lon_min','lon_sec','height_ellipsoid_m','vel_body_x',
                 'vel_body_y','vel_body_z','accel_body_x','accel_body_y','accel_body_z',
                 'roll_deg','pitch_deg','heading_deg','reference_quality_code')
RECEIVERS = ('ublox.m8t.GC','ublox.f9p.splitter','ublox.f9p')


def strictly_increasing(values, name):
    values = np.asarray(values)
    if len(values)<2 or not np.isfinite(values).all() or np.any(np.diff(values)<=0):
        raise ValueError(f'{name}: finite strictly increasing timestamps required')


def dms(degrees, minutes, seconds):
    degrees, minutes, seconds = np.broadcast_arrays(degrees, minutes, seconds)
    if np.any((minutes<0)|(minutes>=60)|(seconds<0)|(seconds>=60)):
        raise ValueError('invalid DMS angular components')
    return np.where(np.signbit(degrees),-1.,1.)*(np.abs(degrees)+minutes/60+seconds/3600)


def load_truth(path):
    frame = pd.read_csv(path, sep=r'\s+', skiprows=2, names=TRUTH_COLUMNS)
    if frame.shape[1]!=20 or not np.isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError('unexpected reference truth schema')
    strictly_increasing(frame.utc_unix_s,'reference UTC')
    # Source documentation explicitly specifies 18 seconds for May 2021.
    utc = 315964800+frame.gps_week*604800+frame.gps_tow_s-18
    if np.any(frame.gps_week!=2158) or np.any((frame.gps_tow_s<0)|(frame.gps_tow_s>=604800)):
        raise ValueError('adapter is pinned to UrbanNav May 2021 GPS week 2158')
    if not np.allclose(utc,frame.utc_unix_s,rtol=0,atol=.001):
        raise ValueError('reference GPS/UTC mapping does not match documented 18 seconds')
    frame['latitude_deg'] = dms(frame.lat_deg,frame.lat_min,frame.lat_sec)
    frame['longitude_deg'] = dms(frame.lon_deg,frame.lon_min,frame.lon_sec)
    return frame


def load_imu(path):
    fields=['%time','field.header.stamp']
    fields += [f'field.orientation.{c}' for c in 'xyzw']
    fields += [f'field.angular_velocity.{c}' for c in 'xyz']
    fields += [f'field.linear_acceleration.{c}' for c in 'xyz']
    frame = pd.read_csv(path,usecols=fields)
    # Preserve original integer nanoseconds; do not coerce them through float CSV parsing.
    stamps = frame['field.header.stamp'].to_numpy(dtype=np.int64)
    strictly_increasing(stamps,'IMU header nanoseconds')
    if not np.isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError('nonfinite IMU channels')
    names={'%time':'bag_utc_unix_ns','field.header.stamp':'utc_unix_ns'}
    names.update({f'field.orientation.{c}':f'orientation_{c}' for c in 'xyzw'})
    names.update({f'field.angular_velocity.{c}':f'gyro_{c}_rad_s' for c in 'xyz'})
    # Named specific force deliberately: the stationary z channel includes gravity.
    names.update({f'field.linear_acceleration.{c}':f'specific_force_{c}_m_s2' for c in 'xyz'})
    frame = frame.rename(columns=names)
    norm = np.linalg.norm(frame[[f'orientation_{c}' for c in 'xyzw']],axis=1)
    if np.max(np.abs(norm-1))>.01:
        raise ValueError('IMU orientation quaternions are not normalized')
    return frame


def load_nmea(lines):
    """Date from receiver RMC, position/height from checksum-validated GGA.

    GGA altitude is MSL; geoid separation is added to obtain ellipsoid height.
    No date, quality, coordinate, uncertainty or missing fix is guessed.
    """
    date=None; rows=[]; counts=dict(lines=0,checksum_or_parse_failures=0,
                                   invalid_fixes=0,missing_date=0,missing_height=0)
    for line in lines:
        counts['lines']+=1
        if isinstance(line,bytes): line=line.decode('ascii',errors='replace')
        kind=line[3:6] if line.startswith('$') else ''
        if kind not in ('RMC','GGA'): continue
        try:
            msg=pynmea2.parse(line.strip(),check=True)
            if kind=='RMC':
                date=msg.datestamp
                continue
            if date is None:
                counts['missing_date']+=1; continue
            if int(msg.gps_qual)<=0 or not msg.lat or not msg.lon:
                counts['invalid_fixes']+=1; continue
            if msg.altitude=='' or msg.geo_sep=='' or msg.altitude_units!='M' or msg.geo_sep_units!='M':
                counts['missing_height']+=1; continue
            stamp=datetime.combine(date,msg.timestamp).replace(tzinfo=timezone.utc).timestamp()
            row=dict(utc_unix_s=stamp,latitude_deg=msg.latitude,longitude_deg=msg.longitude,
                     height_ellipsoid_m=float(msg.altitude)+float(msg.geo_sep),
                     fix_quality=int(msg.gps_qual),satellite_count=int(msg.num_sats),hdop=float(msg.horizontal_dil))
            if not np.isfinite(list(row.values())).all(): raise ValueError('nonfinite GGA')
            if abs(row['latitude_deg'])>90 or abs(row['longitude_deg'])>180:
                raise ValueError('NMEA coordinates outside valid ranges')
            rows.append(row)
        except (pynmea2.ParseError,ValueError,TypeError,AttributeError):
            counts['checksum_or_parse_failures']+=1
    frame=pd.DataFrame(rows)
    if frame.empty: raise ValueError('no valid dated GGA positions')
    counts['duplicate_epochs']=int(frame.duplicated('utc_unix_s').sum())
    # Ambiguous duplicates are rejected rather than chosen by ordering or quality.
    frame=frame.loc[~frame.duplicated('utc_unix_s',keep=False)].reset_index(drop=True)
    strictly_increasing(frame.utc_unix_s,'NMEA UTC')
    return frame,counts


def rinex_inventory(text):
    lines=text.splitlines(); header=[]; epochs=[]
    for line in lines:
        if not epochs: header.append(line)
        if line.startswith('>'):
            parts=line[1:].split()
            if len(parts)<8: raise ValueError('malformed RINEX epoch')
            year,month,day,hour,minute=map(int,parts[:5]); seconds=float(parts[5])
            # Dataset header explicitly labels this scale GPS, not UTC.
            gps_calendar=datetime(year,month,day,hour,minute,tzinfo=timezone.utc).timestamp()+seconds
            epochs.append((gps_calendar-18,int(parts[6]),int(parts[7])))
    time_lines=[x for x in header if 'TIME OF FIRST OBS' in x]
    if len(time_lines)!=1 or 'GPS' not in time_lines[0]:
        raise ValueError('unsupported/unknown RINEX time scale')
    if not epochs: raise ValueError('no RINEX epochs')
    data=np.asarray(epochs)
    strictly_increasing(data[:,0],'RINEX UTC')
    return dict(version=lines[0][:9].strip(),original_time_scale='GPS',gps_minus_utc_s=18,
                epochs=len(epochs),utc_start_s=data[0,0],utc_end_s=data[-1,0],
                min_epoch_satellite_count=int(data[:,2].min()),max_epoch_satellite_count=int(data[:,2].max()),
                max_epoch_gap_s=float(np.diff(data[:,0]).max()),
                note='epoch/header audit only; no raw-pseudorange WLS without broadcast ephemerides')


def align_epochs(gnss_time, truth_time, tolerance_s=.05):
    """Nearest reference only within tolerance; no long-gap interpolation/extrapolation."""
    gnss_time=np.asarray(gnss_time); truth_time=np.asarray(truth_time)
    strictly_increasing(gnss_time,'GNSS alignment time')
    strictly_increasing(truth_time,'reference alignment time')
    ix=np.searchsorted(truth_time,gnss_time).clip(0,len(truth_time)-1)
    previous=(ix-1).clip(0,len(truth_time)-1)
    ix=np.where(np.abs(gnss_time-truth_time[previous])<np.abs(gnss_time-truth_time[ix]),previous,ix)
    delta=gnss_time-truth_time[ix]
    return ix,np.abs(delta)<=tolerance_s,delta


def audit_session(raw_dir='data/raw/urbannav-medium',out_dir='artifacts/recorded/urbannav-medium'):
    raw=Path(raw_dir); out=Path(out_dir); out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads(Path('data/manifests/urbannav-medium.json').read_text())
    for item in manifest['files']:
        digest=hashlib.sha256()
        with Path(item['path']).open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''): digest.update(block)
        if digest.hexdigest()!=item['sha256']: raise ValueError(f'checksum mismatch: {item["role"]}')
    truth=load_truth(raw/'truth.txt'); imu=load_imu(raw/'imu.csv')
    it=imu.utc_unix_ns.to_numpy(dtype=np.int64)/1e9; dt=np.diff(it)
    overlap=(max(it[0],truth.utc_unix_s.iloc[0]),min(it[-1],truth.utc_unix_s.iloc[-1]))
    origin=tuple(truth[['latitude_deg','longitude_deg','height_ellipsoid_m']].iloc[0])
    base=lla_to_ecef(*origin); rot=enu_rotation(origin)
    truth_ecef=np.array([lla_to_ecef(*lla) for lla in truth[['latitude_deg','longitude_deg','height_ellipsoid_m']].to_numpy()])
    truth_enu=(truth_ecef-base)@rot.T
    truth[['east_m','north_m','up_m']]=truth_enu
    report=dict(session='UrbanNav-HK-Medium-Urban-1',provenance='recorded',
                classification='nominal urban hard-negative; no confirmed spoofing labels',
                acquisition_bytes=sum(x['bytes'] for x in manifest['files']),acquisition_cap_bytes=manifest['acquisition_cap_bytes'],
                truth=dict(epochs=len(truth),gps_utc_mapping_max_error_s=float(np.max(np.abs(315964800+truth.gps_week*604800+truth.gps_tow_s-18-truth.utc_unix_s))),quality_counts={str(k):int(v) for k,v in truth.reference_quality_code.value_counts().items()},quality_interpretation='vendor Q code retained; no per-epoch accuracy bound inferred'),
                imu=dict(samples=len(imu),utc_start_s=it[0],utc_end_s=it[-1],rate_hz_median_interval=1/np.median(dt),rate_hz_full_duration=(len(it)-1)/(it[-1]-it[0]),max_gap_s=dt.max(),gaps_over_10ms=int((dt>.01).sum()),bag_minus_header_time_s_quantiles=np.quantile((imu.bag_utc_unix_ns.to_numpy(dtype=np.int64)-imu.utc_unix_ns.to_numpy(dtype=np.int64))/1e9,[0,.5,.95,1]).tolist(),native_frame='IMU body x right, y forward, z up per dataset extrinsic document',gravity='specific force retains gravity; not fed to gravity-removed planar filter',orientation='xyzw normalized; global-frame/vendor convention still requires verification before fusion'),
                common_imu_truth_utc_s=overlap,receivers={},rinex={},
                protection_evaluation='not performed: this gate validates acquisition, fields, time alignment and raw receiver errors',
                raw_wls='unavailable: GNSS archive has observations and NMEA, no broadcast ephemerides',
                reference_point='raw antenna vs SPAN reference; lever-arm correction not applied; do not interpret sub-metre differences as algorithm gains')
    archive=zipfile.ZipFile(raw/'gnss.zip')
    inventory=[dict(name=x.filename,uncompressed_bytes=x.file_size,compressed_bytes=x.compress_size) for x in archive.infolist()]
    report['archive_inventory']=inventory
    for receiver in RECEIVERS:
        stem=f'UrbanNav-HK-Medium-Urban-1.{receiver}'
        info=archive.getinfo(stem+'.nmea')
        if info.file_size>20_000_000: raise ValueError('unexpected member size')
        with archive.open(stem+'.nmea') as f: fixes,counts=load_nmea(f)
        indices,matched,offset=align_epochs(fixes.utc_unix_s,truth.utc_unix_s)
        aligned=fixes.loc[matched].copy(); target=truth_enu[indices[matched]]
        ecef=np.array([lla_to_ecef(*lla) for lla in aligned[['latitude_deg','longitude_deg','height_ellipsoid_m']].to_numpy()])
        enu=(ecef-base)@rot.T
        delta=enu-target; horizontal=np.linalg.norm(delta[:,:2],axis=1); err3d=np.linalg.norm(delta,axis=1)
        aligned[['east_m','north_m','up_m']]=enu
        aligned[['reference_east_m','reference_north_m','reference_up_m']]=target
        aligned['horizontal_error_m']=horizontal; aligned['error_3d_m']=err3d
        aligned['reference_time_offset_s']=offset[matched]
        imu_index=np.searchsorted(it,aligned.utc_unix_s.to_numpy()).clip(0,len(it)-1)
        prev=(imu_index-1).clip(0,len(it)-1)
        imu_index=np.where(np.abs(it[prev]-aligned.utc_unix_s.to_numpy())<np.abs(it[imu_index]-aligned.utc_unix_s.to_numpy()),prev,imu_index)
        aligned['nearest_imu_header_offset_s']=it[imu_index]-aligned.utc_unix_s.to_numpy()
        aligned.to_parquet(out/f'{receiver}-evaluation.parquet',index=False)
        fixes.to_parquet(out/f'{receiver}-fixes.parquet',index=False)
        report['receivers'][receiver]=dict(valid_fix_epochs=len(fixes),matched_reference_epochs=int(matched.sum()),unmatched_epochs=int((~matched).sum()),matched_fraction_of_reference=float(matched.sum()/len(truth)),utc_start_s=float(fixes.utc_unix_s.iloc[0]),utc_end_s=float(fixes.utc_unix_s.iloc[-1]),max_fix_gap_s=float(np.diff(fixes.utc_unix_s).max()),max_reference_offset_s=float(np.abs(offset[matched]).max()),horizontal_rmse_m=float(np.sqrt(np.mean(horizontal**2))),horizontal_p95_m=float(np.quantile(horizontal,.95)),horizontal_max_m=float(horizontal.max()),position_3d_rmse_m=float(np.sqrt(np.mean(err3d**2))),parser=counts,known_issue='F9P blackout documented in upstream issue 11; no missing fixes imputed' if receiver=='ublox.f9p' else 'not the documented standalone F9P receiver')
        common=aligned.utc_unix_s.between(*overlap).to_numpy()
        report['receivers'][receiver]['epochs_within_imu_truth_overlap']=int(common.sum())
        report['receivers'][receiver]['max_nearest_imu_offset_within_overlap_s']=float(np.max(np.abs(aligned.nearest_imu_header_offset_s.to_numpy()[common]))) if common.any() else None
        report['rinex'][receiver]=rinex_inventory(archive.read(stem+'.obs').decode('ascii'))
    # Truth is exported only into its explicitly named evaluator table.
    truth.to_parquet(out/'reference-truth.parquet',index=False)
    imu.to_parquet(out/'imu-native.parquet',index=False)
    write_json('reports/real_session_validation.json',report)
    write_json(out/'manifest.json',dict(provenance='recorded',session=report['session'],source_manifest='data/manifests/urbannav-medium.json',origin_lla_deg_m=origin,time_scale='UTC',gps_minus_utc_s=18,alignment_tolerance_s=.05,truth_is_evaluator_only=True,field_types='native 3-axis IMU + NMEA fixes; no fabricated satellite states'))
    return report
