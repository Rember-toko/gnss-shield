"""Recreate audited sources, with no giant data downloads."""
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def run():
    for record in json.loads((ROOT/'upstream-lock.json').read_text()):
        dest=ROOT/'upstream'/record['name']
        if not dest.exists():
            subprocess.run(['git','clone','--filter=blob:none',record['url'],str(dest)],check=True)
        if subprocess.check_output(['git','-C',str(dest),'rev-parse','HEAD'],text=True).strip()!=record['commit']:
            if subprocess.check_output(['git','-C',str(dest),'status','--porcelain'],text=True).strip():
                raise RuntimeError(f'local upstream modifications: {dest}')
            subprocess.run(['git','-C',str(dest),'fetch','origin',record['commit']],check=True)
            subprocess.run(['git','-C',str(dest),'checkout','--detach',record['commit']],check=True)

if __name__=='__main__': run()
