"""Compact comparison workbench for the offline uplink experiments."""
from dataclasses import replace
import json

import numpy as np
import pandas as pd
import plotly.express as px
from scipy.signal import welch
import streamlit as st

from gnss_shield.uplink.contracts import Config
from gnss_shield.uplink.experiment import exportable, run

SCENARIOS = {
    'Clean link': ('clean', 'Both receivers should deliver commands on an unobstructed link.'),
    'Command verification': ('tamper_replay', 'See what happens to altered and previously accepted frames.'),
    'Command permissions': ('unsafe_commands', 'See how the receiver handles authenticated commands that lack permission or fail a safety check.'),
    'Flooding': ('matched_flood', 'Both receivers use a fixed link. All transmitters share the same modeled carrier offset.'),
    'Narrowband interference': ('narrowband', 'Both receivers use the same scheduler. Compare fixed frequency with hopping.'),
    'Broadband interference': ('broadband', 'Interference spans the modeled band. Compare fixed frequency with hopping.'),
    'Combined stress': ('combined', 'Compare the conventional fixed link with both defenses enabled.'),
}
LEVELS = {
    'matched_flood': ('Extra frames per scheduling epoch', (0, 3, 7, 12, 18, 24)),
    'narrowband': ('Interference-to-signal ratio (dB)', (-12, -6, 0, 6, 12, 18)),
    'broadband': ('Interference-to-signal ratio (dB)', (-12, -6, 0, 6, 12, 18)),
    'combined': ('Interference-to-signal ratio (dB)', (-12, -6, 0, 6, 12, 18)),
}
QUEUE = {'QUEUE_OVERFLOW', 'ADMISSION_REPLACED', 'DEADLINE_EXPIRED', 'RUN_ENDED_PENDING',
         'INGRESS_LIMIT', 'AUTHENTICATED_RATE_LIMIT'}
RADIO = {'PREAMBLE_NOT_ACQUIRED', 'DECODE_LENGTH_FAILED', 'CRC_FAILED',
         'FRAME_LENGTH', 'FRAME_ADDRESS_OR_VERSION'}
COLORS = ['#777F8B', '#168C83']


def variants(config):
    scenario = config.scenario
    if scenario == 'matched_flood':
        return {'Conventional': replace(config, hopping=False, policy='conventional'),
                'Shield scheduler': replace(config, hopping=False, policy='candidate')}
    if scenario in ('narrowband', 'broadband'):
        return {'Fixed frequency': replace(config, hopping=False, policy='conventional'),
                'Frequency hopping': replace(config, hopping=True, policy='conventional')}
    return {'Conventional receiver': replace(config, hopping=False, policy='conventional'),
            'Satellite Shield': replace(config, hopping=True, policy='candidate')}


def settings(scenario, seed, level):
    return Config(seed=seed, duration_s=3, scenario=scenario, queue_size=8,
                  flood_per_slot=level if scenario == 'matched_flood' else 10,
                  js_db=level if scenario in LEVELS and scenario != 'matched_flood' else 12)


def loss_counts(result):
    counts = dict.fromkeys(['Signal and frame', 'Queue and processing', 'Security and command'], 0)
    for event, truth in zip(result['events'], result['evaluator']):
        if not truth['eligible'] or event.get('executed'):
            continue
        verdict = event['verdict']
        stage = ('Signal and frame' if verdict in RADIO else
                 'Queue and processing' if verdict in QUEUE else 'Security and command')
        counts[stage] += 1
    return counts


def signal_plots(record):
    samples, rate = record['iq'], record['sample_rate_hz']
    indices = np.arange(0, len(samples), 8)
    wave = pd.DataFrame({'Time (s)': indices / rate, 'I': samples[indices].real,
                         'Q': samples[indices].imag})
    st.caption(f"Captured I/Q from receive window {record['token']}")
    st.plotly_chart(px.line(wave, x='Time (s)', y=['I', 'Q']), use_container_width=True)
    freq, density = welch(samples, rate, nperseg=512, return_onesided=False)
    spectrum = pd.DataFrame({'Frequency (Hz)': np.fft.fftshift(freq),
                             'PSD (dB/Hz)': 10 * np.log10(np.maximum(np.fft.fftshift(density), 1e-20))})
    st.plotly_chart(px.line(spectrum, x='Frequency (Hz)', y='PSD (dB/Hz)'),
                    use_container_width=True)


def sweep(scenario, seed):
    rows = []
    axis, levels = LEVELS[scenario]
    progress = st.progress(0, text='Running matched severity comparisons')
    for index, level in enumerate(levels):
        totals = {}
        for offset in range(3):
            config = settings(scenario, (seed + offset) % 2**32, level)
            for name, variant in variants(config).items():
                metrics = run(variant, capture=False)['metrics']
                delivered, offered = totals.get(name, (0, 0))
                totals[name] = delivered + metrics['delivered'], offered + metrics['generated']
        for name, (delivered, offered) in totals.items():
            rows.append(dict(scenario=scenario, severity=level, severity_measure=axis,
                             first_seed=seed, seed_count=3, receiver=name, delivered=delivered,
                             offered=offered, fraction=delivered / offered))
        progress.progress((index + 1) / len(levels), text='Running matched severity comparisons')
    progress.empty()
    return rows


