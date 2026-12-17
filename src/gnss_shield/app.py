"""Dark local dashboard with three focused, source-specific workspaces."""
from pathlib import Path
import io
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from gnss_shield.evaluate import experiment, get_model
from gnss_shield.sim import FAMILIES
from gnss_shield.iq import generated_window, features, acquire, IQFormat, read_windows
from gnss_shield.sources import registry

COLORS = dict(reference='#E6EDF5', gnss='#E8B46A', fusion='#55B9CB', shield='#B4A1F4')
DASHES = dict(truth='longdash', naive_gnss='dot', unprotected_fusion='dash',
              statistics_only='solid', hybrid_shield='solid', naive_hold='dot',
              unprotected='dash', shield='solid')
SCENARIOS = dict(zip(FAMILIES, ['Clear sky', 'City reflections', 'One faulty satellite',
    'Slow position drift', 'Sudden position shift', 'Satellite signal lost', 'Signal returns',
    'Combined faults', 'Unusual signal strength']))
SCENARIO_HELP = dict(zip(FAMILIES, [
    'Start with normal reception to see how the three tracks usually compare.',
    'Buildings cause reflection errors. These are not labelled as a malicious attack.',
    'One satellite provides a bad range. Check whether excluding it helps.',
    'Position error grows slowly, making it harder for the checks to notice.',
    'Satellite measurements agree on a wrong position. Simple consistency checks can miss this.',
    'GNSS disappears for part of the run. Watch motion-sensor drift and uncertainty.',
    'Position is shifted from 36 to 83 seconds, then normal fixes return. Watch rejection and recovery.',
    'Several faults occur together. Protection can be worse than ordinary fusion.',
    'Signal-strength measurements change, without necessarily changing the route.']))
POLICIES = dict(unprotected_fusion='GNSS + motion sensor', statistics_only='Consistency checks',
                hybrid_shield='Shield')
STATES = dict(CLEAN='Using GNSS', SUSPECT='Checking GNSS', REJECT='GNSS rejected',
              DEGRADED='Coasting on motion sensors', RECOVERING='Checking recovery',
              UNKNOWN='Not enough information')
ERROR_HELP = 'Position error over the scored run, summarized as RMSE. Lower is better. It does not describe only the current replay second.'


@st.cache_resource
def model():
    return get_model()


@st.cache_data(show_spinner=False)
def simulation(family, seed, bias, evidence_revision=2):
    return experiment(family, seed, model(), imu_bias=bias)


@st.cache_data(show_spinner=False)
def generated_signal():
    raw, fmt, observations = generated_window()
    return raw, fmt, features(raw, fmt.sample_rate_hz), acquire(raw, fmt.sample_rate_hz, observations[0].prn)


def plot(fig, height=340, key=None):
    fig.update_layout(template='plotly_dark', height=height, paper_bgcolor='#000000',
        plot_bgcolor='#000000', font=dict(family='Segoe UI, sans-serif', color='#F5F5F5'),
        margin=dict(l=12, r=12, t=24, b=12), legend=dict(orientation='h', y=1.12),
        hovermode='closest')
    fig.update_xaxes(gridcolor='#252525', zerolinecolor='#3C3C3C')
    fig.update_yaxes(gridcolor='#252525', zerolinecolor='#3C3C3C')
    st.plotly_chart(fig, use_container_width=True, theme=None, key=key)


