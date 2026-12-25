import asyncio,json,os
from decimal import Decimal
from pathlib import Path
import httpx
from apify import Actor

EVENT='successful-query'
def prepare(data):
    import re
    if not isinstance(data,dict) or set(data)-{'mode','operation','comparison','quarter','include_derived','status','limit','offset','metric'}:raise ValueError('Unsupported input.')
    mode=data.get('mode','sample');operation=data.get('operation','latest')
    if mode not in ('sample','live') or operation not in ('latest','history','contributors','performance_latest','performance_history'):raise ValueError('Unknown mode or operation.')
    comparison=data.get('comparison','year_over_year');derived=data.get('include_derived',True)
    if comparison not in ('year_over_year','quarter_over_quarter') or type(derived)!=bool:raise ValueError('Invalid comparison options.')
    query={'comparison':comparison,'include_derived':derived}
    if operation.startswith('performance_'):
        metric=data.get('metric','revenue_growth')
        if metric not in ('revenue_growth','operating_margin_improvement','narrowing_losses'):raise ValueError('Unknown financial performance metric.')
        query['metric']=metric
    if data.get('quarter') and operation not in ('history','performance_history'):
        if not re.fullmatch(r'\d{4}Q[1-4]',data['quarter']):raise ValueError('Use YYYYQ1 through YYYYQ4.')
        query['quarter']=data['quarter']
    if operation=='contributors':
        status=data.get('status','increasing');limit=data.get('limit',25);offset=data.get('offset',0)
        if status not in ('increasing','decreasing','unchanged','unavailable') or type(limit)!=int or not 1<=limit<=100 or type(offset)!=int or offset<0:raise ValueError('Invalid contributor filters.')
        query.update(status=status,limit=limit,offset=offset)
    return mode,operation,'/'+operation.replace('performance_','performance/'),query

def billing():
    manager=Actor.get_charging_manager();info=manager.get_pricing_info()
    if not info.is_pay_per_event or info.per_event_prices.get(EVENT)!=Decimal('0.01'):raise ValueError('Live mode requires the configured $0.01 successful-query price.')
    if any(price>0 for name,price in info.per_event_prices.items() if name!=EVENT):raise ValueError('Unexpected additional fee; publisher must correct pricing.')
    remaining=manager.calculate_max_event_charge_count_within_limit(EVENT)
    if remaining is not None and remaining<1:raise ValueError('Run budget cannot cover one analytics query.')

async def main():
    async with Actor:
        mode,operation,path,query=prepare(await Actor.get_input() or {})
        if mode=='sample':
            payload=json.loads(Path('sample.json').read_text())
            await Actor.push_data({'mode':'sample','operation':'fixed-earnings-share-example','result':payload})
            return
        billing()
        token=os.environ.get('NWCA_EARNINGS_TOKEN','').strip()
        if not token:raise ValueError('Live analytics access is not configured; use sample mode or contact the publisher.')
        try:
            async with httpx.AsyncClient(timeout=40,follow_redirects=False) as c:
                r=await c.get('https://api.nwc-advisory.com/earnings-growth'+path,params=query,headers={'Authorization':'Bearer '+token})
            if r.status_code!=200:raise ValueError()
            payload=r.json()
            if not isinstance(payload,dict) or not ('analyses' in payload or 'summary' in payload):raise ValueError()
        except Exception:raise ValueError('Analytics unavailable or input rejected. No successful-query fee charged; do not retry automatically.') from None
        result=await Actor.push_data({'mode':'live','operation':operation,'result':payload},charged_event_name=EVENT)
        if result.charged_count!=1:raise ValueError('Analytics billing did not complete; inspect the run before retrying.')

if __name__=='__main__':asyncio.run(main())
