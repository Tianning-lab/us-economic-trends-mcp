import copy,json,zipfile
from contextlib import closing
from datetime import date
from fastapi.testclient import TestClient
import pytest
from earnings_api.performance import classify,result
from earnings_api.build_performance import build,bucket,summarize
from earnings_api.app import app
from earnings_api import performance
from earnings_api.x402_adapter import validate

def point(value,year=2024,kind='revenue',currency='USD'):
    return {'start':f'{year}-07-01','end':f'{year}-09-30','days':92,'value':str(value),'currency':currency,'concept':kind,'method':'reported_quarter'}
def points(revenue=(110,100),operating=(11,20),earnings=(-5,-10)):
    return {kind:{'2024Q3':point(values[0],kind=kind),'2023Q3':point(values[1],2023,kind)} for kind,values in [('revenue',revenue),('operating_income',operating),('earnings',earnings)]}
def run(p,metric):return classify(p,'2024Q3','year_over_year',True,metric)

def test_revenue_growth_and_margin_deterioration_are_independent():
    p=points();r=run(p,'revenue_growth');m=run(p,'operating_margin_improvement')
    assert r['positive'] and r['change']==10
    assert not m['positive'] and m['change']==-10

def test_margin_can_improve_without_revenue_growth():
    p=points(revenue=(80,100),operating=(16,10))
    assert not run(p,'revenue_growth')['positive']
    assert run(p,'operating_margin_improvement')['change']==10

def test_composition_change_and_matched_company_shares():
    current=bucket();previous=bucket();yearago=bucket()
    current['eligible']={1,2};current['positive']={1}
    previous['eligible']={1,2,3,4};previous['positive']={1,3,4}
    r=summarize(current,2024*4+2,previous,yearago,'revenue_growth')
    assert r['qualifying_share_percent']==50 and r['change_pp_vs_previous_quarter']==-25
    assert r['matched_cohort']['change_pp']==0

@pytest.mark.parametrize('current,flags', [(-5,(True,False,False,False)),(0,(False,True,False,False)),(5,(False,True,False,False)),(-15,(False,False,True,False)),(-10,(False,False,False,True))])
def test_loss_categories_are_mutually_exclusive(current,flags):
    r=run(points(earnings=(current,-10)),'narrowing_losses')
    assert tuple(r[k] for k in ('positive','recovered','widened','unchanged'))==flags

def test_invalid_denominators_and_period_mismatch():
    assert run(points(revenue=(100,0)),'revenue_growth')['reason']
    assert run(points(earnings=(-5,0)),'narrowing_losses')['reason']=='comparison_company_not_loss_making'
    p=points();p['operating_income']['2024Q3']['start']='2024-07-02'
    assert run(p,'operating_margin_improvement')['reason']=='income_revenue_period_or_currency_mismatch'
    p=points();p['operating_income']['2023Q3']['currency']='EUR'
    assert run(p,'operating_margin_improvement')['reason']=='reporting_currency_changed'
    p=points();p['revenue']['2023Q3']['concept']='different'
    assert run(p,'revenue_growth')['reason']=='accounting_concept_changed'
    p=points();p['revenue']['2024Q3']['method']='annual_minus_nine_months'
    assert classify(p,'2024Q3','year_over_year',False,'revenue_growth')['reason']=='derived_quarter_excluded'

@pytest.fixture
def built(tmp_path):
    archive=tmp_path/'facts.zip'
    with zipfile.ZipFile(archive,'w') as z:
        for cik,current in ((1,-5),(2,0),(3,-15),(4,-10)):
            facts={}
            for tag,values in [('NetIncomeLoss',(current,-10)),('Revenues',(110,100)),('OperatingIncomeLoss',(22,10))]:
                rows=[{'start':f'{year}-07-01','end':f'{year}-09-30','val':value,'filed':'2024-11-01','form':'10-Q','accn':f'{cik:010}-24-000001'} for year,value in [(2024,values[0]),(2023,values[1])]]
                facts[tag]={'units':{'USD':rows}}
            z.writestr(str(cik)+'.json',json.dumps({'cik':cik,'facts':{'us-gaap':facts}}))
    return build(archive,tmp_path/'performance.json',date(2024,12,25))

def test_bulk_history_denominators_null_and_loss_partition(built):
    r=result('latest','narrowing_losses',snapshot=built)['result']
    assert r['eligible_companies']==4 and r['qualifying_share_percent']==25
    assert sum(r[k] for k in ('qualifying_share_percent','recovered_to_break_even_or_profit_share_percent','widening_losses_share_percent','unchanged_losses_share_percent'))==100
    h=result('history',snapshot=built);assert len(h['quarters'])==40
    assert h['quarters'][0]['qualifying_share_percent'] is None
    assert r['matched_cohort']['change_pp'] is None
    margin=result('latest','operating_margin_improvement',snapshot=built)['result']
    assert margin['median_company_change']==10 and margin['qualifying_share_percent']==100
    assert 'raw' not in json.dumps(h)

def test_auth_billing_and_invalid_options(built,monkeypatch,tmp_path):
    monkeypatch.setattr(performance,'load',lambda:built)
    cfg=tmp_path/'cfg.json';cfg.write_text(json.dumps({'tokens':{'test':'test-only'}}));monkeypatch.setenv('EARNINGS_CHANNEL_CONFIG',str(cfg))
    with closing(TestClient(app)) as client:
        prefix='/earnings-growth/performance'
        assert client.get(prefix+'/coverage').headers['x-rapidapi-billing']=='Analytics=0'
        assert client.get(prefix+'/latest').status_code==401
        for route in ('latest','history'):
            r=client.get(prefix+'/'+route,headers={'Authorization':'Bearer test-only'})
            assert r.status_code==200 and r.headers['x-rapidapi-billing']=='Analytics=1'
        for q in ('metric=unknown','quarter=2099Q1','comparison=invalid'):
            r=client.get(prefix+'/latest?'+q,headers={'Authorization':'Bearer test-only'})
            assert r.status_code==422 and r.headers['x-rapidapi-billing']=='Analytics=0'
    assert validate('performance/history',[('metric','narrowing_losses')])=={'metric':'narrowing_losses'}
    with pytest.raises(ValueError):validate('performance/latest',[('metric','bad')])
