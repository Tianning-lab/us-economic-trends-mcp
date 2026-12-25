"""Scan every entity in a SEC archive, retaining only auditable quarterly earnings inputs."""
import calendar,hashlib,json,os,re,zipfile
from collections import Counter,defaultdict
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,InvalidOperation
from pathlib import Path
from economic_api.refresh import atomic_json
from .catalog import CONCEPTS,FORMS,SOURCE,VERSION

def qindex(year,quarter):return year*4+quarter-1
def qlabel(index):return f'{index//4}Q{index%4+1}'
def qend(index):
    year=index//4;month=(index%4+1)*3
    return date(year,month,calendar.monthrange(year,month)[1])
def aligned_quarter(end):
    d=date.fromisoformat(end);guess=qindex(d.year,(d.month-1)//3+1)
    closest=min(range(guess-1,guess+2),key=lambda i:abs((qend(i)-d).days))
    return closest if abs((qend(closest)-d).days)<=45 else None
def last_completed(today):return qindex(today.year,(today.month-1)//3+1)-1

def select(rows):
    if not rows:return None
    newest=max((r['filed'],r['accn']) for r in rows)
    chosen=[r for r in rows if (r['filed'],r['accn'])==newest]
    if len({r['value'] for r in chosen})!=1:return None
    return chosen[0]

def extract(entity,minimum,maximum,cutoff,concepts=None):
    candidates=defaultdict(list);reporting=set();counts=Counter()
    for rank,(taxonomy,tag,basis) in enumerate(CONCEPTS if concepts is None else concepts):
        concept=entity.get('facts',{}).get(taxonomy,{}).get(tag,{})
        for currency,rows in concept.get('units',{}).items():
            if not re.fullmatch('[A-Z]{3}',currency):continue
            by_period=defaultdict(list)
            for row in rows:
                try:
                    start=date.fromisoformat(row['start']);end=date.fromisoformat(row['end']);filed=date.fromisoformat(row['filed'])
                    if row.get('form') not in FORMS or filed>cutoff or end>cutoff or filed<end:continue
                    duration=(end-start).days+1
                    if not 70<=duration<=380:continue
                    value=Decimal(str(row['val']))
                    if not value.is_finite() or not re.fullmatch(r'\d{10}-\d{2}-\d{6}',row.get('accn','')):continue
                    qi=aligned_quarter(row['end'])
                    if qi is None or not minimum-4<=qi<=maximum:continue
                    out={'start':row['start'],'end':row['end'],'filed':row['filed'],'accn':row['accn'],
                         'form':row['form'],'value':str(value),'currency':currency,'concept':taxonomy+':'+tag,
                         'basis':basis,'rank':rank,'days':duration}
                    by_period[(row['start'],row['end'])].append(out)
                    reporting.add(qi)
                except (KeyError,ValueError,TypeError,InvalidOperation):counts['invalid_facts']+=1
            selected=[]
            for rows_for_period in by_period.values():
                r=select(rows_for_period)
                if r:
                    r={**r,'value_changed_across_filings':len({x['value'] for x in rows_for_period})>1}
                    selected.append(r)
                else:counts['conflicting_periods']+=1
            for r in selected:
                if 70<=r['days']<=110:
                    qi=aligned_quarter(r['end'])
                    candidates[qi].append({**r,'method':'reported_quarter','evidence':[r]})
            # Derive fiscal Q4 from annual minus matching fiscal-start nine-month YTD.
            for annual in selected:
                if not 330<=annual['days']<=380:continue
                prior=[]
                for nine in selected:
                    gap=(date.fromisoformat(annual['end'])-date.fromisoformat(nine['end'])).days
                    if nine['start']==annual['start'] and 240<=nine['days']<=300 and 70<=gap<=110:
                        # Do not introduce a nine-month amendment filed after the annual report.
                        versions=by_period[(nine['start'],nine['end'])]
                        same_filing=[x for x in versions if x['accn']==annual['accn']]
                        chosen=select(same_filing or [x for x in versions if x['filed']<=annual['filed']])
                        if chosen:prior.append(chosen)
                if len(prior)!=1:continue
                nine=prior[0];start=(date.fromisoformat(nine['end'])+timedelta(days=1)).isoformat()
                qi=aligned_quarter(annual['end'])
                candidates[qi].append({**annual,'start':start,'days':(date.fromisoformat(annual['end'])-date.fromisoformat(start)).days+1,
                                       'value':str(Decimal(annual['value'])-Decimal(nine['value'])),
                                       'method':'annual_minus_nine_months','cross_filing_derivation':annual['accn']!=nine['accn'],
                                       'evidence':[annual,nine]})
    output={}
    for qi,rows in candidates.items():
        if not minimum<=qi<=maximum:continue
        rank=min(r['rank'] for r in rows);rows=[r for r in rows if r['rank']==rank]
        # Do not pick an arbitrary reporting currency or fiscal period when multiple remain.
        if len({r['currency'] for r in rows})!=1:counts['ambiguous_currency_quarters']+=1;continue
        direct=[r for r in rows if r['method']=='reported_quarter'];rows=direct or rows
        if len({(r['start'],r['end']) for r in rows})!=1:counts['ambiguous_fiscal_quarters']+=1;continue
        row=select(rows)
        if row:output[qlabel(qi)]=row
        else:counts['conflicting_quarters']+=1
    return output,[qlabel(q) for q in sorted(reporting) if minimum<=q<=maximum],dict(counts)

def build(archive,output,today=None):
    today=today or date.today();last=last_completed(today);first=last-47
    result={};stats=Counter();started=datetime.now(timezone.utc).isoformat()
    with Path(archive).open('rb') as source:sha=hashlib.file_digest(source,'sha256').hexdigest()
    with zipfile.ZipFile(archive) as z:
        files=[x for x in z.infolist() if x.filename.endswith('.json')]
        for index,entry in enumerate(files):
            data=json.loads(z.read(entry));stats['archive_entities_scanned']+=1
            if 'cik' not in data:
                stats['archive_records_without_cik']+=1
                print(f'No company identifier in archive entry {entry.filename}; excluded.',flush=True)
                continue
            cik=int(data['cik'])
            points,reporting,quality=extract(data,first,last,today)
            points={label:compact(point) for label,point in points.items()}
            stats.update(quality)
            if points or reporting:
                result[str(cik)]={'name':data.get('entityName',''),'quarters':points,'reported_periods':reporting}
                stats['entities_with_supported_earnings_in_window']+=1
            if index and index%2000==0:print(f'Scanned {index}/{len(files)} entities',flush=True)
    payload={'methodology_version':VERSION,'retrieved_at':started,'source_url':SOURCE,'source_sha256':sha,
             'cutoff_date':today.isoformat(),'latest_completed_quarter':qlabel(last),'first_input_quarter':qlabel(first),
             'quality':dict(stats),'entities':result}
    atomic_json(Path(output),payload)
    print(json.dumps({'entities_scanned':stats['archive_entities_scanned'],'earnings_entities':len(result),'last_quarter':qlabel(last),'bytes':Path(output).stat().st_size}),flush=True)
    return payload

def compact(point):
    keys=('start','end','value','currency','concept','days','method','value_changed_across_filings','cross_filing_derivation')
    return {**{k:point[k] for k in keys if k in point},'evidence':[{k:e[k] for k in ('start','end','filed','accn','form','value')} for e in point['evidence']]}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--archive',default='data/earnings/companyfacts.zip');p.add_argument('--output',default='data/earnings/snapshot.json');args=p.parse_args();build(args.archive,args.output)
