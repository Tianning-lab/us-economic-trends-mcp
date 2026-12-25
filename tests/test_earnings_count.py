import copy,json
from datetime import date,datetime,timezone
import pytest
from fastapi.testclient import TestClient
from earnings_api import analytics,service
from earnings_api.build import extract,qindex,aligned_quarter
from earnings_api.app import app

def fact(start,end,value,filed='2025-02-01',accn='0000000001-25-000001',form='10-K'):
    return dict(start=start,end=end,val=value,filed=filed,accn=accn,form=form)
def entity(rows):return {'facts':{'us-gaap':{'NetIncomeLoss':{'units':{'USD':rows}}}}}
def extracted(rows):return extract(entity(rows),qindex(2023,1),qindex(2024,4),date(2025,3,1))[0]

def test_quarter_and_q4_derivation_do_not_use_ytd_as_quarter():
    points=extracted([fact('2024-01-01','2024-06-30',55),fact('2024-04-01','2024-06-30',30),fact('2024-01-01','2024-09-30',80),fact('2024-01-01','2024-12-31',110)])
    assert points['2024Q2']['value']=='30'
    assert '2024Q3' not in points
    assert points['2024Q4']['value']=='30'
    assert points['2024Q4']['start']=='2024-10-01'
    assert len(points['2024Q4']['evidence'])==2
    assert not points['2024Q4']['cross_filing_derivation']

def test_revision_and_conflicting_values():
    base=fact('2024-07-01','2024-09-30',30,filed='2024-11-01',accn='0000000001-24-000001')
    amended={**base,'val':40,'filed':'2025-02-01','accn':'0000000001-25-000001'}
    assert extracted([base,amended])['2024Q3']['value']=='40'
    assert extracted([base,amended])['2024Q3']['value_changed_across_filings']
    assert not extracted([base,amended,{**amended,'val':50}])

def test_cutoff_and_future_amendment_not_used_for_q4():
    rows=[fact('2024-01-01','2024-09-30',80,filed='2024-11-01',accn='0000000001-24-000001'),fact('2024-01-01','2024-12-31',110),fact('2024-01-01','2024-09-30',90,filed='2025-02-20',accn='0000000001-25-000002')]
    p=extracted(rows)['2024Q4']
    assert p['value']=='30' and p['cross_filing_derivation']
    assert extracted([fact('2024-07-01','2024-09-30',30,filed='2025-04-01')])=={}

def test_fiscal_alignment_and_ambiguous_currency():
    assert aligned_quarter('2024-08-31')==qindex(2024,3)
    data=entity([fact('2024-07-01','2024-09-30',10)])
    data['facts']['us-gaap']['NetIncomeLoss']['units']['EUR']=[fact('2024-07-01','2024-09-30',20)]
    p,_,quality=extract(data,qindex(2024,1),qindex(2024,4),date(2025,3,1))
    assert not p and quality['ambiguous_currency_quarters']==1

@pytest.fixture
def snapshot():
    rows=[fact('2023-04-01','2023-06-30',1),fact('2023-07-01','2023-09-30',1),fact('2024-04-01','2024-06-30',2),fact('2024-07-01','2024-09-30',3)]
    points=extracted(rows)
    entities={str(i):{'name':f'Company {i}','quarters':copy.deepcopy(points),'reported_periods':list(points)} for i in range(1,5)}
    entities['2']['quarters']['2023Q3']['value']='-10';entities['2']['quarters']['2024Q3']['value']='-5'
    entities['3']['quarters']['2024Q3']['value']='0'
    del entities['4']['quarters']['2023Q2']
    return dict(entities=entities,latest_completed_quarter='2024Q3',source_url='https://www.sec.gov/fixture',source_sha256='fixture',retrieved_at=datetime.now(timezone.utc).isoformat(),cutoff_date='2025-03-01',methodology_version='1.0.0',quality={'archive_entities_scanned':4})

def test_counts_losses_and_matched_cohort_identity(snapshot):
    r=analytics.latest(snapshot=snapshot)['result']
    assert r['companies_with_increasing_earnings']==3 and r['comparable_companies']==4
    assert r['loss_narrowing_but_still_negative']==1
    assert r['companies_with_decreasing_earnings']==1
    assert r['matched_cohort']['growing_entrants']==1
    m=r['matched_cohort']
    assert r['change_in_growing_company_count_vs_previous_quarter']==m['change']+m['growing_entrants']-m['growing_exits']
    assert analytics.members(snapshot=snapshot)['pagination']['total']==3
    assert 'value' not in json.dumps(analytics.members(snapshot=snapshot)['companies'])

def test_same_concept_currency_and_periods_required(snapshot):
    now=snapshot['entities']['1']['quarters']['2024Q3'];prior=snapshot['entities']['1']['quarters']['2023Q3']
    assert analytics.pair_reason(now,{**prior,'currency':'EUR'},4,True)=='reporting_currency_changed'
    assert analytics.pair_reason(now,{**prior,'concept':'different'},4,True)=='accounting_concept_changed'
    assert analytics.pair_reason(now,{**prior,'days':200},4,True)=='incomparable_period_lengths'
    assert analytics.pair_reason({**now,'method':'annual_minus_nine_months'},prior,4,False)=='derived_quarter_excluded'

def test_history_window_and_comparison(snapshot):
    result=analytics.history(snapshot=snapshot)
    assert result['count']==40 and result['quarters'][0]['quarter']=='2014Q4'
    assert analytics.latest(comparison='quarter_over_quarter',snapshot=snapshot)['result']['companies_with_increasing_earnings']==2
    for quarter in ('2014Q3','2024Q4','bad'):
        with pytest.raises(analytics.InputError):analytics.latest(quarter,snapshot=snapshot)

def test_auth_success_billing_and_invalid_request(snapshot,tmp_path,monkeypatch):
    monkeypatch.setattr(analytics,'load',lambda:snapshot)
    cfg=tmp_path/'channels.json';cfg.write_text(json.dumps({'tokens':{'test':'test-only'}}));monkeypatch.setenv('EARNINGS_CHANNEL_CONFIG',str(cfg))
    with TestClient(app) as c:
        assert c.get('/earnings-growth/latest').status_code==401
        free=c.get('/earnings-growth/coverage');assert free.status_code==200 and free.headers['x-rapidapi-billing']=='Analytics=0'
        headers={'Authorization':'Bearer test-only'}
        for route in ('latest','history','contributors'):
            r=c.get('/earnings-growth/'+route,headers=headers)
            assert r.status_code==200 and r.headers['x-rapidapi-billing']=='Analytics=1'
        for query in ('quarter=2024Q4','comparison=no'):
            r=c.get('/earnings-growth/latest?'+query,headers=headers)
            assert r.status_code==422 and r.headers['x-rapidapi-billing']=='Analytics=0'
