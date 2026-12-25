import json,os,re
from datetime import date,datetime,timezone
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from .catalog import TITLE,VERSION
from .build import qindex,qlabel

class InputError(ValueError):pass
class UnavailableError(RuntimeError):pass

def share(numerator,denominator):
    return round(100*numerator/denominator,4) if denominator else None

def share_change(now_count,now_total,prior_count,prior_total):
    # Difference of unrounded proportions, expressed in percentage points.
    return round(100*(now_count/now_total-prior_count/prior_total),4) if now_total and prior_total else None
def quarter_index(label):
    if not isinstance(label,str) or not re.fullmatch(r'\d{4}Q[1-4]',label):raise InputError('Quarter must be YYYYQ1 through YYYYQ4.')
    return qindex(int(label[:4]),int(label[-1]))
@lru_cache(maxsize=2)
def _load(path,mtime):return json.loads(Path(path).read_text())
def load():
    try:
        path=Path(os.getenv('EARNINGS_DATA_DIR','data/earnings'))/'snapshot.json'
        return _load(str(path),path.stat().st_mtime_ns)
    except (OSError,ValueError):raise UnavailableError('Earnings snapshot is unavailable.') from None

def pair_reason(now,prior,lag,include_derived):
    if not prior:return 'missing_comparison_quarter'
    if now['currency']!=prior['currency']:return 'reporting_currency_changed'
    if now['concept']!=prior['concept']:return 'accounting_concept_changed'
    if abs(now['days']-prior['days'])>8:return 'incomparable_period_lengths'
    gap=(date.fromisoformat(now['end'])-date.fromisoformat(prior['end'])).days
    if not ((330<=gap<=400) if lag==4 else (70<=gap<=110)):return 'incomparable_period_dates'
    if not include_derived and (now['method']!='reported_quarter' or prior['method']!='reported_quarter'):return 'derived_quarter_excluded'
    return None

def quarter_members(snap,quarter,comparison='year_over_year',include_derived=True):
    index=quarter_index(quarter)
    if comparison not in ('year_over_year','quarter_over_quarter'):raise InputError('Unknown earnings comparison.')
    lag=4 if comparison=='year_over_year' else 1;prior_label=qlabel(index-lag)
    rows=[]
    for cik,entity in snap['entities'].items():
        now=entity['quarters'].get(quarter);prior=entity['quarters'].get(prior_label)
        if not now:
            if quarter in entity.get('reported_periods',[]):rows.append({'cik':cik,'name':entity['name'],'status':'unavailable','reason':'no_unambiguous_standalone_quarter','current':None,'prior':None})
            continue
        reason=pair_reason(now,prior,lag,include_derived)
        status='unavailable'
        if not reason:
            a,b=Decimal(now['value']),Decimal(prior['value'])
            status='increasing' if a>b else 'decreasing' if a<b else 'unchanged'
        rows.append({'cik':cik,'name':entity['name'],'status':status,'reason':reason,'current':now,'prior':prior})
    return rows

def aggregate(snap,quarter,comparison,include_derived):
    rows=quarter_members(snap,quarter,comparison,include_derived);sets={k:{r['cik'] for r in rows if r['status']==k} for k in ('increasing','decreasing','unchanged','unavailable')}
    comparable=sets['increasing']|sets['decreasing']|sets['unchanged'];n=len(comparable)
    reasons={}
    for row in rows:
        if row['reason']:reasons[row['reason']]=reasons.get(row['reason'],0)+1
    increasing=[r for r in rows if r['status']=='increasing']
    return {'quarter':quarter,'comparison_quarter':qlabel(quarter_index(quarter)-(4 if comparison=='year_over_year' else 1)),
            'increasing_share_percent':share(len(sets['increasing']),n),
            'companies_with_increasing_earnings':len(sets['increasing']),'companies_with_decreasing_earnings':len(sets['decreasing']),
            'companies_with_unchanged_earnings':len(sets['unchanged']),'comparable_companies':n,
            'reported_with_supported_earnings_concept':len(rows),'unavailable_comparisons':len(sets['unavailable']),
            'profitable_and_increasing':sum(Decimal(r['current']['value'])>0 for r in increasing),
            'loss_narrowing_but_still_negative':sum(Decimal(r['current']['value'])<0 for r in increasing),
            'loss_to_profit_turnarounds':sum(Decimal(r['prior']['value'])<0<Decimal(r['current']['value']) for r in increasing),
            'comparisons_using_derived_quarters':sum(r['status']!='unavailable' and any(x['method']!='reported_quarter' for x in (r['current'],r['prior'])) for r in rows),
            'unavailable_reasons':reasons},sets,comparable

