from . import analytics
from .catalog import COMPANIES,TITLE,VERSION
from .storage import load,UnavailableError,InputError

def coverage():
    companies=[]
    for symbol,item in COMPANIES.items():
        try:
            snap=load(symbol)
            analysis=analytics.calculate(symbol,snapshot=snap)
            missing=analysis['coverage']['missing_latest_metrics']
            companies.append({'symbol':symbol,**item,'available':True,'retrieved_at':snap['retrieved_at'],
                              'annual_period_end':analysis['coverage']['end'],'missing_metrics':missing,
                              'available_metrics':[k for k in analysis['metrics'] if k not in missing]})
        except UnavailableError:companies.append({'symbol':symbol,**item,'available':False})
    return {'product':TITLE,'methodology_version':VERSION,'companies':companies,'price_usd':'0.01',
            'frequency':'annual filings, refreshed daily','data_source':'Free public SEC company facts; no market price feed.',
            'notice':'Original SEC data is free. NWCA charges for calculations and API delivery. Analytics contain source references and completeness warnings.'}

def compare(symbols,years=5,filed_before=None):
    names=[s.strip().upper() for s in symbols.split(',')]
    if not 2<=len(names)<=3 or len(set(names))!=len(names):raise InputError('Provide two or three distinct supported symbols separated by commas.')
    for s in names:analytics.parameters(s,years,filed_before)
    results=[analytics.calculate(s,years,filed_before) for s in names]
    rows=[]
    for r in results:
        rows.append({'company':r['company'],'period_end':r['coverage']['end'],
                     'revenue_growth':r['metrics']['revenue_growth'],'net_profit_margin':r['metrics']['net_profit_margin'],
                     'free_cash_flow_margin':r['metrics']['free_cash_flow_margin'],'liabilities_to_assets':r['metrics']['liabilities_to_assets'],
                     'source':r['source'],'receipt':r['receipt'],'warnings':r['warnings']})
    return {'summary':'Side-by-side company financial comparisons; no investment ranking.','companies':rows,
            'comparison_warnings':['Fiscal year-end dates may differ. This is not a same-calendar-period comparison.',
                                   'Companies are user-selected, not a validated industry peer group. Accounting methods and business models may differ.'],
            'same_fiscal_period_end':len({r['period_end'] for r in rows})==1,'methodology_version':VERSION}
