"""Refresh pinned primary-source audit documents, without dataset downloads."""
import requests
from pathlib import Path
sha='e53717a40c94803cd479a140433f6d803b1a0876'
base='https://raw.githubusercontent.com/IPNL-POLYU/UrbanNavDataset/'+sha+'/'
out=Path(__file__).resolve().parents[2]/'reports/real_session_audit'; out.mkdir(parents=True,exist_ok=True)
for path in ['README.md','LICENSE','docs/GETTING_STARTED.md','UrbanNav-HK-Medium-Urban-1/extrinsic.yaml','tools/gt_vis/readme.md','tools/gt_vis/convert_novatel_to_pose.py']:
    r=requests.get(base+path,timeout=30); r.raise_for_status(); (out/path.replace('/','_')).write_bytes(r.content)
print('COMMIT',sha)
print('Saved pinned source documents.')
