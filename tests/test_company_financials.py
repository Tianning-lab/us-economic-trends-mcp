import copy,json
from datetime import datetime,timezone
import pytest
from fastapi.testclient import TestClient
from company_api import analytics,service
from company_api.app import app
from company_api.catalog import CONCEPTS,INSTANT
from company_api.storage import InputError,UnavailableError

@pytest.fixture
def company():
    facts={}
    def row(metric,year,value,accn,filed):
        out={'end':f'{year}-12-31','val':value,'accn':accn,'filed':filed,'form':'10-K','fy':year,'fp':'FY'}
        if metric not in INSTANT:out['start']=f'{year}-01-01'
        return out
    prior={'revenue':100,'net_income':20,'operating_income':25,'operating_cash_flow':30,'capital_expenditure':10,'assets':180,'liabilities':70,'cash':15}
    current={'revenue':150,'net_income':30,'operating_income':45,'operating_cash_flow':40,'capital_expenditure':10,'assets':200,'liabilities':80,'cash':20}
    for m,tags in CONCEPTS.items():
        facts[tags[0]]={'units':{'USD':[row(m,2023,prior[m],'0000320193-24-000001','2024-02-01'),row(m,2023,110 if m=='revenue' else prior[m],'0000320193-25-000001','2025-02-01'),row(m,2024,current[m],'0000320193-25-000001','2025-02-01')]}}
    return {'symbol':'AAPL','cik':320193,'source_url':'https://data.sec.gov/example','source_sha256':'fixture','retrieved_at':datetime.now(timezone.utc).isoformat(),'data':{'facts':{'us-gaap':facts}}}

def test_company_uses_revised_prior_same_filing(company):
    result=analytics.calculate('AAPL',2,snapshot=company)
    assert result['metrics']['revenue_growth']['latest']['value']==pytest.approx(36.363636)
    assert result['metrics']['revenue']['median']==130
    assert result['metrics']['net_profit_margin']['latest']['value']==20
    assert result['metrics']['free_cash_flow']['latest']['value']==30
    assert result['metrics']['free_cash_flow_margin']['latest']['value']==20
    evidence=result['metrics']['revenue_growth']['latest']['evidence']
    assert len({e['accession'] for e in evidence})==1
    assert evidence[1]['reported_value_changed_across_filings'] is True

def test_filing_cutoff_blocks_future_revision(company):
    result=analytics.calculate('AAPL',2,'2024-06-01',company)
    assert result['coverage']['end']=='2023-12-31'
    assert result['metrics']['revenue']['latest']['value']==100
    assert result['metrics']['revenue']['latest']['evidence'][0]['reported_value_changed_across_filings'] is False

def test_missing_matching_filing_not_filled_from_other(company):
    rows=company['data']['facts']['us-gaap'][CONCEPTS['net_income'][0]]['units']['USD']
    rows[-1]['accn']='0000320193-25-999999'
    result=analytics.calculate('AAPL',2,snapshot=company)
    assert result['metrics']['net_profit_margin']['latest']['value'] is None
    assert 'net_profit_margin' in result['coverage']['missing_latest_metrics']

def test_conflicting_facts_fail_closed(company):
    rows=company['data']['facts']['us-gaap'][CONCEPTS['capital_expenditure'][0]]['units']['USD']
    rows.append({**rows[-1],'val':99})
    assert analytics.calculate('AAPL',2,snapshot=company)['metrics']['free_cash_flow']['latest']['value'] is None

def test_quarterly_and_non_usd_facts_not_annualized(company):
    concept=company['data']['facts']['us-gaap'][CONCEPTS['revenue'][0]]
    concept['units']['USD'].append({**concept['units']['USD'][-1],'start':'2025-01-01','end':'2025-03-31','filed':'2025-05-01','form':'10-Q','val':999})
    concept['units']['EUR']=[{**concept['units']['USD'][2],'val':9999}]
    assert analytics.calculate('AAPL',2,snapshot=company)['metrics']['revenue']['latest']['value']==150

def test_negative_prior_revenue_has_no_misleading_growth(company):
    rows=company['data']['facts']['us-gaap'][CONCEPTS['revenue'][0]]['units']['USD'];rows[1]['val']=-100
    assert analytics.calculate('AAPL',2,snapshot=company)['metrics']['revenue_growth']['latest']['value'] is None

def test_snapshot_hash_and_cutoff_identify_calculation(company):
    first=analytics.calculate('AAPL',2,'2025-06-01',company)['receipt']['calculation_id']
    assert first==analytics.calculate('AAPL',2,'2025-06-01',company)['receipt']['calculation_id']
    company['source_sha256']='changed'
    assert first!=analytics.calculate('AAPL',2,'2025-06-01',company)['receipt']['calculation_id']

def test_invalid_inputs(company):
    for args in [('XYZ',5,None),('AAPL',1,None),('AAPL',True,None),('AAPL',5,'2024-02-30'),('AAPL',5,'2999-01-01')]:
        with pytest.raises(InputError):analytics.calculate(*args,snapshot=company)
    with pytest.raises(InputError):service.compare('AAPL,AAPL')

def test_company_auth_and_success_only_billing(company,tmp_path,monkeypatch):
    monkeypatch.setattr(analytics,'load',lambda symbol:company)
    cfg=tmp_path/'channels.json';cfg.write_text(json.dumps({'tokens':{'test':'test-only'}}));monkeypatch.setenv('COMPANY_CHANNEL_CONFIG',str(cfg))
    with TestClient(app) as client:
        sample=client.get('/company-financials/sample')
        assert sample.status_code==200 and sample.headers['x-rapidapi-billing']=='Analytics=0'
        assert 'sample_notice' in sample.json()
        assert client.get('/company-financials/analysis?symbol=AAPL').status_code==401
        headers={'Authorization':'Bearer test-only'}
        r=client.get('/company-financials/analysis?symbol=AAPL',headers=headers)
        assert r.status_code==200 and r.headers['x-rapidapi-billing']=='Analytics=1'
        for query in ('symbol=UNKNOWN','symbol=AAPL&years=1','symbol=AAPL&filed_before=2999-01-01'):
            r=client.get('/company-financials/analysis?'+query,headers=headers)
            assert r.status_code==422 and r.headers['x-rapidapi-billing']=='Analytics=0'

def test_comparison_warns_fiscal_period_mismatch(company,monkeypatch):
    second=copy.deepcopy(company)
    for concept in second['data']['facts']['us-gaap'].values():
        for row in concept['units']['USD']:
            if row['end']=='2024-12-31':
                row['end']='2024-11-30'
                if 'start' in row:row['start']='2023-12-01'
    monkeypatch.setattr(analytics,'load',lambda s:company if s=='AAPL' else second)
    result=service.compare('AAPL,MSFT',2)
    assert result['same_fiscal_period_end'] is False
    assert len(result['comparison_warnings'])==2