def validate(snap,quarter,comparison):
    quarter=quarter or snap['latest_completed_quarter'];i=quarter_index(quarter);last=quarter_index(snap['latest_completed_quarter'])
    if not last-39<=i<=last:raise InputError('Quarter is outside the supported ten-year (40-quarter) output window.')
    if comparison not in ('year_over_year','quarter_over_quarter'):raise InputError('Unknown comparison.')
    return quarter

def with_changes(snap,quarter,comparison,include_derived):
    current,sets,eligible=aggregate(snap,quarter,comparison,include_derived)
    previous,previous_sets,previous_eligible=aggregate(snap,qlabel(quarter_index(quarter)-1),comparison,include_derived)
    yearago,_,_=aggregate(snap,qlabel(quarter_index(quarter)-4),comparison,include_derived)
    shared=eligible&previous_eligible
    current['change_in_increasing_share_pp_vs_previous_quarter']=share_change(len(sets['increasing']),len(eligible),previous['companies_with_increasing_earnings'],previous['comparable_companies'])
    current['change_in_increasing_share_pp_vs_year_ago']=share_change(len(sets['increasing']),len(eligible),yearago['companies_with_increasing_earnings'],yearago['comparable_companies'])
    current['change_in_growing_company_count_vs_previous_quarter']=current['companies_with_increasing_earnings']-previous['companies_with_increasing_earnings']
    current['change_in_growing_company_count_vs_year_ago']=current['companies_with_increasing_earnings']-yearago['companies_with_increasing_earnings']
    current['matched_cohort']={'increasing_share_percent_now':share(len(sets['increasing']&shared),len(shared)),
                               'increasing_share_percent_previous_quarter':share(len(previous_sets['increasing']&shared),len(shared)),
                               'change_in_increasing_share_pp':share_change(len(sets['increasing']&shared),len(shared),len(previous_sets['increasing']&shared),len(shared)),
                               'companies':len(shared),'growing_now':len(sets['increasing']&shared),
                               'growing_previous_quarter':len(previous_sets['increasing']&shared),
                               'change':len(sets['increasing']&shared)-len(previous_sets['increasing']&shared),
                               'growing_entrants':len(sets['increasing']-previous_eligible),'growing_exits':len(previous_sets['increasing']-eligible),
                               'identity':'supporting count change = matched-cohort count change + growing entrants - growing exits'}
    return current

def envelope(snap,comparison,include_derived):
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(snap['retrieved_at'])).total_seconds()/86400
    return {'product':TITLE,'comparison':comparison,'include_derived_fourth_quarters':include_derived,
            'primary_metric':{'field':'increasing_share_percent','unit':'percent','formula':'100 * companies_with_increasing_earnings / comparable_companies','weighting':'Equal weight per eligible SEC CIK; not market-cap weighted.','change_unit':'percentage points','denominator':'Companies with valid, comparable current and comparison quarterly earnings; unavailable comparisons are excluded, not treated as non-growing.','empty_denominator':'null, never zero percent'},
            'earnings_definition':'Reported net income attributable to parent, with consolidated profit/loss fallback; current and comparison concept and currency must match. Loss narrowing counts as increasing and is separately identified.',
            'universe':'All entities in the SEC company-facts bulk archive scanned, without a current-listed-company filter. Counts cover supported standard earnings tags and comparable quarterly periods, not every company worldwide or every filer.',
            'methodology_version':VERSION,'source':{'url':snap['source_url'],'sha256':snap['source_sha256'],'retrieved_at':snap['retrieved_at'],'age_days':round(max(age,0),3),'stale':age>2},
            'warnings':['Latest-retrieved filing values, not historical information-availability vintages. Shares and counts can change after amendments.',
                        'Fiscal quarters are mapped to the nearest calendar quarter-end within 45 days; companies do not share identical reporting dates.',
                        'Annual minus nine-month derived quarters may combine different filings and revision bases; use include_derived=false for direct-only comparisons.',
                        'Reporting coverage varies across quarters. Percentages normalize group size but not changes in company composition; inspect the denominator and matched-cohort percentage-point change.',
                        'No EPS, consensus estimates or stock prices are used. Raw company financial feeds are not returned.']}

