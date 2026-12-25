import json, os
from datetime import date, datetime, timezone
from pathlib import Path
from .catalog import SERIES

class DataError(ValueError):pass

def load():
    try:return json.loads((Path(os.getenv('ECON_DATA_DIR','data'))/'snapshot.json').read_text())
    except (OSError,ValueError):raise DataError('Data snapshot unavailable; try coverage before requesting data.') from None

def month_before(d,months):
    n=d.year*12+d.month-1-months
    return f'{n//12:04d}-{n%12+1:02d}-01'

def observations(identifier,start=None,end=None,limit=100,offset=0,transform='level',snapshot=None):
    if identifier not in SERIES:raise DataError('Unknown indicator. Call the indicator catalog.')
    if type(limit)!=int or not 1<=limit<=500 or type(offset)!=int or not 0<=offset<=100000:raise DataError('limit must be 1-500; offset 0-100000.')
    try:
        start_date=date.fromisoformat(start) if start else date.min
        end_date=date.fromisoformat(end) if end else date.max
    except ValueError:raise DataError('Dates must use YYYY-MM-DD.') from None
    if start_date>end_date:raise DataError('start_date must be on or before end_date.')
    meta=SERIES[identifier]
    if transform not in ('level','month_change','year_change_percent'):raise DataError('Unsupported transformation.')
    if transform!='level' and meta['frequency']!='monthly':raise DataError('Monthly transformations require a monthly indicator.')
    if transform=='year_change_percent' and meta['units']=='percent':raise DataError('Use level or month_change for percentage rates.')
    snap=snapshot or load();entry=snap['series'].get(identifier)
    if not entry:raise DataError('Indicator has no successfully retrieved observations.')
    today=date.today();retrieved=datetime.fromisoformat(entry['retrieved_at'])
    lookup={r['date']:r['value'] for r in entry['observations']}
    result=[]
    for row in entry['observations']:
        d=date.fromisoformat(row['date']);r=dict(row)
        if transform!='level':
            prior=lookup.get(month_before(d,1 if transform=='month_change' else 12))
            r['value']=None if prior is None or r['value'] is None or (transform=='year_change_percent' and prior==0) else round(r['value']-prior if transform=='month_change' else (r['value']/prior-1)*100,6)
            r['missing_reason']='Required current or prior observation unavailable' if r['value'] is None else None
        if start_date<=d<=end_date:result.append(r)
    units=meta['units']
    if transform=='year_change_percent':units='percent change from the same month a year earlier'
    if transform=='month_change' and units=='percent':units='percentage points'
    valid=[r for r in entry['observations'] if r['value'] is not None]
    through=valid[-1]['period_end'] if valid else None
    cache_age=max(0,(datetime.now(timezone.utc)-retrieved).total_seconds()/3600)
    age=(today-date.fromisoformat(through)).days if through else None
    return {'indicator':meta,'transform':transform,'units':units,'observations':result[offset:offset+limit],
            'pagination':{'total':len(result),'offset':offset,'limit':limit,'next_offset':offset+limit if offset+limit<len(result) else None},
            'freshness':{'retrieved_at':entry['retrieved_at'],'latest_nonmissing_period_end':through,'cache_age_hours':round(cache_age,2),'stale':cache_age>36 or age is None or age>(50 if meta['frequency']=='monthly' else 7),'definition':'stale if retrieval exceeds 36 hours, or latest monthly period end exceeds 50 days / daily observation exceeds 7 days'},
            'source':{'provider':meta['provider'],'url':meta['source_url'],'attribution':meta['attribution'],'response_sha256':entry['source_sha256']},
            'revision_basis':'latest retrieved values; date filters are observation dates, not information-availability dates'}

def latest(category=None,snapshot=None):
    if category not in (None,'inflation','jobs','interest_rates'):raise DataError('Unknown category.')
    snap=snapshot or load();items=[]
    for key,meta in SERIES.items():
        if category and meta['category']!=category:continue
        series=observations(key,limit=500,snapshot=snap)
        rows=snap['series'][key]['observations'];valid=[r for r in rows if r['value'] is not None]
        point=valid[-1] if valid else None
        item={k:series[k] for k in ('indicator','freshness','source','revision_basis')};item['latest']=point
        if meta['frequency']=='monthly' and point:
            trans='year_change_percent' if meta['category']=='inflation' else 'month_change'
            changes=observations(key,start=point['date'],end=point['date'],transform=trans,snapshot=snap)
            item['change']={'method':trans,'units':changes['units'],'value':changes['observations'][0]['value']}
        items.append(item)
    return {'indicators':items,'note':'Each indicator has its own observation period. These are published economic observations, not forecasts or investment recommendations.'}

def yield_spread(start=None,end=None,limit=100,offset=0,snapshot=None):
    snap=snapshot or load()
    short=observations('treasury_2_year',start,end,500,0,snapshot=snap)
    # Join full source history on exact date, then paginate; never forward-fill.
    two={r['date']:r['value'] for r in snap['series']['treasury_2_year']['observations']}
    ten=observations('treasury_10_year',start,end,500,0,snapshot=snap)
    rows=[]
    for r in snap['series']['treasury_10_year']['observations']:
        d=r['date']
        if (start and d<start) or (end and d>end):continue
        a,b=r['value'],two.get(d)
        rows.append({'date':d,'value':None if a is None or b is None else round(a-b,6)})
    if type(limit)!=int or not 1<=limit<=500 or type(offset)!=int or not 0<=offset<=100000:raise DataError('Invalid pagination.')
    return {'measure':'10-year minus 2-year US Treasury par yield','units':'percentage points','calculation':'treasury_10_year - treasury_2_year on the same observation date','observations':rows[offset:offset+limit],'pagination':{'total':len(rows),'offset':offset,'limit':limit,'next_offset':offset+limit if offset+limit<len(rows) else None},'sources':[short['source'],ten['source']],'freshness':[short['freshness'],ten['freshness']],'note':'A negative spread indicates an inverted curve, not a recession probability.'}

def coverage():
    snap=load();items=[]
    for key,meta in SERIES.items():
        entry=snap['series'].get(key);rows=entry['observations'] if entry else []
        items.append({**meta,'available':bool(rows),'start_date':rows[0]['date'] if rows else None,'end_date':rows[-1]['date'] if rows else None,'observations':len(rows),'retrieved_at':entry['retrieved_at'] if entry else None})
    return {'indicators':items,'refresh_attempted_at':snap['refresh_attempted_at'],'refresh_errors':snap['refresh_errors'],'archive_note':'The supplied FRED archive is a separate private source; these public endpoints retrieve government data directly.'}
