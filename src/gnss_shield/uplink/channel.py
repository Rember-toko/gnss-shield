"""Synthetic analytic pass and additive full-band interference channel."""
import numpy as np
from scipy.signal import fftconvolve, firwin
from .waveform import FS, BURST_SAMPLES, modulate
from .hopping import frequency


def expected_carrier(time_s):
    # A bounded local segment of a pass; not an orbital propagator.
    return 220. - 18. * time_s


def transmit(raw, time_s, tx_channel, count, snr_db, js_db, kind, rng,
             oscillator_hz=3., collision_raw=None):
    frequency_hz = frequency(tx_channel, count)
    carrier = expected_carrier(time_s) + oscillator_hz
    # Vary actual propagation delay within acquisition's documented search bound.
    delay = 650 + int(30 * np.sin(time_s / 5))
    signal = modulate(raw, frequency_hz + carrier, delay)
    received = signal.copy()
    power = float(np.mean(np.abs(signal)**2))
    noise_variance = power / 10**(snr_db / 10)
    received += np.sqrt(noise_variance / 2) * (rng.normal(size=len(signal)) + 1j * rng.normal(size=len(signal)))
    interference = np.zeros_like(signal)
    if kind in ('narrowband', 'partial_band', 'broadband'):
        white = rng.normal(size=len(signal)) + 1j * rng.normal(size=len(signal))
        if kind == 'broadband':
            interference = white
        else:
            bandwidth = 1400 if kind == 'narrowband' else 6500
            interference = fftconvolve(white, firwin(97, bandwidth, fs=FS), mode='same')
            # Interferer centered at the fixed-link channel, not the secret hop.
            interference *= np.exp(2j * np.pi * (frequency(0, count) + expected_carrier(time_s)) * np.arange(len(signal)) / FS)
        interference *= np.sqrt(power * 10**(js_db / 10) / max(np.mean(np.abs(interference)**2), 1e-12))
        received += interference
    if collision_raw is not None:
        # Same-channel independent overlapping transmission, not a packet drop flag.
        interference = modulate(collision_raw, frequency_hz + carrier + 80., delay + 90, amplitude=1.4)
        received += interference
    return received, dict(signal_power=power, noise_power=noise_variance,
                          interference_power=float(np.mean(np.abs(interference)**2)),
                          injected_carrier_hz=carrier, delay_samples=delay)
