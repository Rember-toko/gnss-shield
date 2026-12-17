"""Measure local trace and chart preparation using the project environment."""
import json
import platform
from pathlib import Path
import time
import tracemalloc

from gnss_shield.evaluate import get_model
from gnss_shield.mission.model import build
from gnss_shield.mission.views import network


def main():
    model = get_model()
    start = time.perf_counter()
    cpu = time.process_time()
    m = build("Unknown disturbance",42,model)
    elapsed = time.perf_counter()-start
    result = dict(platform=platform.platform(), python=platform.python_version(),
                  scenario=m.scenario_id, receiver_epochs=2*(m.end+1), build_wall_s=elapsed,
                  build_cpu_s=time.process_time()-cpu, receiver_epochs_per_s=2*(m.end+1)/elapsed)
    samples = []
    for epoch in [0,36,72,120]:
        start = time.perf_counter()
        payload = network(m,epoch,False,"All nodes").to_json()
        samples.append(dict(epoch=epoch, seconds=time.perf_counter()-start, bytes=len(payload.encode())))
    result["globe_prepare_and_serialize"]=samples
    tracemalloc.start()
    m.export()
    result["trace_export_peak_python_allocated_bytes"]=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    path=Path("reports/mission-benchmark.json")
    path.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(path)


if __name__=="__main__":
    main()