def workspace():
    st.title('Satellite Shield')
    st.caption('Virtual satellite receiver lab')
    choice = st.selectbox('Experiment', SCENARIOS)
    scenario, explanation = SCENARIOS[choice]
    st.caption(explanation)
    if scenario == 'combined':
        st.caption('Each epoch includes ten extra frames with different carrier offsets from the authorized transmitter.')
    axis, levels = LEVELS.get(scenario, ('Severity', (0,)))
    level = st.select_slider(axis, options=levels, value=levels[3]) if scenario in LEVELS else 0
    with st.expander('Experiment settings'):
        seed = st.number_input('Simulation seed', 0, 2**32 - 1, 42)
    if st.button('Run comparison', type='primary'):
        config = settings(scenario, seed, level)
        with st.spinner('Receiving and verifying simulated transmissions…'):
            st.session_state.shield_comparison = (
                scenario, level, seed, {name: run(variant) for name, variant in variants(config).items()})
        st.session_state.pop('shield_curve', None)

    completed = st.session_state.get('shield_comparison')
    if not completed or completed[:3] != (scenario, level, seed):
        st.info('Run the comparison to see which commands reach the spacecraft.')
        st.stop()

    results = completed[3]
    st.subheader('Legitimate commands delivered')
    for column, (name, result) in zip(st.columns(2), results.items()):
        metrics = result['metrics']
        column.metric(name, f"{metrics['delivered']} / {metrics['generated']}")
    comparison = pd.DataFrame({name: loss_counts(result) for name, result in results.items()})
    if comparison.to_numpy().sum():
        st.markdown('**Where legitimate commands were lost**')
        st.dataframe(comparison, use_container_width=True)
    else:
        st.caption('Both receivers delivered every eligible command in this run.')

    if scenario in ('tamper_replay', 'unsafe_commands'):
        labels = {'AUTH_FAILED': 'Authentication failed', 'REPLAY_REJECTED': 'Replay rejected',
                  'PERMISSION_DENIED': 'Permission denied', 'INTERLOCK_BLOCKED': 'Safety check blocked command',
                  'COMMAND_EXECUTED': 'Command executed'}
        decisions = pd.DataFrame({name: {label: result['metrics']['verdicts'].get(key, 0)
                                         for key, label in labels.items()}
                                  for name, result in results.items()})
        st.markdown('**Command decisions**')
        st.dataframe(decisions.loc[decisions.sum(axis=1) > 0], use_container_width=True)
    if any(result['metrics']['unauthorized_executions'] for result in results.values()):
        st.error('A disallowed command executed. Inspect the receiver decisions.')

    if scenario in LEVELS:
        if st.button('Run severity sweep'):
            st.session_state.shield_curve = sweep(scenario, seed)
        if st.session_state.get('shield_curve'):
            curve = pd.DataFrame(st.session_state.shield_curve)
            fig = px.line(curve, x='severity', y='fraction', color='receiver', line_dash='receiver',
                          markers=True, color_discrete_sequence=COLORS,
                          hover_data=['delivered', 'offered'],
                          labels={'severity': axis, 'fraction': 'Legitimate delivery', 'receiver': 'Receiver'})
            fig.update_yaxes(range=[-.04, 1.04], tickformat='.0%')
            st.plotly_chart(fig, use_container_width=True)
            st.caption('Three paired seeds per level, with 18 eligible commands per receiver. Overlapping curves indicate equal delivery.')
            st.download_button('Download sweep data', curve.to_csv(index=False), 'severity-sweep.csv', 'text/csv')

    with st.expander('Technical details'):
        selected = st.selectbox('Inspect receiver', list(results))
        result = results[selected]
        signal_plots(result['capture'])
        st.markdown('**Receiver decisions**')
        st.dataframe(pd.DataFrame(result['events']).drop(columns=['ack', 'ack_tag', 'state'], errors='ignore'),
                     use_container_width=True, hide_index=True)
        st.markdown('**Link and verification queue**')
        st.dataframe(pd.DataFrame(result['link']), use_container_width=True, hide_index=True)
        st.markdown('**Final spacecraft state**')
        st.json(result['final_state'])
        if st.checkbox('Show evaluator annotations'):
            st.dataframe(pd.DataFrame(result['evaluator']), use_container_width=True, hide_index=True)
        st.download_button('Download comparison trace', json.dumps(
            {name: exportable(r) for name, r in results.items()}, allow_nan=False),
            'comparison.json', 'application/json')


if __name__ == '__main__':
    st.set_page_config(page_title='Satellite Shield', layout='wide')
    workspace()
