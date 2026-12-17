import json
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from gnss_shield.evaluate import get_model
from gnss_shield.mission.model import Clock, build, received, replay_settings
from gnss_shield.mission.views import topology


def test_clock_is_wall_time_based_and_stops_at_end():
    clock = Clock()
    clock.play(100,120,5)
    assert clock.read(101.7,120)==8
    clock.seek(45)
    assert clock.read(999,120)==45
    clock.play(1000,120,10)
    assert clock.read(1010,120)==120 and not clock.running
    clock.play(1011,120,1)
    assert clock.read(1012,120)==1


def test_shared_geometry_seeded_replay_and_link_recovery():
    model = get_model()
    a = build('Link isolation',42,model,20)
    b = build('Link isolation',42,model,20)
    assert a.export()==b.export()
    archive=json.loads(a.export())
    assert archive['schema_version']==1 and len(archive['satellites_ecef_m'])==21
    log=a.receivers['RX-A']
    assert log.event_id.is_unique and log.sequence.is_monotonic_increasing
    assert list(log.age_s.iloc[[5,6,13,14]])==[0,1,8,0]
    assert received(a,'RX-A',13).sequence==5
    assert ('RX-A','Station') not in topology(a,13)[2]
    assert ('RX-A','Station') in topology(a,14)[2]
    assert ('RX-B','Station') in topology(a,13)[2]
    assert np.all(log.range_count==np.isfinite(a.ranges['RX-A']).sum(axis=1))
    assert 'fault' not in log and 'fault' in archive['evaluation']['RX-A'][0]


def test_regional_case_has_two_distinct_receiver_histories():
    m=build('Regional anomaly',42,get_model(),20)
    assert m.evaluation['RX-A'].fault.equals(m.evaluation['RX-B'].fault)
    assert not np.allclose(m.ranges['RX-A'],m.ranges['RX-B'])
    for log in m.receivers.values():
        assert log.action.iloc[6]=='REJECT_GNSS'


def test_mission_guided_scene_and_workspace_switch():
    app=AppTest.from_file('src/gnss_shield/mission/app.py',default_timeout=120).run()
    assert not app.exception
    app.selectbox(key='bookmark').select('Disturbance window').run()
    assert app.slider(key='cursor').value==36
    assert any(m.value=='REJECT' for m in app.metric)
    next(r for r in app.radio if r.label=='Console view').set_value('Evidence').run()
    assert 'Above limit' in app.dataframe[0].value.Result.values
    next(r for r in app.radio if r.label=='Workspace').set_value('Command uplink').run()
    assert not app.exception and any(b.label=='Run comparison' for b in app.button)

def test_replay_accepts_only_supported_mission_contract():
    run = {'schema_version':1,'scenario_id':'v1/Link isolation/42/120'}
    assert replay_settings(run)==('Link isolation',42)
    for bad in ([], {}, dict(run,schema_version=2), dict(run,scenario_id='v1/Link isolation/42/9999')):
        with pytest.raises(ValueError):
            replay_settings(bad)