def route_figure(payload, mode, index):
    fig = go.Figure()
    series = [('truth', 'Reference', COLORS['reference']),
              ('naive_gnss', 'GNSS', COLORS['gnss']),
              ('unprotected_fusion', 'Fusion', COLORS['fusion'])]
    if mode != 'unprotected_fusion':
        series.append((mode, POLICIES[mode], COLORS['shield']))
    for name, label, color in series:
        track = payload[name][:index + 1]
        usable = payload.get(name + '_usable')
        if name == mode and usable is not None:
            visible = np.where(usable[:index + 1, None], track, np.nan)
            unreliable = np.where(~usable[:index + 1, None], track, np.nan)
            fig.add_trace(go.Scatter(x=unreliable[:, 0], y=unreliable[:, 1],
                name='Unreliable prediction', line=dict(color=color, dash='dot', width=1)))
            track = visible
        fig.add_trace(go.Scatter(x=track[:, 0], y=track[:, 1], name=label,
                                mode='lines', line=dict(color=color, width=2, dash=DASHES[name])))
    point = payload[mode][index]
    if payload.get(mode + '_usable', np.ones(len(payload['t']), bool))[index]:
        color = COLORS['shield'] if mode != 'unprotected_fusion' else COLORS['fusion']
        fig.add_trace(go.Scatter(x=[point[0]], y=[point[1]], mode='markers',
            marker=dict(color=color, size=8), showlegend=False,
            hovertemplate='Selected position<extra></extra>'))
        covariance = payload[mode + '_cov'][index]
        if np.isfinite(covariance).all():
            eigenvalues, axes = np.linalg.eigh(covariance)
            angle = np.linspace(0, 2 * np.pi, 65)
            ellipse = point[:, None] + axes @ (np.sqrt(np.maximum(eigenvalues, 0) * 5.991)[:, None]
                * np.array([np.cos(angle), np.sin(angle)]))
            fig.add_trace(go.Scatter(x=ellipse[0], y=ellipse[1], name='Modeled 95% ellipse',
                line=dict(color=color, width=1), hoverinfo='skip'))
    fig.update_layout(xaxis_title='East (m)', yaxis_title='North (m)')
    fig.update_yaxes(scaleanchor='x', scaleratio=1)
    return fig


def replay_action(action, end):
    if action == 'play':
        if st.session_state.replay_epoch >= end:
            st.session_state.replay_epoch = 0
        st.session_state.replay_playing = True
    elif action == 'pause':
        st.session_state.replay_playing = False
    else:
        st.session_state.replay_playing = False
        st.session_state.replay_epoch = end if action == 'end' else 0


def readable_reason(evidence):
    reasons = (
        ('awaiting confirmation', 'One motion disagreement: waiting for confirmation.'),
        ('IMU missing', 'Motion evidence is unavailable; this is not proof of spoofing.'),
        ('inertial coasting limit', 'The motion-only prediction is too stale to use.'),
        ('pre-update innovation', 'GNSS disagrees with the motion prediction.'),
        ('inconsistent pseudoranges', 'The satellite ranges disagree with each other.'),
        ('satellite excluded', 'A satellite was excluded after a consistency check.'),
        ('calibrated model', 'The measured signal features differ from the clean baseline.'),
        ('consecutive innovation checks', 'Waiting for several consistent fixes before trusting GNSS again.'),
        ('guarded re-anchoring', 'Fixes look consistent; GNSS is returning cautiously.'),
        ('recovery discrepancy', 'The returned fix is outside the recovery distance limit.'),
        ('GNSS unavailable', 'No usable GNSS fix is available.'))
    return ' '.join(text for token, text in reasons if token in evidence)


def evidence_view(row):
    """Show measured checks without presenting correlated tests as independent votes."""
    checks = []
    for label, score, limit, available in (
        ('Motion agreement', 'nis', 'nis_limit', bool(row.get('gnss_available', False)) and bool(row.get('imu_available', False))),
        ('Satellite range consistency', 'residual_statistic', 'residual_limit', row.get('residual_dof', 0) > 0),
        ('Signal feature baseline', 'ml_score', 'ml_limit', True)):
        value, threshold = row.get(score, np.nan), row.get(limit, np.nan)
        ready = available and pd.notna(value) and pd.notna(threshold)
        checks.append(dict(Check=label, Result=('Raised' if value > threshold else 'Within limit') if ready else 'Unavailable',
            Measurement=f'{value:.3f}' if ready else '—', Limit=f'{threshold:.3f}' if ready else '—'))
    st.dataframe(pd.DataFrame(checks), hide_index=True, use_container_width=True)
    excluded = row.get('satellite_excluded', -1)
    if pd.notna(excluded) and excluded >= 0:
        st.caption(f'Satellite {int(excluded)} was excluded before the post-exclusion range check.')
    st.caption('Checks can share the same measurements. A raised check indicates an anomaly, not a confirmed attack. The ellipse is modeled uncertainty, not a safety guarantee.')


