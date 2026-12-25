"""Scan free SEC archive once; serve compact precomputed aggregates, not raw feeds."""
import hashlib,json,zipfile
from collections import Counter
from datetime import date,datetime,timezone
from decimal import Decimal
from pathlib import Path
from statistics import median
from .build import extract,last_completed,qlabel
from .catalog import SOURCE
from .analytics import share,share_change
from .performance import METRICS,REVENUE_CONCEPTS,OPERATING_CONCEPTS,classify,VERSION
from economic_api.refresh import atomic_json

def bucket():return {'eligible':set(),'positive':set(),'changes':[],'reasons':Counter(),'recovered':0,'widened':0,'unchanged':0}
def summarize(b,current_index,previous,yearago,metric):
    positive=len(b['positive']);eligible=len(b['eligible']);shared=b['eligible']&previous['eligible']
    row={'quarter':qlabel(current_index),'qualifying_share_percent':share(positive,eligible),'qualifying_companies':positive,'eligible_companies':eligible,
         'change_pp_vs_previous_quarter':share_change(positive,eligible,len(previous['positive']),len(previous['eligible'])),
         'change_pp_vs_year_ago':share_change(positive,eligible,len(yearago['positive']),len(yearago['eligible'])),
         'matched_cohort':{'companies':len(shared),'qualifying_share_percent_now':share(len(b['positive']&shared),len(shared)),
                          'qualifying_share_percent_previous_quarter':share(len(previous['positive']&shared),len(shared)),
                          'change_pp':share_change(len(b['positive']&shared),len(shared),len(previous['positive']&shared),len(shared))},
         'exclusions':dict(b['reasons'])}
    if metric=='narrowing_losses':
        row.update(recovered_to_break_even_or_profit_share_percent=share(b['recovered'],eligible),widening_losses_share_percent=share(b['widened'],eligible),unchanged_losses_share_percent=share(b['unchanged'],eligible))
    else:row.update(median_company_change=round(float(median(b['changes'])),6) if b['changes'] else None,median_change_unit=METRICS[metric]['median_change_unit'])
    return row

def build(archive,output,today=None):
    today=today or date.today();last=last_completed(today);first=last-47
    modes=[(comparison,derived) for comparison in ('year_over_year','quarter_over_quarter') for derived in (True,False)]
    buckets={(c,d,m,q):bucket() for c,d in modes for m in METRICS for q in range(last-43,last+1)}
    counts=Counter();started=datetime.now(timezone.utc).isoformat()
    with Path(archive).open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    with zipfile.ZipFile(archive) as z:
        for i,entry in enumerate(x for x in z.infolist() if x.filename.endswith('.json')):
            entity=json.loads(z.read(entry));counts['archive_entities_scanned']+=1
            if 'cik' not in entity:counts['records_without_cik']+=1;continue
            cik=int(entity['cik']);points={}
            for kind,concepts in [('earnings',None),('revenue',REVENUE_CONCEPTS),('operating_income',OPERATING_CONCEPTS)]:
                points[kind]=extract(entity,first,last,today,concepts)[0]
                if points[kind]:counts['entities_with_'+kind]+=1
            for c,d in modes:
                for m in METRICS:
                    for q in range(last-43,last+1):
                        b=buckets[c,d,m,q];r=classify(points,qlabel(q),c,d,m)
                        if r['reason']:b['reasons'][r['reason']]+=1;continue
                        b['eligible'].add(cik)
                        if r['positive']:b['positive'].add(cik)
                        if 'change' in r:b['changes'].append(r['change'])
                        for key in ('recovered','widened','unchanged'):b[key]+=int(r.get(key,False))
            if i and i%2000==0:print(f'Performance: scanned {i} entities',flush=True)
    series={}
    for c,d in modes:
        series[c+':'+str(d).lower()]={m:[summarize(buckets[c,d,m,q],q,buckets[c,d,m,q-1],buckets[c,d,m,q-4],m) for q in range(last-39,last+1)] for m in METRICS}
    payload={'methodology_version':VERSION,'latest_completed_quarter':qlabel(last),'coverage':dict(counts),'source':{'url':SOURCE,'sha256':sha,'retrieved_at':datetime.fromtimestamp(Path(archive).stat().st_mtime,timezone.utc).isoformat(),'computed_at':started,'cutoff_date':today.isoformat()},'series':series}
    atomic_json(Path(output),payload)
    print(json.dumps({'built':str(output),'coverage':dict(counts),'latest':{m:series['year_over_year:true'][m][-1]['qualifying_share_percent'] for m in METRICS}}),flush=True)
    return payload

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--archive',default='data/earnings/companyfacts.zip');p.add_argument('--output',default='data/earnings/performance.json');args=p.parse_args();build(args.archive,args.output)
