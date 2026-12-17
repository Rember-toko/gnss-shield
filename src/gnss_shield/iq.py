"""Bounded digital I/Q analysis; there is no transmitter interface."""
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from scipy.signal import welch


def generate_ca_code(prn):
    """GPS L1 C/A Gold code (NRZ), PRNs 1..32, IS-GPS-200 G2 taps.

    Same public signal definition used by the optional MIT NEMESIS baseline;
    its notice remains in THIRD_PARTY.md. No transmitter or navigation encoder.
    """
    taps=((2,6),(3,7),(4,8),(5,9),(1,9),(2,10),(1,8),(2,9),(3,10),(2,3),
          (3,4),(5,6),(6,7),(7,8),(8,9),(9,10),(1,4),(2,5),(3,6),(4,7),
          (5,8),(6,9),(1,3),(4,6),(5,7),(6,8),(7,9),(8,10),(1,6),(2,7),(3,8),(4,9))
    if not isinstance(prn,(int,np.integer)) or not 1<=prn<=32:
        raise ValueError('PRN must be 1..32')
    a,b=taps[prn-1]; g1=np.ones(10,dtype=np.int8); g2=g1.copy(); code=np.empty(1023,dtype=np.int8)
    for k in range(1023):
        code[k]=1-2*int(g1[9]^g2[a-1]^g2[b-1])
        f1=g1[2]^g1[9]; f2=g2[1]^g2[2]^g2[5]^g2[7]^g2[8]^g2[9]
        g1[1:]=g1[:-1]; g1[0]=f1; g2[1:]=g2[:-1]; g2[0]=f2
    return code


@dataclass(frozen=True)
class IQFormat:
    sample_rate_hz: float
    dtype: str = 'complex64'
    endianness: str = 'little'
    order: str = 'IQ'
    center_frequency_hz: float | None = None
    provenance: str = 'synthetic'

    def __post_init__(self):
        if not np.isfinite(self.sample_rate_hz) or self.sample_rate_hz<=0:
            raise ValueError('positive sample rate required')
        if self.dtype not in ('complex64','complex128','int8_iq','int16_iq') or self.endianness not in ('little','big') or self.order not in ('IQ','QI'):
            raise ValueError('unsupported sample format')
        if self.provenance not in ('synthetic','recorded','hybrid_replay'):
            raise ValueError('explicit provenance required')

    @property
    def numpy_dtype(self):
        return np.dtype(('<' if self.endianness=='little' else '>')+dict(complex64='c8',complex128='c16',int8_iq='i1',int16_iq='i2')[self.dtype])

    @property
    def bytes_per_sample(self):
        return self.numpy_dtype.itemsize*(2 if '_iq' in self.dtype else 1)


def read_windows(path,fmt,chunk_samples=81920,start_sample=0,max_samples=None):
    size=Path(path).stat().st_size
    if size%fmt.bytes_per_sample: raise ValueError('truncated complex sample')
    count=size//fmt.bytes_per_sample
    if chunk_samples<=0 or chunk_samples>4_092_000 or start_sample<0 or start_sample>count:
        raise ValueError('invalid bounded sample window')
    if max_samples is not None and max_samples<0: raise ValueError('negative sample limit')
    end=count if max_samples is None else min(count,start_sample+max_samples)
    raw=np.memmap(path,mode='r',dtype=fmt.numpy_dtype)
    for i in range(start_sample,end,chunk_samples):
        j=min(end,i+chunk_samples)
        if '_iq' in fmt.dtype:
            v=raw[2*i:2*j].reshape(-1,2).astype(np.float32)
            out=v[:,0]+1j*v[:,1]
        else: out=np.array(raw[i:j])
        if fmt.order=='QI': out=out.imag+1j*out.real
        yield out


def features(iq,fs):
    iq=np.asarray(iq)
    if iq.ndim!=1 or not np.iscomplexobj(iq) or len(iq)<16 or not np.isfinite(iq).all() or not np.isfinite(fs) or fs<=0:
        raise ValueError('finite complex samples and positive Hz required')
    freq,psd=welch(iq,fs=fs,nperseg=min(2048,len(iq)),return_onesided=False,scaling='density')
    order=np.argsort(freq); power=np.abs(iq)**2
    return dict(sample_count=len(iq),mean_power=float(power.mean()),power_variance=float(power.var()),amplitude_fourth_moment_ratio=float(np.mean(power**2)/max(power.mean()**2,1e-30)),frequency_hz=freq[order],psd=psd[order])


def acquire(iq,fs,prn=1,dopplers=None):
    """One-millisecond coherent FFT code search, <=49 Doppler bins."""
    n=int(round(fs*.001))
    if n<1023 or n>16368 or len(iq)<n: raise ValueError('supported 1ms sample rate 1.023..16.368 MHz')
    bins=np.arange(-6000,6001,500) if dopplers is None else np.asarray(dopplers)
    if len(bins)>49 or not np.isfinite(bins).all(): raise ValueError('Doppler search budget exceeded')
    code=generate_ca_code(prn)[np.floor(np.arange(n)*1.023e6/fs).astype(int)%1023]
    template=np.conj(np.fft.fft(code)); tt=np.arange(n)/fs
    best=None
    for doppler in bins:
        corr=np.abs(np.fft.ifft(np.fft.fft(iq[:n]*np.exp(-2j*np.pi*doppler*tt))*template))**2
        k=int(corr.argmax())
        if best is None or corr[k]>best[0]: best=(float(corr[k]),k,float(doppler),corr)
    peak,k,doppler,corr=best
    masked=corr.copy(); exclusion=max(1,int(np.ceil(fs/1.023e6)))
    masked[(np.arange(k-exclusion,k+exclusion+1)%n)]=0
    second=float(masked.max())
    return dict(prn=int(prn),peak_power=peak,peak_to_second=peak/max(second,1e-30),code_phase_samples=k,doppler_hz=doppler,peak_asymmetry=float((corr[(k-1)%n]-corr[(k+1)%n])/max(peak,1e-30)),correlation=corr,scope='bounded acquisition diagnostic, no receiver tracking/PVT')


def generated_window(window_ms=20,seed=42,engine='fixture'):
    if not 1<=window_ms<=100: raise ValueError('window must be 1..100 ms')
    if engine=='nemesis':
        from nemesis_sim import NEMESISSimulator
        sim=NEMESISSimulator(lat_deg=6.9271,lon_deg=79.8612,alt_m=10.,gps_tow=388800.,rng_seed=seed)
        obs=sim.compute_truth(); iq=sim.generate_iq(duration_ms=window_ms)
        return iq,IQFormat(sim.fs,'complex128',center_frequency_hz=1575.42e6),obs
    if engine!='fixture': raise ValueError('unknown signal engine')
    from types import SimpleNamespace
    fs=4.092e6; n=int(round(fs*window_ms/1000)); t=np.arange(n)/fs
    code=generate_ca_code(1)[(np.floor(np.arange(n)*1.023e6/fs).astype(int)-129)%1023]
    rng=np.random.default_rng(seed)
    iq=(code*np.exp(2j*np.pi*1000*t)+.7*(rng.standard_normal(n)+1j*rng.standard_normal(n))).astype(np.complex64)
    return iq,IQFormat(fs,'complex64',center_frequency_hz=1575.42e6),[SimpleNamespace(prn=1)]