def latest(quarter=None,comparison='year_over_year',include_derived=True,snapshot=None):
    snap=snapshot or load();quarter=validate(snap,quarter,comparison);out=with_changes(snap,quarter,comparison,include_derived)
    value=out['increasing_share_percent'];change=out['change_in_increasing_share_pp_vs_previous_quarter']
    headline=f'{value:.2f}%' if value is not None else 'Unavailable (no comparable reports)'
    movement=f'{change:+.2f} percentage points' if change is not None else 'unavailable'
    return {**envelope(snap,comparison,include_derived),'result':out,'summary':f"{quarter}: {headline} of comparable SEC reporters had higher quarterly earnings ({comparison.replace('_',' ')}). Share change versus the previous quarter: {movement}. Supporting coverage: {out['companies_with_increasing_earnings']:,} growing / {out['comparable_companies']:,} comparable companies."}

def history(comparison='year_over_year',include_derived=True,snapshot=None):
    snap=snapshot or load();validate(snap,None,comparison);last=quarter_index(snap['latest_completed_quarter'])
    rows=[with_changes(snap,qlabel(i),comparison,include_derived) for i in range(last-39,last+1)]
    return {**envelope(snap,comparison,include_derived),'quarters':rows,'count':40,
            'summary':'Ten years of the percentage of companies with growing quarterly earnings, changes in percentage points, matched-cohort shares and supporting reporting counts.'}

def members(quarter=None,comparison='year_over_year',include_derived=True,status='increasing',limit=25,offset=0,snapshot=None):
    snap=snapshot or load();quarter=validate(snap,quarter,comparison)
    if status not in ('increasing','decreasing','unchanged','unavailable'):raise InputError('Unknown status.')
    if type(limit)!=int or not 1<=limit<=100 or type(offset)!=int or offset<0:raise InputError('limit 1-100; offset non-negative.')
    rows=sorted((r for r in quarter_members(snap,quarter,comparison,include_derived) if r['status']==status),key=lambda r:int(r['cik']))
    def proof(r):
        output={'cik':r['cik'],'name':r['name'],'status':r['status'],'reason':r['reason']}
        for key in ('current','prior'):
            value=r[key]
            output[key]=None if not value else {'start':value['start'],'end':value['end'],'concept':value['concept'],'currency':value['currency'],'method':value['method'],
                'filings':[{'accession':x['accn'],'filed':x['filed'],'url':f"https://www.sec.gov/Archives/edgar/data/{int(r['cik'])}/{x['accn'].replace('-','')}/{x['accn']}-index.html"} for x in value['evidence']]}
        return output
    return {**envelope(snap,comparison,include_derived),'quarter':quarter,'summary':'Companies supporting the earnings-growth proportion, with filing references; no raw earnings series.',
            'companies':[proof(r) for r in rows[offset:offset+limit]],'pagination':{'total':len(rows),'limit':limit,'offset':offset,'next_offset':offset+limit if offset+limit<len(rows) else None}}

def coverage():
    snap=load();last=quarter_index(snap['latest_completed_quarter'])
    return {'product':TITLE,'methodology_version':VERSION,'first_quarter':qlabel(last-39),'latest_completed_quarter':qlabel(last),'quarters':40,
            'archive_quality':snap['quality'],'source_url':snap['source_url'],'retrieved_at':snap['retrieved_at'],
            'price_usd':'0.01','free_source_notice':'SEC company-facts data is freely available. NWCA charges for calculated breadth analytics and API delivery.',
            'scope':'All archive entities scanned; supported standardized quarterly earnings only, including historical/non-current reporters. Not restricted to the eight-company pilot.',
            'comparisons':['year_over_year','quarter_over_quarter']}
