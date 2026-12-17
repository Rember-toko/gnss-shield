"""Capability registry and strictly bounded public-source acquisition."""
from pathlib import Path
from urllib.parse import urljoin, urlparse
from html.parser import HTMLParser
import hashlib
import re
import requests
import yaml
import numpy as np
from .evaluate import write_json
from .iq import IQFormat, read_windows, features


def registry():
    return yaml.safe_load(Path('configs/sources.yaml').read_text(encoding='utf-8-sig'))


class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.links += [v for k,v in attrs if k=='href']


def resolve_texbat(name):
    if name not in ('cleanStatic.bin','ds2.bin','ds3.bin','ds7.bin'):
        raise ValueError('supported TEXBAT subset: cleanStatic, ds2, ds3, ds7')
    homepage=registry()['texbat']['homepage']
    r=requests.get(homepage,timeout=30); r.raise_for_status()
    parser=Links(); parser.feed(r.text)
    indexes=[urljoin(homepage,x) for x in parser.links if '/datastore/texbat' in x]
    if not indexes: raise RuntimeError('official download index unavailable')
    index=requests.get(indexes[0],timeout=30); index.raise_for_status()
    parser=Links(); parser.feed(index.text)
    urls=[urljoin(index.url,x) for x in parser.links if x==name]
    if not urls or urlparse(urls[0]).scheme!='https': raise RuntimeError('official HTTPS file link unavailable')
    return urls[0]


def fetch_texbat(subset='cleanStatic',budget_gb=.01,window_ms=20,start_s=0,dry_run=False):
    if not 1<=window_ms<=100 or not 0<=start_s<=600 or budget_gb<=0:
        raise ValueError('window 1..100ms, start 0..600s and positive budget required')
    sample_rate=25e6; count=int(sample_rate*window_ms/1000); size=count*4
    start=int(start_s*sample_rate)*4; end=start+size-1
    root=Path('data/raw/texbat'); root.mkdir(parents=True,exist_ok=True)
    retained=sum(p.stat().st_size for p in root.iterdir() if p.is_file())
    if retained+size>int(budget_gb*1e9): raise ValueError('cumulative cache storage budget exceeded')
    url=resolve_texbat(subset+'.bin')
    manifest=dict(source='texbat',url=url,subset=subset,requested_bytes=size,byte_range=[start,end],sample_rate_hz=sample_rate,dtype='int16_iq',endianness='little',iq_order='IQ',provenance='recorded',label='clean' if subset=='cleanStatic' else 'unknown',terms=registry()['texbat']['license_terms_url'],redistribute=False,status='dry_run')
    if dry_run: return manifest
    # Capture the official format description and read-helper alongside the clip.
    index=url.rsplit('/',1)[0]+'/'
    for name in ('cleanStatic.xml','scott.m'):
        r=requests.get(urljoin(index,name),timeout=30); r.raise_for_status()
        if len(r.content)>100000: raise RuntimeError('unexpected metadata size')
        (root/name).write_bytes(r.content)
    xml=(root/'cleanStatic.xml').read_text()
    if '25000000.' not in xml: raise RuntimeError('official sample rate changed: adapter review required')
    path=root/f'{subset}-{start}-{end}.iq'; partial=path.with_suffix('.part')
    with requests.get(url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'},stream=True,timeout=(15,30)) as r:
        if r.status_code!=206: raise RuntimeError(f'byte ranges not honored: HTTP {r.status_code}; full file not downloaded')
        cr=r.headers.get('Content-Range','')
        if not re.fullmatch(rf'bytes {start}-{end}/\d+',cr): raise RuntimeError('unexpected Content-Range')
        written=0; digest=hashlib.sha256()
        try:
            with partial.open('wb') as f:
                for chunk in r.iter_content(65536):
                    written+=len(chunk)
                    if written>size: raise RuntimeError('server exceeded range budget')
                    digest.update(chunk); f.write(chunk)
            if written!=size: raise RuntimeError('incomplete range')
            partial.replace(path)
        except Exception:
            partial.unlink(missing_ok=True); raise
    manifest.update(status='downloaded',path=str(path),sha256=digest.hexdigest(),response_content_range=cr,format_support='25MHz XML + interleaved int16 official scott.m; little endian host interpretation; not a PVT decode',ground_truth='unavailable',start_s=start_s)
    write_json(Path('data/manifests')/f'{path.stem}.json',manifest)
    return manifest


def verify():
    import json
    results=[]
    for p in Path('data/manifests').glob('*.json'):
        m=json.loads(p.read_text())
        entries=m.get('files',[]) if isinstance(m.get('files'),list) else [m]
        for entry in entries:
            if 'path' not in entry or 'sha256' not in entry: continue
            path=Path(entry['path'])
            digest=hashlib.sha256()
            if path.exists():
                with path.open('rb') as f:
                    for block in iter(lambda:f.read(1024*1024),b''): digest.update(block)
            results.append(dict(manifest=str(p),path=str(path),valid=path.exists() and digest.hexdigest()==entry['sha256']))
    return results


def recorded_iq_report():
    import json
    reports=[]
    for path in Path('data/manifests').glob('*.json'):
        m=json.loads(path.read_text())
        if m.get('source')!='texbat' or m.get('status')!='downloaded': continue
        fmt=IQFormat(m['sample_rate_hz'],m['dtype'],m['endianness'],m['iq_order'],1575.42e6,'recorded')
        blocks=[features(x,fmt.sample_rate_hz) for x in read_windows(m['path'],fmt)]
        reports.append(dict(manifest=str(path),provenance='recorded',windows=len(blocks),sample_count=sum(b['sample_count'] for b in blocks),mean_power=float(np.average([b['mean_power'] for b in blocks],weights=[b['sample_count'] for b in blocks])),ground_truth='unavailable',detection_evaluation='not identifiable from tiny unlabelled excerpt'))
    write_json('reports/recorded_iq.json',reports)
    return reports
