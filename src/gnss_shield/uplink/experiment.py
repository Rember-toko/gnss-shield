"""Run bounded, offline receiver experiments over generated I/Q."""
from collections import Counter
from dataclasses import asdict, replace
import hashlib
import time

import numpy as np

from . import VERSION
from .admission import Scheduler
from .channel import expected_carrier, transmit
from .contracts import Config, Observation, json_safe
from .hopping import HopClock, SLOT_S, channel, frequency
from .security import Receiver, Transmitter, crc_frame, parse, verify_ack
from .waveform import FS, decode


def run(config: Config, *, capture=True):
    if config.mode != 'waveform':
        raise ValueError('Only sample-level experiments are currently supported.')
    started = time.perf_counter()
    context = str(config.seed)
    ground = Transmitter(context, config.station)
    station1 = ground if config.station == 1 else Transmitter(context, 1)
    station2 = ground if config.station == 2 else Transmitter(context, 2)
    receiver = Receiver(context)
    clock = HopClock(config.clock_offset_slots)
    scheduler = Scheduler(config.policy, config.queue_size, config.verify_per_slot, config.deadline_s)
    events, truth, link = [], [], []
    capture_data = None
    previous = None
    attempts = 0
    slots = int(config.duration_s / SLOT_S)
    for slot in range(slots):
        now = slot * SLOT_S
        if config.scenario == 'clock_drift' and slot == slots // 3:
            clock.offset += 5
        tx_channel = channel(context, slot, config.channels, config.hopping)
        hypotheses = clock.hypotheses(slot) if config.hopping else [slot]
        command, argument = config.command, config.argument
        ground_now = ground
        eligible = True
        if config.scenario == 'unsafe_commands' and slot % 3 != 2:
            ground_now = station2 if slot % 3 == 0 else station1
            command, argument, eligible = 'SET_PAYLOAD_POWER', 1, False
        legitimate = ground_now.send(command, argument)
        batches = []
        if config.scenario in ('flood', 'combined', 'matched_flood'):
            # Independent receive windows within a modeled scheduling epoch.
            batches.extend((crc_frame(legitimate[:-5] + bytes([legitimate[-5] ^ 1])),
                            'invalid_tag', False, 3. if config.scenario == 'matched_flood'
                            else (-1)**i * (75 + i % 10 * 15))
                           for i in range(config.flood_per_slot))
        if config.scenario == 'tamper_replay' and previous is not None:
            batches.append((previous, 'replay', False, 3.))
            batches.append((crc_frame(legitimate[:-5] + bytes([legitimate[-5] ^ 1])),
                            'tampered', False, 3.))
        batches.append((legitimate, 'authorized' if eligible else 'forbidden',
                        eligible, 25. if config.scenario == 'benign_drift' else 3.))
        if config.scenario == 'matched_flood':
            order = np.random.default_rng(np.random.SeedSequence([config.seed, slot, 999]))
            order.shuffle(batches)
        previous = legitimate
        tuned = [(h, channel(context, h, config.channels, config.hopping)) for h in hypotheses]
        distinct = dict((index, h) for h, index in reversed(tuned))
        kind = 'narrowband' if config.scenario == 'combined' else config.scenario
        captured_hypotheses = {}
        for index, (raw, label, is_legitimate, offset) in enumerate(batches):
            rng = np.random.default_rng(np.random.SeedSequence([config.seed, slot, index]))
            collision = None
            if config.scenario == 'collision' and slot % 2:
                collision = crc_frame(raw[:-5] + bytes([raw[-5] ^ 1]))
            samples, injected = transmit(raw, now, tx_channel, config.channels, config.snr_db,
                                         config.js_db, kind, rng, offset, collision)
            token = len(events)
            truth.append(dict(token=token, input_class=label, eligible=is_legitimate,
                              tx_channel=tx_channel, **injected))
            event = dict(token=token, slot=slot, time_s=now, verdict='PREAMBLE_NOT_ACQUIRED')
            events.append(event)
            best, strongest = None, None
            for rx_channel, hypothesis in distinct.items():
                estimate = expected_carrier(now) + frequency(rx_channel, config.channels)
                decoded = decode(samples, estimate)
                attempts += 1
                candidate = (decoded, rx_channel, hypothesis)
                if strongest is None or decoded['correlation'] > strongest[0]['correlation']:
                    strongest = candidate
                if decoded['raw'] is not None:
                    try:
                        parse(decoded['raw'])
                    except ValueError:
                        continue
                    if best is None or decoded['correlation'] > best[0]['correlation']:
                        best = candidate
            decoded, rx_channel, hypothesis = best or strongest
            event.update(correlation=decoded['correlation'], carrier_residual_hz=decoded['carrier_hz'],
                         channel=rx_channel, verdict=decoded['reason'], decoded=decoded['raw'] is not None)
            if decoded['raw'] is not None:
                observation = Observation(decoded['raw'], now, decoded['carrier_hz'],
                                          decoded['carrier_sigma_hz'], 0., decoded['correlation'])
                captured_hypotheses[token] = hypothesis
                for dropped, reason in scheduler.offer(observation, token):
                    events[dropped]['verdict'] = reason
            if capture and raw == legitimate and slot == slots // 2:
                capture_data = dict(token=token, sample_rate_hz=FS, iq=samples)
        selected, expired = scheduler.take(now)
        for token, reason in expired:
            events[token]['verdict'] = reason
        authenticated_hypothesis = None
        for pending in selected:
            token = pending.token
            outcome = receiver.process(pending.observation.raw, now)
            events[token].update(outcome, verification_s=now, latency_s=now - pending.observation.arrival_s)
            if outcome['executed']:
                frame = parse(pending.observation.raw)
                events[token]['ack_verified'] = verify_ack(context, frame.station, frame.session,
                                                           frame.sequence, outcome['ack'], outcome['ack_tag'])
            if outcome['authenticated'] and outcome['verdict'] != 'REPLAY_REJECTED':
                authenticated_hypothesis = captured_hypotheses.get(token, authenticated_hypothesis)
        link.append(dict(slot=slot, time_s=now, state=clock.finish(slot, authenticated_hypothesis),
                         rx_channels=list(distinct), queue_depth=len(scheduler.pending)))
    for pending in scheduler.pending:
        events[pending.token]['verdict'] = 'RUN_ENDED_PENDING'
    accepted = [e for e, t in zip(events, truth) if t['eligible'] and e.get('executed')]
    generated = sum(t['eligible'] for t in truth)
    delivery = len(accepted) / generated if generated else None
    decoded_legitimate = sum(t['eligible'] and e.get('decoded', False) for e, t in zip(events, truth))
    metrics = dict(generated=generated, delivered=len(accepted), delivery_fraction=delivery,
                   decoded_legitimate=decoded_legitimate,
                   decoded_legitimate_not_executed=decoded_legitimate - len(accepted),
                   scheduler_score_evaluations=scheduler.work,
                   unauthorized_executions=sum(bool(e.get('executed')) and not t['eligible']
                                               for e, t in zip(events, truth)),
                   verdicts=dict(Counter(e['verdict'] for e in events)),
                   verification_attempts=sum('verification_s' in e for e in events),
                   acquisition_attempts=attempts, queue_peak=scheduler.max_depth,
                   median_queue_latency_s=float(np.median([e['latency_s'] for e in accepted])) if accepted else None,
                   elapsed_s=time.perf_counter() - started)
    return dict(version=VERSION, config=asdict(config), config_sha256=config.digest(),
                metrics=metrics, events=events, evaluator=truth, link=link,
                final_state=receiver.state, capture=capture_data)


def compare(config):
    for policy in ('conventional', 'candidate'):
        for hopping in (False, True):
            yield run(replace(config, policy=policy, hopping=hopping), capture=False)


def exportable(result):
    output = dict(result)
    captured = output.pop('capture', None)
    if captured:
        iq = captured['iq']
        output['capture'] = {k: v for k, v in captured.items() if k != 'iq'} | {
            'iq_sha256': hashlib.sha256(iq.tobytes()).hexdigest()}
    return json_safe(output)
