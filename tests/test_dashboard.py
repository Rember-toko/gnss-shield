from pathlib import Path
from streamlit.testing.v1 import AppTest


def app():
    result=AppTest.from_file('src/gnss_shield/app.py',default_timeout=60).run()
    assert not result.exception
    return result


def test_simulation_run_controls_and_synchronized_replay():
    ui=app()
    assert ui.title[0].value=='GNSS Shield'
    assert ui.sidebar.radio(key='workspace').value=='Simulation'
    assert ui.sidebar.selectbox(key='sim_family').value=='recovery'
    ui.selectbox(key='sim_policy').select('statistics_only')
    next(button for button in ui.button if button.label=='Run scenario').click().run()
    assert not ui.exception
    assert ui.slider(key='replay_epoch').value==120
    assert any(expander.label=='More options' for expander in ui.expander)
    ui.slider(key='replay_epoch').set_value(36).run()
    assert not ui.exception
    assert any('36 s / GNSS rejected' in item.value for item in ui.markdown)
    ui.button(key='play_replay').click().run()
    assert ui.session_state['replay_playing']
    assert ui.slider(key='replay_epoch').value>36
    ui.button(key='play_replay').click().run()
    assert not ui.session_state['replay_playing']
    ui.button(key='end_replay').click().run()
    assert ui.slider(key='replay_epoch').value==120


def test_recorded_workspace_has_its_own_metrics_and_controls():
    ui=app()
    ui.radio(key='workspace').set_value('Recorded replay').run()
    assert not ui.exception
    assert not any(widget.label=='Scenario' for widget in ui.selectbox)
    if Path('artifacts/recorded/urbannav-medium/reference-truth.parquet').exists():
        ui.selectbox(key='real_receiver').select('ublox.m8t.GC').run()
        assert ui.sidebar.selectbox(key='real_receiver').value=='ublox.m8t.GC'
        ui.selectbox(key='real_method').select('shield').run()
        assert not ui.exception
        assert any('reject usable fixes' in warning.value for warning in ui.warning)
        assert any(float(metric.value.replace(' m','').replace(',',''))>1000 for metric in ui.metric if metric.label=='Selected method error')


def test_signal_workspace_is_independent_of_simulation():
    ui=app()
    ui.radio(key='workspace').set_value('Signal lab').run()
    assert not ui.exception
    assert not ui.slider
    assert any(metric.label=='Sample rate' for metric in ui.metric)
    assert not any(metric.label=='Selected method error' for metric in ui.metric)


def test_download_choices_produce_files_without_breaking_the_view():
    ui=app()
    for choice in ('Run report (JSON)', 'All tracks and covariance (NPZ)', 'Interactive route (HTML)'):
        ui.selectbox(key='sim_download').select(choice).run()
        assert not ui.exception
    ui.radio(key='workspace').set_value('Recorded replay').run()
    if Path('artifacts/recorded/urbannav-medium/reference-truth.parquet').exists():
        ui.selectbox(key='real_download').select('Source audit (JSON)').run()
        assert not ui.exception


def test_dark_theme_and_minimal_toolbar_are_configured():
    from streamlit import config
    assert config.get_option('theme.base')=='dark'
    assert config.get_option('theme.backgroundColor')=='#000000'
    assert config.get_option('client.toolbarMode')=='minimal'


def test_replay_explains_evidence_and_marks_stale_prediction():
    import json
    ui=app()
    assert any(item.label=='Checks at this second' for item in ui.expander)
    assert any('Fault annotations are evaluator knowledge' in item.value for item in ui.caption)
    figures=[json.loads(chart.proto.spec) for chart in ui.get('plotly_chart')]
    assert any('Injected fault (simulation only)' in str(figure) for figure in figures)
    ui.selectbox(key='sim_family').select('jam_or_dropout')
    next(button for button in ui.button if button.label=='Run scenario').click().run()
    ui.slider(key='replay_epoch').set_value(80).run()
    assert not ui.exception
    assert any('Position unavailable' in item.value for item in ui.warning)
    figures=[json.loads(chart.proto.spec) for chart in ui.get('plotly_chart')]
    route=figures[0]
    assert any(trace.get('name')=='Unreliable prediction' for trace in route['data'])
    assert not any(trace.get('hovertemplate')=='Selected position<extra></extra>' for trace in route['data'])
