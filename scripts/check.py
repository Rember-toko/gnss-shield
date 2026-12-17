"""One verification entry point; returns failure if any required check fails."""
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
LOGS=ROOT/'reports/logs'


def main():
    LOGS.mkdir(parents=True,exist_ok=True); results=[]
    def run(name,args):
        started=time.perf_counter()
        done=subprocess.run([sys.executable,*args],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
        (LOGS/f'{name}.txt').write_text(done.stdout+done.stderr,encoding='utf-8')
        results.append(dict(check=name,passed=done.returncode==0,exit_code=done.returncode,elapsed_s=time.perf_counter()-started))
        print(('PASS' if done.returncode==0 else 'FAIL')+': '+name,flush=True)
    run('shield-tests',['-m','pytest','-q'])
    run('startup-check',['scripts/launch.py','--check'])
    run('mission-startup-check',['scripts/launch_mission.py','--check'])
    offline="""
import socket
def blocked(*a,**k): raise RuntimeError('network blocked in verification')
socket.socket.connect=blocked
socket.create_connection=blocked
from gnss_shield.evaluate import experiment,get_model
from gnss_shield.iq import generated_window,features,acquire
r,*_=experiment('recovery',907,model=get_model(),export='artifacts/check/synthetic')
iq,fmt,obs=generated_window(2)
assert features(iq,fmt.sample_rate_hz)['sample_count']==8184
assert acquire(iq,fmt.sample_rate_hz,obs[0].prn)['doppler_hz']==1000
from pathlib import Path
if Path('artifacts/recorded/urbannav-medium/imu-native.parquet').exists():
    from gnss_shield.fusion import evaluate_recorded
    real=evaluate_recorded()
    assert len(real['receivers'])==3
from gnss_shield.mission.model import build, received
from gnss_shield.mission.views import network
mission=build('Link isolation',42,get_model(),20)
assert received(mission,'RX-A',10).sequence==5
assert network(mission,10,False,'All nodes').to_json()
print('Offline mission replay and globe rendering passed.')
print('Offline simulation, signal processing and available recorded replay passed; outbound sockets blocked.')
from gnss_shield.uplink.contracts import Config
from gnss_shield.uplink.experiment import run
from gnss_shield.uplink.security import Receiver, Transmitter
clean = run(Config(duration_s=3), capture=False)
assert clean['metrics']['delivered'] == 6
assert all(e['ack_verified'] for e in clean['events'])
tampered = run(Config(duration_s=3, scenario='tamper_replay'), capture=False)
assert tampered['metrics']['verdicts']['AUTH_FAILED'] == 5
assert tampered['metrics']['verdicts']['REPLAY_REJECTED'] == 5
assert tampered['metrics']['unauthorized_executions'] == 0
unsafe = run(Config(duration_s=3, scenario='unsafe_commands'), capture=False)
assert unsafe['metrics']['verdicts']['PERMISSION_DENIED'] == 2
assert unsafe['metrics']['verdicts']['INTERLOCK_BLOCKED'] == 2
flood = run(Config(duration_s=3, scenario='flood', queue_size=4), capture=False)
assert flood['metrics']['queue_peak'] <= 4
assert flood['metrics']['unauthorized_executions'] == 0
tx = Transmitter('offline-check')
rx = Receiver('offline-check')
frame = tx.send('PING')
assert rx.process(frame, 1)['executed']
assert Receiver('offline-check', rx.snapshot()).process(frame, 2)['verdict'] == 'REPLAY_REJECTED'
print('Offline uplink decoding, acknowledgments, command gates, queue bounds and replay state passed.')
"""
    run('offline-workflow',['-c',offline])
    run('environment',['-m','pip','check'])
    from gnss_shield.sources import verify
    hashes=verify(); present=[x for x in hashes if (ROOT/x['path']).exists()]
    results.append(dict(check='source-checksums',passed=all(x['valid'] for x in present),verified_files=len(present),
                        skipped_missing_optional_files=len(hashes)-len(present)))
    value=dict(passed=all(x['passed'] for x in results),python_version=sys.version.split()[0],checks=results)
    (ROOT/'reports/verification.json').write_text(json.dumps(value,indent=2),encoding='utf-8')
    return 0 if value['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
