"""CPU-bounded channelized BPSK modem. Features are estimated from samples."""
import numpy as np
from scipy.signal import fftconvolve, firwin
from .security import HEADER, MAX_FRAME

FS = 38400
SYMBOL_RATE = 2400
SPS = FS // SYMBOL_RATE
# Public known training symbols, not an authentication credential.
PREAMBLE_BITS = np.unpackbits(np.frombuffer(bytes.fromhex('d391c5a76e284bf019adc75283e64ab9'), dtype=np.uint8))
PREAMBLE = 1. - 2. * PREAMBLE_BITS.astype(float)
TRAINING = np.repeat(PREAMBLE, SPS)
LPF = firwin(97, 2800., fs=FS)
BURST_SAMPLES = int(.49 * FS)


def modulate(raw, carrier_hz, delay_samples=700, amplitude=1.):
    bits = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))
    symbols = np.r_[PREAMBLE, 1. - 2. * bits.astype(float)]
    signal = np.repeat(symbols, SPS).astype(complex)
    if delay_samples < 0 or delay_samples + len(signal) > BURST_SAMPLES:
        raise ValueError('Frame exceeds fixed burst duration')
    out = np.zeros(BURST_SAMPLES, dtype=complex)
    out[delay_samples:delay_samples + len(signal)] = amplitude * signal
    return out * np.exp(2j * np.pi * carrier_hz * np.arange(len(out)) / FS)


def decode(received, tune_hz):
    """No injected timing/carrier values or source annotations enter decoding."""
    t = np.arange(len(received)) / FS
    baseband = fftconvolve(received * np.exp(-2j * np.pi * tune_hz * t), LPF, mode='same')
    # BPSK squaring removes the ±1 data; estimate doubled carrier from samples.
    nfft = 2 ** int(np.ceil(np.log2(len(baseband) * 4)))
    spectrum = np.abs(np.fft.fft(baseband**2, n=nfft))
    freqs = np.fft.fftfreq(nfft, 1 / FS)
    search = np.flatnonzero(np.abs(freqs) < 2400)
    peak = search[np.argmax(spectrum[search])]
    estimate = float(freqs[peak] / 2)
    corrected = baseband * np.exp(-2j * np.pi * estimate * t)
    corr = fftconvolve(corrected, TRAINING[::-1], mode='valid')
    energy = fftconvolve(np.abs(corrected)**2, np.ones(len(TRAINING)), mode='valid')
    normalized = np.abs(corr) / np.sqrt(np.maximum(energy * len(TRAINING), 1e-12))
    # Restrict training search to supported arrival-delay bounds, not a truth timestamp.
    limit = min(len(normalized), 2500)
    start = int(np.argmax(normalized[:limit]))
    quality = float(normalized[start])
    phase = np.angle(corr[start])
    aligned = (corrected[start:] * np.exp(-1j * phase)).real
    count = len(aligned) // SPS
    symbols = aligned[:count * SPS].reshape(-1, SPS).mean(axis=1)
    payload_bits = (symbols[len(PREAMBLE):] < 0).astype(np.uint8)
    packed = np.packbits(payload_bits).tobytes()
    raw = None
    reason = 'PREAMBLE_NOT_ACQUIRED'
    if quality >= .48 and len(packed) >= HEADER.size:
        try:
            size = HEADER.unpack(packed[:HEADER.size])[-1]
            total = HEADER.size + size + 4
            if HEADER.size + 20 <= total <= MAX_FRAME and total <= len(packed):
                raw = packed[:total]
                reason = 'DECODED'
            else:
                reason = 'DECODE_LENGTH_FAILED'
        except (ValueError, IndexError):
            reason = 'DECODE_LENGTH_FAILED'
    training = corrected[start:start + len(TRAINING)] * np.exp(-1j * phase)
    residual = training - TRAINING
    variance = float(np.mean(np.abs(residual)**2))
    # Resolution + noise floor; uncertainty is modeled, not a safety bound.
    sigma = max(2., float(np.sqrt(variance) * 8))
    return dict(raw=raw, reason=reason, carrier_hz=estimate,
                carrier_sigma_hz=sigma, correlation=quality, start_sample=start,
                baseband=baseband, corrected=corrected)