def fault_intervals(times, labels):
    """Evaluator annotations for depiction only; never supplied to a runtime policy."""
    active = np.asarray(labels, bool)
    starts = np.flatnonzero(active & ~np.r_[False, active[:-1]])
    ends = np.flatnonzero(active & ~np.r_[active[1:], False])
    return [(times[a] - .5, times[b] + .5) for a, b in zip(starts, ends)]


def download_picker(files, key):
    choice, action = st.columns([3, 1.4], vertical_alignment='bottom')
    selected = choice.selectbox('Choose a file', list(files), key=key)
    filename, mime, build = files[selected]
    action.download_button('Download file', build(), filename, mime, use_container_width=True,
                           key=key + '_download')


def position_csv(payload, tables, mode):
    frame = tables[mode].copy()
    for name, key in [('reference', 'truth'), ('gnss', 'naive_gnss'), ('selected', mode)]:
        frame[name + '_east_m'] = payload[key][:, 0]
        frame[name + '_north_m'] = payload[key][:, 1]
    frame['selected_error_m'] = np.linalg.norm(payload[mode] - payload['truth'][:, :2], axis=1)
    return frame.to_csv(index=False)


def simulation_view():
    initial = dict(family='recovery', seed=42, mode='hybrid_shield', quality='low')
    st.session_state.setdefault('sim_active', initial)
    cfg = st.session_state.sim_active
    st.caption('Choose a scenario in the left panel, run it, then press Play to watch what happens.')
    with st.sidebar.form('scenario_controls', border=False):
        family = st.selectbox('Scenario', FAMILIES, index=FAMILIES.index(cfg['family']),
                             format_func=SCENARIOS.get, key='sim_family')
        with st.expander('More options'):
            seed = int(st.number_input('Repeatable seed', min_value=0, max_value=10000000, value=cfg['seed'], key='sim_seed',
                                      help='Keep this number unchanged to reproduce the same measurements.'))
            mode = st.selectbox('Method', list(POLICIES), index=list(POLICIES).index(cfg['mode']),
                               format_func=POLICIES.get, key='sim_policy')
            quality = st.selectbox('Motion-sensor bias', ['low', 'moderate', 'high'],
                                   index=['low', 'moderate', 'high'].index(cfg['quality']), key='sim_quality')
            st.caption('Defaults are ready to use. Higher sensor bias makes the estimate drift faster when GNSS is unavailable.')
        submitted = st.form_submit_button('Run scenario', type='primary', use_container_width=True)
    if submitted:
        fitted = model()
        if seed in fitted.train_groups or seed in fitted.calibration_groups:
            st.error('Use a seed outside training 100-107 and calibration 200-204.'); return
        cfg = dict(family=family, seed=seed, mode=mode, quality=quality)
        st.session_state.sim_active = cfg
        st.session_state.replay_playing = False
    bias = dict(low=.006, moderate=.03, high=.1)[cfg['quality']]
    with st.spinner('Computing the comparison...'):
        report, payload, tables, obs = simulation(cfg['family'], cfg['seed'], bias)
    mode = cfg['mode']; selected = report['methods'][mode]; end = len(payload['t']) - 1
    if submitted:
        st.session_state.replay_epoch = end
    st.caption(f"Simulation: {SCENARIOS[cfg['family']]} / {POLICIES[mode]}. Errors cover the full {end}-second run.")
    st.write(SCENARIO_HELP[cfg['family']])
    a, b, c = st.columns(3)
    a.metric('GNSS only error', f"{report['methods']['naive_gnss']['horizontal_rmse_m']:.2f} m", help=ERROR_HELP)
    b.metric('Selected method error', f"{selected['horizontal_rmse_m']:.2f} m", help=ERROR_HELP)
    c.metric('Worst error', f"{selected['max_m']:.2f} m", help='Largest position error at any point in the scored run.')
    detection = selected['detection']
    latency = detection['latency_median_s']
    st.caption(f"Simulated fault response: first-alert median {str(latency) + ' s' if latency is not None else 'unavailable'}; "
        f"missed events {detection['missed_events']}; clean-epoch false alarms {detection['clean_epoch_fpr']:.1%}. "
        'Fault annotations are evaluator knowledge, not detector inputs.')
    st.session_state.setdefault('replay_epoch', end)
    st.session_state.setdefault('replay_playing', False)
    a, b, c, _ = st.columns([1, 1, 1, 5])
    playing = st.session_state.replay_playing
    a.button('Pause' if playing else 'Play', key='play_replay', use_container_width=True,
             on_click=replay_action, args=('pause' if playing else 'play', end),
             help='Replay at two simulation seconds per second.')
    b.button('Reset', key='reset_replay', use_container_width=True, on_click=replay_action, args=('reset', end))
    c.button('Full route', key='end_replay', use_container_width=True, on_click=replay_action, args=('end', end))

    @st.fragment(run_every=.5 if st.session_state.replay_playing else None)
    def replay():
        if st.session_state.replay_playing:
            if st.session_state.replay_epoch >= end:
                st.session_state.replay_playing = False
                st.rerun()
            st.session_state.replay_epoch += 1
        epoch = st.slider('Replay time (s)', 0, end, key='replay_epoch')
        row = tables[mode].iloc[epoch]
        action = dict(ACCEPT_GNSS='Using the GNSS fix to update position.',
                      DOWNWEIGHT_GNSS='Using this fix cautiously, with less influence.',
                      REJECT_GNSS='Ignoring this GNSS fix and predicting motion.',
                      PREDICT_ONLY='No usable GNSS fix; predicting from motion sensors.').get(row.action, row.action)
        st.markdown(f'**{epoch} s / {STATES.get(row.status, row.status)}**')
        reason = readable_reason(row.evidence)
        st.caption(action + (' ' + reason if reason else ''))
        if not row.position_usable:
            st.warning('Position unavailable: the dotted prediction is unreliable. Its error is still scored.')
        with st.expander('Checks at this second'):
            evidence_view(row)
        plot(route_figure(payload, mode, epoch), 430, 'simulation_route')
        error = go.Figure()
        series = [('naive_gnss', 'GNSS', COLORS['gnss']), ('unprotected_fusion', 'Fusion', COLORS['fusion'])]
        if mode != 'unprotected_fusion': series.append((mode, POLICIES[mode], COLORS['shield']))
        for name, label, color in series:
            error.add_trace(go.Scatter(x=payload['t'], y=np.linalg.norm(payload[name] - payload['truth'][:, :2], axis=1),
                                      name=label, line=dict(color=color, dash=DASHES[name])))
        error.add_vline(x=epoch, line_dash='dot', line_color='#A0A0A0')
        for start, stop in fault_intervals(payload['t'], payload['labels']):
            error.add_vrect(x0=start, x1=stop, fillcolor='#AAAAAA', opacity=.12,
                line_width=0, annotation_text='Injected fault (simulation only)', annotation_position='top left')
        error.update_layout(xaxis_title='Time (s)', yaxis_title='Position error (m)')
        plot(error, 240, 'simulation_error')
    replay()

    with st.expander('Details: decisions, satellites and data'):
        integrity, satellites, provenance = st.tabs(['Decisions', 'Satellites', 'Source data'])
        with integrity:
            log = tables[mode]
            st.caption(f"Clean-epoch false alarms: {100 * selected['detection']['clean_epoch_fpr']:.1f}%. Trust is a heuristic index, not a spoofing probability.")
            trust = go.Figure(go.Scatter(x=payload['t'], y=log.trust, line=dict(color=COLORS['fusion'])))
            trust.update_layout(xaxis_title='Time (s)', yaxis_title='Trust index')
            plot(trust, 220)
            sigma = np.sqrt(np.trace(payload[mode + '_cov'], axis1=1, axis2=2))
            unc = go.Figure(go.Scatter(x=payload['t'], y=sigma, line=dict(color=COLORS['gnss'])))
            unc.update_layout(xaxis_title='Time (s)', yaxis_title='Modeled position uncertainty (m)')
            plot(unc, 220)
            st.dataframe(log, use_container_width=True)
        with satellites:
            st.dataframe(pd.DataFrame(dict(time_s=payload['t'], satellites=obs['features'][:, 3],
                mean_cn0_dbhz=obs['features'][:, 0], residual=obs['residual'],
                degrees_of_freedom=obs['dof'], excluded_satellite=obs['excluded'])), use_container_width=True)
            st.caption('Coherent deception can retain normal satellite residuals. These fields come from simulated satellite observations.')
        with provenance:
            st.json(dict(provenance='synthetic', train_groups=model().train_groups,
                         calibration_groups=model().calibration_groups, scenario=cfg['family'],
                         evaluation_seed=cfg['seed'], sensor_bias=cfg['quality'], method=mode,
                         features=model().feature_names))
            st.caption('The complete comparison is included in the downloadable run report. Reference positions are used only for evaluation.')
    with st.expander('Download results'):
        def tracks():
            buffer = io.BytesIO(); np.savez_compressed(buffer, **payload); return buffer.getvalue()
        def chart():
            full = route_figure(payload, mode, end)
            full.update_layout(template='plotly_dark', paper_bgcolor='#000000', plot_bgcolor='#000000')
            return full.to_html(include_plotlyjs=True)
        download_picker({
            'Position results (CSV)': ('positions.csv', 'text/csv', lambda: position_csv(payload, tables, mode)),
            'Run report (JSON)': ('evaluation.json', 'application/json', lambda: json.dumps(report, default=float, indent=2)),
            'Decision log (CSV)': ('epochs.csv', 'text/csv', lambda: tables[mode].to_csv(index=False)),
            'Settings (JSON)': ('scenario.json', 'application/json', lambda: json.dumps({**cfg, 'provenance': 'synthetic'})),
            'All tracks and covariance (NPZ)': ('tracks.npz', 'application/octet-stream', tracks),
            'Interactive route (HTML)': ('route.html', 'text/html', chart)}, 'sim_download')


