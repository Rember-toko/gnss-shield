"""Measure one reproducible run, including process peak working set on Windows."""
import os
import time
import ctypes
from ctypes import wintypes
from gnss_shield.evaluate import experiment,write_json

start=time.perf_counter(); cpu=time.process_time()
result,*_=experiment('recovery',905,export='artifacts/profile')
metrics=dict(wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,epochs=result['epoch_count'],policies=8)
if os.name=='nt':
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    counters=Counters(); counters.cb=ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype=wintypes.HANDLE
    handle=ctypes.windll.kernel32.GetCurrentProcess()
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD]
    if ctypes.windll.psapi.GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):
        metrics['process_peak_working_set_bytes']=counters.PeakWorkingSetSize
metrics['wall_ms_per_epoch_all_policies']=metrics['wall_s']/metrics['epochs']*1000
write_json('reports/efficiency.json',metrics)
print(metrics)
