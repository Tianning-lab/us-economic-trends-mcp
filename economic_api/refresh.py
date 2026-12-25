"""Fetch the public launch data directly from government publishers, atomically."""
import argparse
import calendar
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone, date
from pathlib import Path
import xml.etree.ElementTree as ET
import httpx
from .catalog import SERIES

def finite_number(value):
    import math
    if value in ('', '.', None, '-', 'N/A'): return None
    number=float(value)
    if not math.isfinite(number): raise ValueError('Non-finite source value')
    return number

def parse_bls(payload):
    if payload.get('status')!='REQUEST_SUCCEEDED': raise ValueError('BLS request did not succeed')
    result={}
    by_provider={v['provider_id']:k for k,v in SERIES.items() if v['provider']=='BLS'}
    for series in payload.get('Results',{}).get('series',[]):
        key=by_provider.get(series['seriesID'])
        if key is None: continue
        rows=[]
        for item in series.get('data',[]):
            p=item['period']
            if not (p.startswith('M') and p[1:].isdigit() and 1<=int(p[1:])<=12):continue
            y,m=int(item['year']),int(p[1:])
            rows.append({'date':f'{y:04d}-{m:02d}-01','period_end':f'{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]}','value':finite_number(item['value']),'footnotes':[x['text'] for x in item.get('footnotes',[]) if x.get('text')]})
        if not rows: raise ValueError('BLS returned an empty series: '+key)
        result[key]=sorted(rows,key=lambda x:x['date'])
    if set(result)!=set(by_provider.values()):raise ValueError('BLS response missing required series')
    return result

def parse_treasury(body):
    root=ET.fromstring(body)
    result={k:[] for k,v in SERIES.items() if v['provider']=='US Treasury'}
    for node in root.iter():
        if node.tag.rsplit('}',1)[-1]!='properties':continue
        values={c.tag.rsplit('}',1)[-1]:c.text for c in node}
        when=values.get('NEW_DATE','')[:10]
        if not when: continue
        date.fromisoformat(when)
        for key in result:
            value=finite_number(values.get(SERIES[key]['provider_id']))
            result[key].append({'date':when,'period_end':when,'value':value,'footnotes':[]})
    if any(not rows for rows in result.values()):raise ValueError('Treasury response missing observations')
    return result

def atomic_json(path,payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf8') as stream:
            json.dump(payload,stream,ensure_ascii=False,allow_nan=False,separators=(',',':'))
            stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def refresh(data_dir,year=None):
    now=datetime.now(timezone.utc);year=year or now.year
    target=Path(data_dir)/'snapshot.json'
    old=json.loads(target.read_text()) if target.exists() else {'series':{}}
    updated=dict(old.get('series',{}));errors=[]
    retrieved=now.isoformat()
    with httpx.Client(timeout=45,follow_redirects=True,headers={'User-Agent':'NWCA-Economic-Data/1.0 (tnk@newwaycapital.com)'}) as client:
        for provider in ('BLS','US Treasury'):
            try:
                if provider=='BLS':
                    request={'seriesid':[v['provider_id'] for v in SERIES.values() if v['provider']==provider],'startyear':str(year-2),'endyear':str(year)}
                    response=client.post('https://api.bls.gov/publicAPI/v2/timeseries/data/',json=request);response.raise_for_status()
                    blobs=[response.content];rows=parse_bls(response.json())
                    sources=['https://api.bls.gov/publicAPI/v2/timeseries/data/']
                else:
                    rows={};blobs=[];sources=[]
                    for y in range(year-2,year+1):
                        url=f'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={y}'
                        response=client.get(url);response.raise_for_status();blobs.append(response.content);sources.append(url)
                        for key,items in parse_treasury(response.content).items():rows.setdefault(key,[]).extend(items)
                digest=hashlib.sha256(b''.join(blobs)).hexdigest()
                for key,items in rows.items():
                    # A future period or a duplicate date is an upstream-data error.
                    dedup={r['date']:r for r in items}
                    if len(dedup)!=len(items):raise ValueError('Duplicate source date')
                    if any(date.fromisoformat(r['date'])>now.date() for r in items):raise ValueError('Future observation date')
                for key,items in rows.items():
                    updated[key]={'metadata':SERIES[key],'retrieved_at':retrieved,'source_urls':sources,'source_sha256':digest,'observations':sorted(items,key=lambda r:r['date'])}
                # Source responses stay outside the public repository and public routes.
                archive=Path(data_dir)/'sources'/provider.replace(' ','_');archive.mkdir(parents=True,exist_ok=True)
                for i,body in enumerate(blobs):
                    f=archive/f'{digest}-{i}.raw'
                    if not f.exists():f.write_bytes(body)
            except Exception as exc:errors.append({'provider':provider,'error_type':type(exc).__name__,'message':'Refresh failed; retained previous successful source snapshot.'})
    payload={'schema_version':'1.0','refresh_attempted_at':retrieved,'refresh_errors':errors,'series':updated}
    if not updated: raise RuntimeError('No usable government data; nothing published')
    atomic_json(target,payload)
    return {'series':len(updated),'errors':errors,'data_through':{k:v['observations'][-1]['date'] for k,v in updated.items()}}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--data-dir',default=os.getenv('ECON_DATA_DIR','data'));args=parser.parse_args()
    result=refresh(args.data_dir);print(json.dumps(result));raise SystemExit(1 if result['errors'] else 0)