def recorded_view():
    folder = Path('artifacts/recorded/urbannav-medium')
    audit_path = Path('reports/real_session_validation.json'); fusion_path = Path('reports/real_fusion.json')
    if not audit_path.exists() or not (folder / 'reference-truth.parquet').exists():
        st.info('No recorded session is prepared on this machine.')
        st.code('python -m gnss_shield.cli data preprocess --source urbannav\npython -m gnss_shield.cli evaluate --suite recorded')
        st.caption('Dataset acquisition is explicit. See README.md for the capped download command.'); return
    audit = json.loads(audit_path.read_text(encoding='utf-8'))
    if not fusion_path.exists():
        st.info('Run recorded evaluation to prepare the fusion comparison.')
        st.code('python -m gnss_shield.cli evaluate --suite recorded'); return
    results = json.loads(fusion_path.read_text(encoding='utf-8'))
    receivers = list(results['receivers'])
    receiver = st.sidebar.selectbox('Recorded GNSS receiver', receivers, index=receivers.index('ublox.f9p.splitter'), key='real_receiver',
        format_func=lambda x: {'ublox.f9p.splitter': 'Alternate F9P (more coverage)', 'ublox.f9p': 'F9P (long signal gap)', 'ublox.m8t.GC': 'M8T (large recorded errors)'}.get(x, x))
    method = st.sidebar.selectbox('Method', ['unprotected', 'shield'], key='real_method',
                         format_func=lambda x: 'GNSS + motion sensor' if x == 'unprotected' else 'Shield (experimental)')
    measured = results['receivers'][receiver]; selected = measured['metrics'][method]['test_after_prefix']
    ft = pd.read_parquet(measured['output_path'])
    st.caption('A real drive, replayed from saved measurements. Scores exclude the first two minutes. This is not a recorded spoofing attack.')
    if method == 'shield':
        st.warning('Experimental Shield can reject usable fixes and drift severely. Unusable predictions remain included in the errors.')
    a, b, c = st.columns(3)
    a.metric('GNSS only error', f"{measured['metrics']['naive_hold']['test_after_prefix']['horizontal_rmse_m']:.2f} m", help=ERROR_HELP + ' During missing fixes, GNSS holds its last position.')
    b.metric('Selected method error', f"{selected['horizontal_rmse_m']:.2f} m", help=ERROR_HELP)
    c.metric('Worst error', f"{selected['maximum_m']:.2f} m")
    fig = go.Figure(go.Scatter(x=ft.reference_e_m, y=ft.reference_n_m, name='SPAN reference', line=dict(color=COLORS['reference'], dash='longdash')))
    for name, label, color in [('naive_hold', 'GNSS hold', COLORS['gnss']), (method, 'Fusion' if method == 'unprotected' else 'Shield', COLORS['fusion'] if method == 'unprotected' else COLORS['shield'])]:
        east, north = ft[f'{name}_e_m'], ft[f'{name}_n_m']
        if name == 'shield':
            usable = ft.shield_position_usable
            fig.add_trace(go.Scatter(x=east.where(~usable), y=north.where(~usable),
                name='Unreliable prediction', line=dict(color=color, dash='dot', width=1)))
            east, north = east.where(usable), north.where(usable)
        fig.add_trace(go.Scatter(x=east, y=north, name=label, line=dict(color=color, dash=DASHES[name])))
    fig.update_layout(xaxis_title='East (m)', yaxis_title='North (m)'); fig.update_yaxes(scaleanchor='x', scaleratio=1)
    plot(fig, 430)
    error = go.Figure()
    for name, label, color in [('naive_hold', 'GNSS hold', COLORS['gnss']), (method, 'Fusion' if method == 'unprotected' else 'Shield', COLORS['fusion'] if method == 'unprotected' else COLORS['shield'])]:
        error.add_trace(go.Scatter(x=ft.t_rel_s, y=ft[f'{name}_error_m'], name=label, line=dict(color=color, dash=DASHES[name])))
    error.add_vrect(x0=0, x1=120, fillcolor='#A0A0A0', opacity=.08, line_width=0)
    error.update_layout(xaxis_title='Time from IMU start (s)', yaxis_title='Position error (m)')
    plot(error, 250)
    with st.expander('Inspect recorded decision'):
        index = st.slider('Recorded epoch', 0, len(ft) - 1, len(ft) - 1)
        row = ft.iloc[index]
        st.write(f"Shield: {STATES.get(row.status, row.status)} / {row.action}")
        st.caption('These checks describe experimental Shield, regardless of the track selected above.')
        if not row.shield_position_usable:
            st.warning('Position unavailable: Shield prediction is unreliable at this epoch.')
        evidence_view(row)
    with st.expander('Details: comparison, coverage and source data'):
        st.dataframe(pd.DataFrame({name: value['test_after_prefix'] for name, value in measured['metrics'].items()}).T, use_container_width=True)
        st.caption(f"Shield usable outputs: {measured['shield_position_usable_fraction']:.1%}. Full errors still include unusable coasting. Noise and frame assumptions are documented in REAL_FUSION.md.")
        st.dataframe(ft[['utc_unix_s', 'status', 'action', 'nis', 'shield_coast_s', 'shield_horizontal_sigma_m', 'shield_position_usable']], use_container_width=True)
        st.caption('Raw-fix-only audit below uses different coverage from the full-timeline fusion comparison. Missing fixes are not filled in that audit.')
        st.dataframe(pd.DataFrame(audit['receivers']).T, use_container_width=True)
        st.json(dict(imu=audit['imu'], reference=audit['truth'], frame_check=measured['frame_check']))
        st.dataframe(pd.DataFrame(registry()).T, use_container_width=True)
    with st.expander('Download recorded results'):
        download_picker({
            'Position results (CSV)': ('recorded-track.csv', 'text/csv', lambda: ft.to_csv(index=False)),
            'Run report (JSON)': ('recorded-comparison.json', 'application/json', lambda: json.dumps(results, indent=2)),
            'Source audit (JSON)': ('recorded-audit.json', 'application/json', lambda: json.dumps(audit, indent=2))}, 'real_download')


