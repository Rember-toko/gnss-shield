from datetime import datetime, timezone
import numpy as np
import pandas as pd
import pynmea2
import pytest
from gnss_shield.recorded import dms,load_truth,load_imu,load_nmea,align_epochs,rinex_inventory


def sentence(kind,fields):
    return str(getattr(pynmea2,kind)('GN',kind,fields))


def nmea_rows():
    yield sentence('RMC',['023255.00','A','2218.00000','N','11410.00000','E','0','0','170521','','','A'])
    for tm in ['023255.00','023256.00']:
        yield sentence('GGA',[tm,'2218.00000','N','11410.00000','E','1','08','1.0','9.0','M','-1.6','M','',''])


def test_nmea_time_and_ellipsoid_height():
    d,c=load_nmea(nmea_rows())
    assert len(d)==2 and c['checksum_or_parse_failures']==0
    assert d.utc_unix_s.iloc[0]==datetime(2021,5,17,2,32,55,tzinfo=timezone.utc).timestamp()
    assert d.height_ellipsoid_m.iloc[0]==pytest.approx(7.4)
    assert d.latitude_deg.iloc[0]==pytest.approx(22.3)
    assert 'reference' not in ' '.join(d.columns)


def test_bad_checksum_not_accepted():
    lines=list(nmea_rows())
    damaged=lines[1][:-2]+('00' if not lines[1].endswith('00') else '01')
    d,c=load_nmea(lines+[damaged])
    assert len(d)==2 and c['checksum_or_parse_failures']==1


def test_no_date_is_not_guessed():
    with pytest.raises(ValueError,match='no valid dated'):
        load_nmea(list(nmea_rows())[1:])


def test_reference_alignment_does_not_extrapolate_or_bridge_gap():
    ix,keep,dt=align_epochs([0.,1.,2.,50.,101.],[0.,1.,100.])
    np.testing.assert_array_equal(keep,[True,True,False,False,False])
    with pytest.raises(ValueError): align_epochs([1.,1.],[0.,1.])


def test_dms_sign_and_invalid_components():
    assert dms(-22,18,0)==pytest.approx(-22.3)
    with pytest.raises(ValueError): dms(22,60,0)


def test_truth_gps_utc_rejects_wrong_offset(tmp_path):
    p=tmp_path/'truth.txt'
    line='1621218775 2158 95593 22 18 0 114 10 0 10 0 0 0 0 0 0 0 0 0 2\n'
    nextline=line.replace('1621218775','1621218776').replace('95593','95594')
    p.write_text('header\nunits\n'+line+nextline)
    assert len(load_truth(p))==2
    p.write_text('header\nunits\n'+line.replace('1621218775','1621218793')+nextline.replace('1621218776','1621218794'))
    with pytest.raises(ValueError,match='GPS/UTC'): load_truth(p)


def test_rinex_time_is_gps_not_utc():
    text='     3.03           OBSERVATION DATA\n2021 5 17 GPS TIME OF FIRST OBS\nEND OF HEADER\n> 2021 5 17 2 33 13.0 0 20\n> 2021 5 17 2 33 14.0 0 21\n'
    r=rinex_inventory(text)
    assert r['utc_start_s']==1621218775.
    with pytest.raises(ValueError,match='time scale'): rinex_inventory(text.replace('GPS','UTC'))


def test_imu_nanosecond_precision_and_quaternion_validation(tmp_path):
    stamps=np.array([1621218775548635005,1621218775551135005],dtype=np.int64)
    fields={'%time':stamps+300000,'field.header.stamp':stamps}
    for c in 'xyzw': fields[f'field.orientation.{c}']=np.full(2,1. if c=='w' else 0.)
    for kind in ('angular_velocity','linear_acceleration'):
        for c in 'xyz': fields[f'field.{kind}.{c}']=np.zeros(2)
    path=tmp_path/'imu.csv'; pd.DataFrame(fields).to_csv(path,index=False)
    parsed=load_imu(path)
    np.testing.assert_array_equal(parsed.utc_unix_ns,stamps)
    fields['field.orientation.w']=np.full(2,2.)
    pd.DataFrame(fields).to_csv(path,index=False)
    with pytest.raises(ValueError,match='quaternions'): load_imu(path)
