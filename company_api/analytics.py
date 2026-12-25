"""Conservative annual US-GAAP calculations with filing-matched inputs."""
import math,statistics
from datetime import date
from .catalog import COMPANIES,CONCEPTS,INSTANT,VERSION
from .storage import InputError,UnavailableError,load,provenance,digest

def parameters(symbol,years=5,filed_before=None):
    symbol=symbol.upper().strip()
    if symbol not in COMPANIES:raise InputError('Unsupported symbol. Use the company catalog.')
    if type(years)!=int or not 2<=years<=10:raise InputError('years must be an integer between 2 and 10.')
    try:cutoff=date.fromisoformat(filed_before) if filed_before else date.today()
    except (ValueError,TypeError):raise InputError('filed_before must be YYYY-MM-DD.') from None
    if cutoff>date.today():raise InputError('filed_before cannot be in the future.')
    return symbol,years,cutoff.isoformat()

def candidates(snapshot,metric,cutoff):
    facts=snapshot['data']['facts'].get('us-gaap',{});result=[]
    for rank,tag in enumerate(CONCEPTS[metric]):
        for r in facts.get(tag,{}).get('units',{}).get('USD',[]):
            try:
                if r.get('form') not in ('10-K','10-K/A') or r['filed']>cutoff or r['end']>cutoff:continue
                if not isinstance(r['val'],(int,float)) or isinstance(r['val'],bool) or not math.isfinite(r['val']):continue
                if metric not in INSTANT:
                    duration=(date.fromisoformat(r['end'])-date.fromisoformat(r['start'])).days+1
                    if not 330<=duration<=380:continue
                if not r.get('accn'):continue
                result.append({**r,'concept':tag,'rank':rank,'metric':metric})
            except (KeyError,ValueError,TypeError):continue
    return result

def choose(rows):
    if not rows:return None
    # Preferred taxonomy concept, newest filing; conflicting values in that filing fail closed.
    rank=min(r['rank'] for r in rows);rows=[r for r in rows if r['rank']==rank]
    latest=max((r['filed'],r['accn']) for r in rows)
    selected=[r for r in rows if (r['filed'],r['accn'])==latest]
    if len({r['val'] for r in selected})!=1:return None
    return selected[0]

def evidence(row,snapshot,all_rows):
    comparable=[r for r in all_rows if r['concept']==row['concept'] and r['end']==row['end'] and r.get('start')==row.get('start')]
    values={r['val'] for r in comparable}
    return {'concept':'us-gaap:'+row['concept'],'reported_value':row['val'],'units':'USD','period_start':row.get('start'),'period_end':row['end'],
            'filed':row['filed'],'form':row['form'],'accession':row['accn'],
            'filing_url':f"https://www.sec.gov/Archives/edgar/data/{snapshot['cik']}/{row['accn'].replace('-','')}/{row['accn']}-index.html",
            'reported_value_changed_across_filings':len(values)>1,
            'change_note':'Different reported values may reflect revisions, reclassifications or other filing changes; this is not a determination of a formal restatement.' if len(values)>1 else None}

def point(value,unit,formula,rows,snapshot,by_metric,reason=None):
    return {'value':round(value,6) if value is not None else None,'units':unit,'formula':formula,
            'status':'available' if value is not None else 'unavailable','reason':reason if value is None else None,
            'evidence':[evidence(r,snapshot,by_metric[r['metric']]) for r in rows if r]}

