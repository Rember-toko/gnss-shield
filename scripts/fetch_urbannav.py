"""Acquire only official linked UrbanNav Medium-Urban-1 non-ROS files, capped at 500 MB."""
import hashlib,json,re
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
CAP=500_000_000
raw=ROOT/'data/raw/urbannav-medium'; raw.mkdir(parents=True,exist_ok=True)
audit=ROOT/'reports/real_session_audit'
readme=(audit/'README.md').read_text(encoding='utf-8')
urls=list(dict.fromkeys(re.findall(r'https://www\.dropbox\.com/[^)\s]+',readme)))
patterns=[('truth','UrbanNav_TST_GT_raw.txt','truth.txt'),('imu','xsense_imu_medium_urban1.csv','imu.csv'),('gnss','/sh/2haoy68','gnss.zip')]
expected={'truth':'9d48bb497878aafbd17290789560394c72ecafec20c9e0eaff448418695d92bf',
          'imu':'6a3e0ab0209e032296dc750a491e27a4919473c875c5ec8f2dcd1bd3d796537d',
          'gnss':'b265d9983533b2c038ba2ec46c90a4c078bef5119fef128e6b843af3a1bc5fe2'}
manifest={'source':'UrbanNav-HK-Medium-Urban-1','provenance':'recorded','upstream_commit':'e53717a40c94803cd479a140433f6d803b1a0876','homepage':'https://github.com/IPNL-POLYU/UrbanNavDataset','terms':'README License section explicitly covers linked dataset files; MIT','license_path':'reports/real_session_audit/LICENSE','acquisition_cap_bytes':CAP,'files':[]}
for role,pattern,name in patterns:
    found=[u for u in urls if pattern in u]
    if len(found)!=1: raise RuntimeError(f'official {role} URL ambiguous')
    url=found[0].replace('dl=0','dl=1'); path=raw/name
    if not path.exists():
        used=sum(p.stat().st_size for p in raw.iterdir() if p.is_file()); available=CAP-used
        with requests.get(url,stream=True,timeout=(15,60)) as response:
            response.raise_for_status()
            declared=response.headers.get('Content-Length')
            if declared and int(declared)>available: raise RuntimeError(f'{role}: declared size exceeds remaining budget')
            if 'text/html' in response.headers.get('Content-Type',''): raise RuntimeError(f'{role}: HTML instead of data')
            partial=path.with_suffix('.part'); size=0
            try:
                with partial.open('wb') as f:
                    for chunk in response.iter_content(1024*1024):
                        size+=len(chunk)
                        if size>available: raise RuntimeError('acquisition cap exceeded')
                        f.write(chunk)
                if declared and size!=int(declared): raise RuntimeError('short response')
                partial.replace(path)
            except Exception:
                partial.unlink(missing_ok=True); raise
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): digest.update(chunk)
    if digest.hexdigest()!=expected[role]:
        raise RuntimeError(f'{role}: checksum differs from pinned acquisition; provenance manifest not updated')
    record=dict(role=role,url=url,path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=digest.hexdigest(),status='downloaded')
    manifest['files'].append(record)
    (ROOT/'data/manifests/urbannav-medium.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(role,record['bytes'],record['sha256'],flush=True)
if sum(r['bytes'] for r in manifest['files'])>CAP: raise RuntimeError('cap violated')