def signal_view():
    clips = []
    for path in Path('data/manifests').glob('*.json'):
        item = json.loads(path.read_text(encoding='utf-8'))
        if item.get('source') == 'texbat' and Path(item.get('path', 'missing')).is_file(): clips.append(item)
    options = ['Generated C/A fixture'] + (['TEXBAT recorded excerpt'] if clips else [])
    if len(options)>1:
        source = st.sidebar.selectbox('Signal source', options, key='signal_source',
            format_func=lambda name: 'Example signal' if name=='Generated C/A fixture' else 'Recorded TEXBAT samples')
    else:
        source = options[0]
        st.sidebar.caption('Source: generated example signal.')
    if source == 'Generated C/A fixture':
        raw, fmt, feat, acq = generated_signal(); metadata = vars(fmt)
        st.caption('A generated GPS-code sample for inspecting the signal. It does not calculate the navigation route.')
    else:
        metadata = clips[0]
        fmt = IQFormat(metadata['sample_rate_hz'], metadata['dtype'], metadata['endianness'], metadata['iq_order'], 1575.42e6, 'recorded')
        raw = next(read_windows(metadata['path'], fmt)); feat = features(raw, fmt.sample_rate_hz); acq = None
        st.caption('Recorded TEXBAT samples. Showing one small window; there is no paired reference route.')
    a, b, c = st.columns(3)
    a.metric('Sample rate', f'{fmt.sample_rate_hz / 1e6:.3f} MHz')
    b.metric('Samples analysed', f'{len(raw):,}')
    c.metric('Window analysed', f'{1000 * len(raw) / fmt.sample_rate_hz:.2f} ms')
    wave = go.Figure()
    for values, label, color in [(raw.real, 'I', COLORS['fusion']), (raw.imag, 'Q', COLORS['gnss'])]:
        wave.add_trace(go.Scatter(x=np.arange(min(len(raw), 2000)) / fmt.sample_rate_hz, y=values[:2000], name=label, line=dict(color=color, dash='solid' if label=='I' else 'dot')))
    wave.update_layout(xaxis_title='Time (s)', yaxis_title='Sample amplitude')
    plot(wave, 280)
    psd = go.Figure(go.Scatter(x=feat['frequency_hz'] / 1e6, y=10 * np.log10(np.maximum(feat['psd'], 1e-30)), name='Spectrum', line=dict(color=COLORS['fusion'])))
    psd.update_layout(xaxis_title='Baseband frequency (MHz)', yaxis_title='PSD (dB source units squared/Hz)')
    plot(psd, 280)
    with st.expander('More signal details'):
        if acq:
            corr = go.Figure(go.Scatter(y=acq['correlation'], line=dict(color=COLORS['shield'])))
            corr.update_layout(xaxis_title='Code phase (samples)', yaxis_title='Correlation power'); plot(corr, 230)
            st.json({k: v for k, v in acq.items() if k != 'correlation'})
        else:
            st.caption('Code acquisition at the recorded 25 MHz rate is outside this bounded adapter; recorded analysis here is PSD/power only.')
        st.json(metadata)
        st.json({k: v for k, v in feat.items() if k not in ('frequency_hz', 'psd')})


