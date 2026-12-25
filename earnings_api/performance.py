"""Aggregate financial performance; descriptive measures, not causal attribution."""
import json,os
from pathlib import Path
from functools import lru_cache
from decimal import Decimal
from datetime import datetime,timezone
from .analytics import InputError,UnavailableError,pair_reason,quarter_index
from .build import qlabel

VERSION='1.0.0'
TITLE='Company Revenue Growth, Operating Margin and Loss Recovery API'
METRICS={
 'revenue_growth':{'name':'Share of companies with growing revenue','denominator':'Companies with comparable quarterly revenue, positive prior revenue and nonnegative current revenue.','condition':'Current revenue > comparison revenue.','median_change_unit':'percent revenue growth'},
 'operating_margin_improvement':{'name':'Share of companies with improving operating profit margins','denominator':'Companies with comparable operating income and positive revenue in both periods, with identical income/revenue fiscal dates and currency within each period.','condition':'Current operating income / revenue > comparison operating income / revenue.','median_change_unit':'percentage points of operating margin'},
 'narrowing_losses':{'name':'Share of previously loss-making companies with narrowing losses','denominator':'Companies with comparable quarterly net income and a net loss in the comparison quarter.','condition':'Comparison net income < current net income < 0. Break-even/profit recoveries are separate.','median_change_unit':None},
}
REVENUE_CONCEPTS=[('us-gaap',t,'revenue') for t in ('RevenueFromContractWithCustomerExcludingAssessedTax','RevenueFromContractWithCustomerIncludingAssessedTax','Revenues','SalesRevenueNet')]+[('ifrs-full','Revenue','revenue')]
OPERATING_CONCEPTS=[('us-gaap','OperatingIncomeLoss','operating income')]

def classify(points,quarter,comparison,include_derived,metric):
    lag=4 if comparison=='year_over_year' else 1
    prior_label=qlabel(quarter_index(quarter)-lag)
    def pair(kind):
        now=points[kind].get(quarter);prior=points[kind].get(prior_label)
        if not now:return None,None,'missing_current_'+kind
        reason=pair_reason(now,prior,lag,include_derived)
        return now,prior,reason
    kind='earnings' if metric=='narrowing_losses' else 'revenue'
    now,prior,reason=pair(kind)
    if reason:return {'reason':reason}
    a,b=Decimal(now['value']),Decimal(prior['value'])
    if metric=='narrowing_losses':
        if b>=0:return {'reason':'comparison_company_not_loss_making'}
        return {'reason':None,'positive':b<a<0,'recovered':a>=0,'widened':a<b,'unchanged':a==b}
    if b<=0 or a<0 or (metric=='operating_margin_improvement' and a==0):return {'reason':'nonpositive_revenue_base_or_invalid_current_revenue'}
    if metric=='revenue_growth':return {'reason':None,'positive':a>b,'change':100*(a-b)/b}
    op,prior_op,reason=pair('operating_income')
    if reason:return {'reason':reason}
    for income,revenue in ((op,now),(prior_op,prior)):
        if (income['start'],income['end'],income['currency'])!=(revenue['start'],revenue['end'],revenue['currency']):return {'reason':'income_revenue_period_or_currency_mismatch'}
    margin=Decimal(op['value'])/a;prior_margin=Decimal(prior_op['value'])/b
    return {'reason':None,'positive':margin>prior_margin,'change':100*(margin-prior_margin)}

@lru_cache(maxsize=1)
def _load(path,mtime):return json.loads(Path(path).read_text())
def load():
    path=Path(os.getenv('EARNINGS_DATA_DIR','data/earnings'))/'performance.json'
    try:return _load(str(path),path.stat().st_mtime_ns)
    except (OSError,ValueError):raise UnavailableError('Financial performance snapshot is unavailable.') from None

def result(operation='latest',metric='revenue_growth',comparison='year_over_year',include_derived=True,quarter=None,snapshot=None):
    if metric not in METRICS or comparison not in ('year_over_year','quarter_over_quarter') or type(include_derived)!=bool:raise InputError('Invalid financial performance options.')
    if operation not in ('latest','history'):raise InputError('Use latest or history.')
    snap=snapshot or load();rows=snap['series'][comparison+':'+str(include_derived).lower()][metric]
    selected=rows
    if operation=='latest':
        quarter=quarter or snap['latest_completed_quarter'];quarter_index(quarter)
        selected=[r for r in rows if r['quarter']==quarter]
        if not selected:raise InputError('Quarter outside the supported ten-year window.')
    out={'product':TITLE,'metric':metric,'definition':METRICS[metric],
         'formula':'100 * qualifying_companies / eligible_companies','unit':'percent','change_unit':'percentage points',
         'comparison':comparison,'include_derived_fourth_quarters':include_derived,'methodology_version':VERSION,
         'source':snap['source'],'coverage':snap['coverage'],
         'warnings':['Independent overlapping measures, not a causal decomposition of earnings growth. Do not add their percentages.',
                     'Latest-revised reports, not historical point-in-time vintages. Calendar-aligned fiscal quarters; coverage varies.',
                     'Standard supported tags only; operating-margin coverage is US-GAAP OperatingIncomeLoss. Specialized financial-sector revenue may be unavailable.',
                     'Nominal revenue, not inflation-adjusted or organic growth. Operating margin is not net margin.',
                     'Derived Q4 uses annual minus nine-month values and may mix filing revisions. Use include_derived=false to exclude.',
                     'Missing or incomparable observations are excluded, not classified as declining. Empty denominators return null.'],
         'summary':METRICS[metric]['name']+(' over 40 quarters.' if operation=='history' else ' for '+selected[0]['quarter']+'.')}
    out['source']={**out['source'],'stale':(datetime.now(timezone.utc)-datetime.fromisoformat(out['source']['retrieved_at'])).total_seconds()>172800}
    if operation=='history':out.update(quarters=selected,count=len(selected))
    else:out['result']=selected[0]
    return out

def coverage():
    snap=load()
    return {'product':TITLE,'metrics':METRICS,'latest_completed_quarter':snap['latest_completed_quarter'],'quarters':40,'price_usd':'0.01','source':snap['source'],'coverage':snap['coverage']}
