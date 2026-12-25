import asyncio,json,os
from decimal import Decimal
from pathlib import Path
import httpx
from apify import Actor

EVENT='successful-query'
INDICATORS={'consumer_prices','core_consumer_prices','unemployment_rate','payroll_employment','treasury_2_year','treasury_10_year','treasury_30_year'}

def prepare(data):
    if not isinstance(data,dict):raise ValueError('Input must be an object.')
    if set(data)-{'mode','operation','category','indicator','window'}:raise ValueError('Unsupported input field.')
    mode=data.get('mode','sample')
    if mode not in ('sample','live'):raise ValueError('mode must be sample or live.')
    operation=data.get('operation','summary')
    if operation not in ('summary','indicator','yield-curve'):raise ValueError('Unknown operation.')
    query={}
    if operation=='summary':
        category=data.get('category','all')
        if category not in ('all','inflation','jobs','interest_rates'):raise ValueError('Unknown category.')
        if category!='all':query['category']=category
        path='/summary'
    else:
        indicator=data.get('indicator','payroll_employment')
        if indicator not in INDICATORS:raise ValueError('Unknown indicator.')
        daily=operation=='yield-curve' or indicator.startswith('treasury_')
        window=data.get('window',63 if daily else 12)
        if type(window)!=int or window not in ((42,63,126,252) if daily else (6,12,24)):raise ValueError('window is incompatible with the measure frequency.')
        query['window']=window
        path='/yield-curve' if operation=='yield-curve' else '/indicators/'+indicator+'/analysis'
    return mode,operation,path,query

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
            await Actor.push_data({'mode':'sample','operation':'fixed-inflation-example','result':payload})
            return
        billing()
        token=os.environ.get('NWCA_ECONOMIC_TOKEN','').strip()
        if not token:raise ValueError('Live analytics access is not configured; use sample mode or contact the publisher.')
        try:
            async with httpx.AsyncClient(timeout=30,follow_redirects=False) as c:
                r=await c.get('https://api.nwc-advisory.com/economic-data'+path,params=query,headers={'Authorization':'Bearer '+token})
            if r.status_code!=200:raise ValueError()
            payload=r.json()
            if not isinstance(payload,dict) or not ('analyses' in payload or 'summary' in payload):raise ValueError()
        except Exception:raise ValueError('Analytics unavailable or input rejected. No successful-query fee charged; do not retry automatically.') from None
        result=await Actor.push_data({'mode':'live','operation':operation,'result':payload},charged_event_name=EVENT)
        if result.charged_count!=1:raise ValueError('Analytics billing did not complete; inspect the run before retrying.')

if __name__=='__main__':asyncio.run(main())