def main():
    st.set_page_config(page_title='GNSS Shield', page_icon='🛰️', layout='wide', initial_sidebar_state='expanded')
    st.markdown('''<style>
    .stApp {font-family: "Segoe UI", sans-serif;}
    .block-container {max-width: 1280px; padding-top: 4rem; padding-bottom: 2rem;}
    h1 {font-size: 2rem !important; letter-spacing: -.03em;}
    div[data-testid="stMetric"] {padding: .5rem 0 .8rem; border-bottom: 1px solid #2A2A2A;}
    div[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums; font-size: 1.8rem;}
    button[data-testid^="stBaseButton-primary"]:not(:disabled) {background: #F5F5F5 !important; color: #111111 !important; border-color: #F5F5F5; opacity: 1;}
    button[data-testid^="stBaseButton-primary"]:not(:disabled):hover {background: #DADADA !important; color: #000000 !important; border-color: #DADADA;}
    button[data-testid^="stBaseButton-primary"] * {color: inherit !important; opacity: 1;}
    button[data-testid^="stBaseButton-"]:disabled {background: #303030 !important; color: #C7C7C7 !important; border-color: #505050; opacity: 1; cursor: not-allowed;}
    button[data-testid^="stBaseButton-"]:disabled * {color: inherit !important; opacity: 1;}
    button:focus-visible {outline: 2px solid #F5F5F5; outline-offset: 3px;}
    @media (max-width: 640px) {.block-container {padding-top: 3.5rem;}}
    </style>''', unsafe_allow_html=True)
    st.title('GNSS Shield')
    st.caption('Compare navigation when satellite positioning becomes unreliable.')
    view = st.sidebar.radio('Workspace', ['Simulation', 'Recorded replay', 'Signal lab'], key='workspace')
    st.sidebar.divider()
    if view != 'Simulation': st.session_state.replay_playing = False
    if view == 'Simulation': simulation_view()
    elif view == 'Recorded replay': recorded_view()
    else: signal_view()


if __name__ == '__main__':
    main()
