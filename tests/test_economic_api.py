import json, copy
from datetime import datetime,timezone
import pytest
from fastapi.testclient import TestClient
from economic_api import core
from economic_api.catalog import SERIES
from economic_api.refresh import parse_bls,parse_treasury
from economic_api.app import app

@pytest.fixture
def snapshot(tmp_path,monkeypatch):
    data={'refresh_attempted_at':datetime.now(timezone.utc).isoformat(),'refresh_errors':[],'series':{}}
    for key,meta in SERIES.items():
        rows=[{'date':'2025-01-01','period_end':'2025-01-31','value':100.0,'footnotes':[]},{'date':'2026-01-01','period_end':'2026-01-31','value':110.0,'footnotes':[]},{'date':'2026-02-01','period_end':'2026-02-28','value':None,'footnotes':[]},{'date':'2026-03-01','period_end':'2026-03-31','value':112.0,'footnotes':[]}]
        data['series'][key]={'metadata':meta,'observations':rows,'retrieved_at':datetime.now(timezone.utc).isoformat(),'source_sha256':'fixture'}
    (tmp_path/'snapshot.json').write_text(json.dumps(data));monkeypatch.setenv('ECON_DATA_DIR',str(tmp_path));return data

def test_yoy_uses_calendar_year_and_missing(snapshot):
    out=core.observations('consumer_prices',transform='year_change_percent',snapshot=snapshot)
    assert out['observations'][1]['value']==10
    assert out['observations'][-1]['value'] is None

def test_monthly_gap_never_uses_previous_available(snapshot):
    out=core.observations('payroll_employment',transform='month_change',snapshot=snapshot)
    assert out['observations'][-1]['value'] is None

def test_rate_change_units_and_disallowed_yoy(snapshot):
    assert core.observations('unemployment_rate',transform='month_change',snapshot=snapshot)['units']=='percentage points'
    with pytest.raises(core.DataError):core.observations('unemployment_rate',transform='year_change_percent',snapshot=snapshot)

def test_spread_same_day_only(snapshot):
    snapshot['series']['treasury_2_year']['observations'][1]['value']=4
    snapshot['series']['treasury_10_year']['observations'][1]['value']=3.5
    result=core.yield_spread(snapshot=snapshot)
    assert result['observations'][1]['value']==-0.5
    assert result['observations'][2]['value'] is None

def test_pagination_and_dates(snapshot):
    out=core.observations('consumer_prices',limit=2,snapshot=snapshot)
    assert out['pagination']['next_offset']==2
    assert len(core.observations('consumer_prices',start='2026-01-01',end='2026-01-31',snapshot=snapshot)['observations'])==1
    for kw in ({'start':'2026-02-30'},{'start':'2026-03-01','end':'2025-01-01'},{'limit':501},{'offset':-1}):
        with pytest.raises(core.DataError):core.observations('consumer_prices',snapshot=snapshot,**kw)

def test_stale_and_latest_nonmissing(snapshot):
    snapshot['series']['consumer_prices']['retrieved_at']='2020-01-01T00:00:00+00:00'
    assert core.observations('consumer_prices',snapshot=snapshot)['freshness']['stale']

def test_auth_fail_closed_and_separate_provider_credentials(snapshot,tmp_path,monkeypatch):
    with TestClient(app) as c:
        for path in ('/latest', '/series/payroll_employment/observations', '/yield-spread'):
            assert c.get('/economic-data'+path).status_code == 404
        assert c.get('/economic-data/summary').status_code==401
        assert c.get('/economic-data/summary',headers={'x-rapidapi-key':'arbitrary'}).status_code==401
        assert c.get('/economic-data/indicators').status_code==200
        cfg=tmp_path/'channels.json';cfg.write_text(json.dumps({'tokens':{'apify':'test-token'},'rapidapi_proxy_secret':'proxy-token'}));monkeypatch.setenv('ECON_CHANNEL_CONFIG',str(cfg))
        assert c.get('/economic-data/summary',headers={'Authorization':'Bearer test-token'}).status_code==200
        assert c.get('/economic-data/summary',headers={'x-rapidapi-proxy-secret':'wrong'}).status_code==401
        assert c.get('/economic-data/summary',headers={'x-rapidapi-proxy-secret':'proxy-token'}).status_code==200
        assert c.get('/economic-data/summary',headers={'x-rapidapi-proxy-secret':'proxy-token'}).headers['x-rapidapi-billing']=='Analytics=1'
        for path in ('/summary','/sample','/indicators','/health'):
            assert c.get('/economic-data'+path).headers['x-rapidapi-billing']=='Analytics=0'
        assert c.get('/economic-data/indicators/no-such-series/analysis',headers={'Authorization':'Bearer test-token'}).headers['x-rapidapi-billing']=='Analytics=0'
        assert c.get('/economic-data/indicators/no-such-series/analysis',headers={'Authorization':'Bearer test-token'}).status_code==422

def test_bls_annual_average_excluded():
    p={'status':'REQUEST_SUCCEEDED','Results':{'series':[]}}
    for m in SERIES.values():
        if m['provider']=='BLS':p['Results']['series'].append({'seriesID':m['provider_id'],'data':[{'year':'2024','period':'M02','value':'1','footnotes':[]},{'year':'2024','period':'M13','value':'99'}]})
    out=parse_bls(p)
    assert out['consumer_prices']==[{'date':'2024-02-01','period_end':'2024-02-29','value':1.,'footnotes':[]}]

def test_xml_missing_values_preserved():
    out=parse_treasury(b'<root><properties><NEW_DATE>2026-01-02T00:00:00</NEW_DATE><BC_2YEAR>4</BC_2YEAR><BC_10YEAR>4.5</BC_10YEAR><BC_30YEAR/></properties></root>')
    assert out['treasury_30_year'][0]['value'] is None
