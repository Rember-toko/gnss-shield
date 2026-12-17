from pathlib import Path
import pytest
from gnss_shield.sources import registry,fetch_texbat
from gnss_shield.generator import stream_generate


def test_capability_registry():
    for name,r in registry().items():
        for field in ('homepage','license_terms_url','requires_auth','redistribution_allowed','formats','capabilities','ground_truth','estimated_size_bytes','status'):
            assert field in r,(name,field)
    assert registry()['texbat']['redistribution_allowed'] is False


def test_download_budget_precedes_network():
    with pytest.raises(ValueError): fetch_texbat(budget_gb=1e-8)


def test_stream_generator_cap_and_separate_truth(tmp_path):
    r=stream_generate(dict(runs=3,duration_s=20,master_seed=880,output_dir=str(tmp_path),max_disk_gb=.001))
    assert r['group_count']==3
    assert len(list(tmp_path.rglob('*truth.parquet')))==3
    import pandas as pd
    obs=pd.read_parquet(next(tmp_path.rglob('*observations.parquet')))
    assert 'anomalous' not in obs and 'east_m' not in obs
    r=stream_generate(dict(runs=100,duration_s=20,master_seed=990,output_dir=str(tmp_path),max_disk_gb=.0002))
    assert r['status']=='stopped_at_storage_cap'
    assert sum(p.stat().st_size for p in tmp_path.rglob('*') if p.is_file())<200000
