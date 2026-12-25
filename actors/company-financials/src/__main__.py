import asyncio,json,os
from decimal import Decimal
from pathlib import Path
import httpx
from apify import Actor

EVENT='successful-query'
COMPANIES={'AAPL','MSFT','AMZN','GOOGL','META','NVDA','WMT','COST'}

def prepare(data):
    from datetime import date
    if not isinstance(data,dict) or set(data)-{'mode','operation','symbol','symbols','years','filed_before'}:raise ValueError('Unsupported input.')
    mode=data.get('mode','sample');operation=data.get('operation','analysis')
    if mode not in ('sample','live') or operation not in ('analysis','compare'):raise ValueError('Unknown mode or operation.')
    years=data.get('years',5)
    if type(years)!=int or not 2<=years<=10:raise ValueError('years must be 2-10.')
    query={'years':years}
    if operation=='analysis':
        symbol=data.get('symbol','AAPL').upper().strip()
        if symbol not in COMPANIES:raise ValueError('Unsupported company.')
        query['symbol']=symbol
    else:
        names=[s.strip().upper() for s in data.get('symbols','AAPL,MSFT').split(',')]
        if not 2<=len(names)<=3 or len(set(names))!=len(names) or not set(names)<=COMPANIES:raise ValueError('Choose two or three distinct supported symbols.')
        query['symbols']=','.join(names)
    if data.get('filed_before'):
        cutoff=date.fromisoformat(data['filed_before'])
        if cutoff>date.today():raise ValueError('Filing cutoff cannot be in the future.')
        query['filed_before']=cutoff.isoformat()
    return mode,operation,'/'+operation,query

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
            await Actor.push_data({'mode':'sample','operation':'fixed-company-example','result':payload})
            return
        billing()
        token=os.environ.get('NWCA_COMPANY_TOKEN','').strip()
        if not token:raise ValueError('Live analytics access is not configured; use sample mode or contact the publisher.')
        try:
            async with httpx.AsyncClient(timeout=30,follow_redirects=False) as c:
                r=await c.get('https://api.nwc-advisory.com/company-financials'+path,params=query,headers={'Authorization':'Bearer '+token})
            if r.status_code!=200:raise ValueError()
            payload=r.json()
            if not isinstance(payload,dict) or not ('analyses' in payload or 'summary' in payload):raise ValueError()
        except Exception:raise ValueError('Analytics unavailable or input rejected. No successful-query fee charged; do not retry automatically.') from None
        result=await Actor.push_data({'mode':'live','operation':operation,'result':payload},charged_event_name=EVENT)
        if result.charged_count!=1:raise ValueError('Analytics billing did not complete; inspect the run before retrying.')

if __name__=='__main__':asyncio.run(main())