def calculate(symbol,years=5,filed_before=None,snapshot=None):
    symbol,years,cutoff=parameters(symbol,years,filed_before);snap=snapshot or load(symbol)
    by={m:candidates(snap,m,cutoff) for m in CONCEPTS}
    if not by['revenue']:raise UnavailableError('No supported annual revenue facts are available before this filing cutoff.')
    # Annual revenue anchors each fiscal period. Never combine fiscal years by their calendar label.
    anchors=[]
    for end in sorted({r['end'] for r in by['revenue']}):
        rows=[r for r in by['revenue'] if r['end']==end]
        starts={r['start'] for r in rows}
        if len(starts)>1:continue
        chosen=choose(rows)
        if chosen:anchors.append(chosen)
    if not anchors:raise UnavailableError('Annual periods are ambiguous or unsupported.')
    selected=anchors[-years:];periods=[];warnings=[]
    for anchor in selected:
        start,end=anchor['start'],anchor['end'];accn=anchor['accn']
        matched={'revenue':anchor}
        for metric in CONCEPTS:
            if metric=='revenue':continue
            matched[metric]=choose([r for r in by[metric] if r['end']==end and r['accn']==accn and (metric in INSTANT or r.get('start')==start)])
        def value(metric):return matched[metric]['val'] if matched[metric] else None
        def metric_value(metric):
            r=matched[metric]
            return point(value(metric),'USD','Reported annual value' if metric not in INSTANT else 'Reported fiscal year-end value',[r],snap,by,'Matching fact not found in the anchor filing.')
        measures={m:metric_value(m) for m in CONCEPTS}
        def ratio(name,numerator,denominator,scale=100):
            a,b=value(numerator),value(denominator)
            measures[name]=point(a/b*scale if a is not None and b is not None and b>0 else None,'percent' if scale==100 else 'ratio',f'{numerator} / {denominator}'+(' * 100' if scale==100 else ''),[matched[numerator],matched[denominator]],snap,by,'Matching facts and a positive denominator are required.')
        ratio('net_profit_margin','net_income','revenue');ratio('operating_profit_margin','operating_income','revenue')
        ratio('operating_cash_flow_margin','operating_cash_flow','revenue');ratio('liabilities_to_assets','liabilities','assets')
        ocf,capex=value('operating_cash_flow'),value('capital_expenditure')
        fcf=ocf-capex if ocf is not None and capex is not None and capex>=0 else None
        measures['free_cash_flow']=point(fcf,'USD','operating_cash_flow - capital_expenditure',[matched['operating_cash_flow'],matched['capital_expenditure']],snap,by,'Matching operating cash flow and non-negative capital expenditure are required.')
        rev=value('revenue');measures['free_cash_flow_margin']=point(fcf/rev*100 if fcf is not None and rev>0 else None,'percent','(operating_cash_flow - capital_expenditure) / revenue * 100',[matched['operating_cash_flow'],matched['capital_expenditure'],anchor],snap,by,'Matching free cash flow and positive revenue are required.')
        # Use the preceding annual revenue from the SAME filing and SAME concept.
        previous=choose([r for r in by['revenue'] if r['accn']==accn and r['concept']==anchor['concept'] and 330<=(date.fromisoformat(end)-date.fromisoformat(r['end'])).days<=380 and abs((date.fromisoformat(end)-date.fromisoformat(start)).days-(date.fromisoformat(r['end'])-date.fromisoformat(r['start'])).days)<=8])
        growth=(rev/previous['val']-1)*100 if previous and previous['val']>0 else None
        measures['revenue_growth']=point(growth,'percent','(current annual revenue / prior annual revenue - 1) * 100',[anchor,previous],snap,by,'Comparable prior annual revenue in the same filing/concept with a positive denominator is required.')
        periods.append({'period_start':start,'period_end':end,'duration_days':(date.fromisoformat(end)-date.fromisoformat(start)).days+1,'anchor_accession':accn,'measures':measures})
    summaries={}
    for name in periods[-1]['measures']:
        vals=[p['measures'][name]['value'] for p in periods if p['measures'][name]['value'] is not None]
        latest=periods[-1]['measures'][name]['value'];prior=periods[-2]['measures'][name]['value'] if len(periods)>1 else None
        adjacent=len(periods)>1 and 330<=(date.fromisoformat(periods[-1]['period_end'])-date.fromisoformat(periods[-2]['period_end'])).days<=380
        delta=latest-prior if latest is not None and prior is not None and adjacent else None
        summaries[name]={'latest':periods[-1]['measures'][name],
                         'median':round(statistics.median(vals),6) if vals else None,
                         'minimum':min(vals) if vals else None,'maximum':max(vals) if vals else None,
                         'valid_periods':len(vals),'latest_minus_previous_period':round(delta,6) if delta is not None else None,
                         'change_units':'percentage points' if periods[-1]['measures'][name]['units']=='percent' else 'USD',
                         'direction':'unavailable' if delta is None else 'increasing' if delta>0 else 'decreasing' if delta<0 else 'unchanged'}
    latest=periods[-1];missing=[k for k,v in latest['measures'].items() if v['value'] is None]
    if len(periods)<years:warnings.append('Fewer supported annual periods than requested.')
    if missing:warnings.append('Unavailable latest measures: '+', '.join(missing)+'. No values were estimated.')
    if (date.today()-date.fromisoformat(latest['period_end'])).days>450 and not filed_before:warnings.append('Latest supported annual reporting period is older than 450 days.')
    prov=provenance(snap)
    if prov['cache_stale']:warnings.append('Source retrieval is older than 48 hours; refresh may be delayed.')
    warnings.extend(['Annual reporting only; recent quarterly results are not included.',
                     'Free cash flow is NWCA operating cash flow minus reported PP&E purchases, not necessarily management adjusted free cash flow.',
                     'Liabilities include non-debt obligations; liabilities/assets is not debt/assets.',
                     'Historical medians use available supported fiscal periods; different industries are not interchangeable peers.'])
    definition={'methodology_version':VERSION,'symbol':symbol,'years':years,'filed_before':cutoff,'source_sha256':snap['source_sha256']}
    growth=summaries['revenue_growth']['latest']['value'];margin=summaries['net_profit_margin']['latest']['value']
    explanation=f"{COMPANIES[symbol]['name']}: fiscal year ended {latest['period_end']}. "
    explanation+=(f'Revenue changed {growth:+.2f}% against the comparable prior period in the same filing. ' if growth is not None else 'Comparable annual revenue growth is unavailable. ')
    explanation+=(f'Net profit margin was {margin:.2f}%. ' if margin is not None else '')
    return {'product':'Company Revenue, Profit and Cash Flow Trends','company':{'symbol':symbol,**COMPANIES[symbol]},
            'summary':explanation.strip(),'metrics':summaries,
            'coverage':{'requested_annual_periods':years,'used_annual_periods':len(periods),'start':periods[0]['period_start'],'end':latest['period_end'],'missing_latest_metrics':missing},
            'annual_trends':[{'period_start':p['period_start'],'period_end':p['period_end'],'revenue_growth_percent':p['measures']['revenue_growth']['value'],'net_profit_margin_percent':p['measures']['net_profit_margin']['value'],'free_cash_flow_margin_percent':p['measures']['free_cash_flow_margin']['value']} for p in periods],
            'source':prov,'warnings':warnings,'receipt':{**definition,'calculation_id':digest(definition)},
            'filing_cutoff_note':'Filters facts by filing date in the currently retrieved SEC snapshot. Not a complete historical point-in-time database; no acceptance-time or withdrawn-filing reconstruction.'}
