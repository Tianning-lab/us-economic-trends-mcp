"""Polite, cached SEC retrieval. Failed refreshes retain the previous successful source."""
import argparse,hashlib,json,time
from datetime import datetime,timezone
import httpx
from economic_api.refresh import atomic_json
from .catalog import COMPANIES
from .storage import directory

def refresh(symbols=None):
    root=directory();result=[]
    with httpx.Client(timeout=45,headers={'User-Agent':'NWCA Company Analytics tnk@newwaycapital.com','Accept':'application/json'}) as client:
        for symbol in symbols or COMPANIES:
            if symbol not in COMPANIES:raise ValueError('Unsupported company')
            cik=COMPANIES[symbol]['cik'];url=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
            try:
                r=client.get(url);r.raise_for_status();data=r.json()
                if int(data.get('cik',0))!=cik or not data.get('facts',{}).get('us-gaap'):raise ValueError('Invalid company source')
                sha=hashlib.sha256(r.content).hexdigest();archive=root/'sources'/f'{sha}.json'
                archive.parent.mkdir(parents=True,exist_ok=True)
                if not archive.exists(): archive.write_bytes(r.content)
                snapshot={'symbol':symbol,'cik':cik,'retrieved_at':datetime.now(timezone.utc).isoformat(),'source_url':url,'source_sha256':sha,'data':data}
                atomic_json(root/'current'/f'{symbol}.json',snapshot)
                result.append({'symbol':symbol,'status':'updated','source_sha256':sha})
            except Exception as exc:result.append({'symbol':symbol,'status':'refresh_failed_previous_retained','error_type':type(exc).__name__})
            time.sleep(0.6)
    atomic_json(root/'refresh-status.json',{'attempted_at':datetime.now(timezone.utc).isoformat(),'companies':result})
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--symbols',nargs='*');args=parser.parse_args()
    out=refresh(args.symbols);print(json.dumps(out));raise SystemExit(any(x['status']!='updated' for x in out))
